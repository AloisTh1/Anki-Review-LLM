"""Pure logic (no aqt import) so it can be tested outside Anki."""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sqlite3
import urllib.request

# Tokens the LLM must give back untouched: whole <script>/<style> blocks and "Q." labels, HTML tags, MathJax, [cloze]/[bracketed] placeholders.
PROTECTED = re.compile(r"<(script|style)\b.*?</\1>|<span class=\"qa\">[^<]*</span>|<[^>]+>|\\\(.*?\\\)|\\\[.*?\\\]|\[[^\]<]*\]", re.S)
STYLE = re.compile(r"^(<style>.*?</style>)", re.S)


def split_style(text: str) -> tuple[str, str]:
    m = STYLE.match(text)
    return (m.group(1), text[m.end() :]) if m else ("", text)


def has_words(body: str) -> bool:
    # Under 4 words (a date, a single term) there is no sentence to reword; the LLM invents a question instead.
    return len(re.findall(r"\w+", PROTECTED.sub(" ", body))) >= 4


def digest(body: str) -> str:
    return hashlib.sha1(body.encode()).hexdigest()


def mask(body: str) -> tuple[str, list[str]]:
    """Swap protected tokens for ⟦n⟧ so the model can't alter them (or read the cloze answer in data-cloze)."""
    tokens: list[str] = []

    def sub(m: re.Match) -> str:
        tokens.append(m.group(0))
        return f"⟦{len(tokens) - 1}⟧"

    return PROTECTED.sub(sub, body), tokens


def unmask(masked: str, reply: str, tokens: list[str]) -> str | None:
    """Return the reworded HTML, or None if the reply is unchanged, adds HTML, or loses/reorders a token."""
    reply = re.sub(r"^```\w*\n|\n?```$", "", reply).strip()
    if not reply or reply == masked.strip() or re.search(r"<[a-zA-Z/!?]", reply):
        return None
    if re.findall(r"⟦(\d+)⟧", reply) != [str(i) for i in range(len(tokens))]:
        return None
    return re.sub(r"⟦(\d+)⟧", lambda m: tokens[int(m.group(1))], reply)


def chat(cfg: dict, system: str, user: str) -> str:
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = f"Bearer {cfg['api_key']}"
    payload = {
        "model": cfg["model"],
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": cfg.get("temperature", 0.7),
    }
    if cfg.get("reasoning_effort"):  # "none" turns thinking off on Ollama: 0.3 s instead of 30 s per card
        payload["reasoning_effort"] = cfg["reasoning_effort"]
    req = urllib.request.Request(
        cfg["base_url"].rstrip("/") + "/chat/completions", json.dumps(payload).encode(), headers
    )
    with urllib.request.urlopen(req, timeout=cfg.get("timeout_s", 120)) as r:
        reply = json.load(r)["choices"][0]["message"]["content"] or ""
    return re.sub(r"<think>.*?</think>", "", reply, flags=re.S).strip()


def ask_llm(cfg: dict, body: str) -> str | None:
    masked, tokens = mask(body)
    return unmask(masked, chat(cfg, cfg["prompt"], masked), tokens)


def plain(markup: str) -> str:
    """Card HTML as the text a reader sees, for the answer check."""
    markup = re.sub(r"<(script|style)\b.*?</\1>", " ", markup, flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def parse_verdict(reply: str) -> tuple[str, str]:
    """Split "PARTIAL: reason" into ("partial", "reason"); an unlabelled reply is shown as is."""
    m = re.match(r"\W*(correct|partial|wrong)\b\W*(.*)", reply, re.S | re.I)
    return (m.group(1).lower(), m.group(2).strip()) if m else ("", reply)


def check_answer(cfg: dict, question: str, answer: str, typed: str) -> tuple[str, str]:
    user = f"Question:\n{plain(question)}\n\nBack of the card:\n{plain(answer)}\n\nLearner's answer:\n{typed}"
    return parse_verdict(chat(cfg, cfg["check_prompt"], user))


class Cache:
    """One pending rewording per card, keyed by a hash of the original question."""

    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute(
            "create table if not exists rephrased (card_id integer primary key, src text, text text)"
        )
        self.db.execute("create table if not exists rejected (card_id integer, text text)")

    def get(self, card_id: int, src: str) -> str | None:
        row = self.db.execute(
            "select text from rephrased where card_id=? and src=?", (card_id, src)
        ).fetchone()
        return row[0] if row else None

    def reject(self, card_id: int, text: str) -> None:
        self.db.execute("insert into rejected values (?,?)", (card_id, text))
        self.db.execute("delete from rephrased where card_id=? and text=?", (card_id, text))
        self.db.commit()

    def is_rejected(self, card_id: int, text: str) -> bool:
        return bool(self.db.execute("select 1 from rejected where card_id=? and text=?", (card_id, text)).fetchone())

    def put(self, card_id: int, src: str, text: str) -> None:
        self.db.execute("replace into rephrased values (?,?,?)", (card_id, src, text))
        self.db.commit()
