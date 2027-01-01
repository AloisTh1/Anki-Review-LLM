"""Writes questions.json from MKQA (https://github.com/apple/ml-mkqa): python3 build_questions.py mkqa.jsonl.gz

The same questions in every language, so a lower score comes from the language and not from harder questions.
"""

import gzip
import json
import random
import sys
from pathlib import Path

WANTED = {"dev": 6, "test": 20}
MARK = {"ar": "؟", "ja": "？", "zh_cn": "？", "zh_tw": "？", "zh_hk": "？"}

pool = []
for line in gzip.open(sys.argv[1], "rt", encoding="utf-8"):
    row = json.loads(line)
    words = row["queries"]["en"].split()
    usable = all(a["type"] not in ("unanswerable", "long_answer") and a["text"] for answers in row["answers"].values() for a in answers)
    if usable and len(words) >= 6 and words[0] in ("who", "what", "when", "where", "which", "how", "why"):
        pool.append(row)
random.Random(1).shuffle(pool)
out = []
for split, count in WANTED.items():
    for row in [pool.pop() for _ in range(count)]:
        for lang, question in sorted(row["queries"].items()):
            question = question.strip().lstrip(":").strip()
            if question[-1] not in "?？؟":
                question += MARK.get(lang, "?")
            out.append({"split": split, "group": lang, "question": question, "answer": ", ".join(a["text"] for a in row["answers"][lang])})
Path(__file__).with_name("questions.json").write_text(
    "[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n]\n", encoding="utf-8")
print(len(pool), "left in the pool,", len(out), "written")
