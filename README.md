# Anki-Review-LLM

If you always see the same sentence, you end up recognizing the sentence. This Anki add-on rewords your questions with an LLM, and checks the answer you type in your own words.

It works with Ollama, LM Studio or any OpenAI-compatible server. Your notes are never modified.

![A reworded question, with an answer typed in the box](docs/question.png)

![The answer side, with the model's verdict under the typed answer](docs/answer.png)

## Install

You need Anki and a model. With [Ollama](https://ollama.com):

```sh
ollama pull qwen3:8b
```

1. Download the `.ankiaddon` file from the [latest release](https://github.com/AloisTh1/Anki-Review-LLM/releases/latest).
2. In Anki, open Tools > Add-ons > Install from file, and pick it.
3. Restart Anki and review a deck.

For another server or model, change `base_url` and `model` in Tools > Add-ons > Anki-Review-LLM > Config. [config.md](config.md) describes every setting.

Tested on Anki 26.11 for Linux with `qwen3:8b`. AnkiDroid and AnkiMobile don't run add-ons.

## During a review

| Action | Shortcut |
|---|---|
| **Reword**: ask for another wording | `Shift+W` |
| **Show original** / **Show reworded** | `W` |
| **Bad wording**: go back to the original and never show that wording again | |
| Move to the answer box | `T` |
| Show the answer and check what you typed | `Enter` in the box |

A card's first review shows the original while the model prepares a wording for the next one. Press **Reword** if you don't want to wait.

The answer box is optional: leave it empty and nothing is checked. You still grade the card yourself.

## What can go wrong

- **The model can change the meaning of a question.** Compare with the original when an answer surprises you. The answer side always shows the original.
- **The verdict can be wrong.** The model only compares your text with the back of the card.
- **Some cards keep their wording.** Questions under four words aren't reworded, and image occlusion cards have no answer box.
- **If the server is down**, you see your original questions.

## Privacy

The text of the card and the answer you type go to the server in `base_url`, and nowhere else. With a local model, they stay on your computer. Wordings are stored in the add-on's `user_files/cache.db`.

## How it works

HTML, MathJax, images, sounds and cloze blanks are replaced with placeholders before a question goes to the model, then put back. If the model loses or reorders one, the wording is discarded. The rewording request never contains the hidden cloze text; the answer check does send the back of the card.

## Develop

```sh
ln -s "$PWD" ~/.local/share/Anki2/addons21/anki_review_llm
python3 tests/test_rephrase.py
sh tests/e2e.sh http://localhost:11434/v1 qwen3:8b
```

The second test runs a full review in a throwaway Anki profile, with a real model. It needs Linux and a system-wide Anki.

`sh build.sh` writes the package to `dist/`.

## License

[MIT](LICENSE.txt)
