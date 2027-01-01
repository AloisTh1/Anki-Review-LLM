<p align="center"><img src="docs/logo.svg" alt="AnkiReword" width="420"></p>

# AnkiReword

If you always see the same sentence, you end up recognizing the sentence. This Anki add-on rewords your questions with an LLM, so each review asks the same thing in different words.

You review as usual. The answer side shows your original question, and your notes are never modified.

AnkiReword used to be called Anki-Review-LLM. Install it over the old one: your settings stay.

To see the original question before the answer, right-click the question and choose **Show Original Question**. **Show Reworded Question** brings the new wording back, and **Reword Again** replaces a bad one.

![A review with a reworded question](docs/question.png)

*The card says "What is the difference between a push and a pull subscription in Pub/Sub?"*

## Install

AnkiReword works on a computer (Windows, Mac or Linux). Anki on phones and tablets doesn't support add-ons.

1. Download the `.ankiaddon` file from the [latest release](https://github.com/AloisTh1/AnkiReword/releases/latest).
2. In Anki, open Tools > Add-ons > Install from file, and pick it.
3. Restart Anki. A window explains what the add-on does, then guides you in two steps:
   - Install [Ollama](https://ollama.com), the free app that runs AI on your computer. If you have it already, the window opens it for you.
   - Download an AI model, a file of 3 to 8 GB. The window shows how each model did in our tests, and recommends one for your computer.
4. Look at the example, then click **Use This Model**.

![The first page, which explains the add-on](docs/welcome.png)

![The tested models, with their results](docs/setup.png)

Ollama uses your graphics card if it can, and your processor otherwise. You have nothing to set, but a processor is slower. [Too slow?](https://aloisthibert.dev/en/anki/ankireword#make-it-faster)

To change the model later, open Tools > Reworded Questions.

[config.md](config.md) describes every setting.

## Choose which cards are reworded

Basic and cloze cards are both reworded. To leave some out, open Tools > Reworded Questions and click **Choose Cards**. Uncheck a note type, or only some of its fields.

![The list of note types and fields](docs/cards.png)

## Advanced settings

**Tools > Reworded Questions > Advanced** has the prompt and every other setting. Change the prompt, then click **Test on 5 Cards** to see the result on your own deck before you save. The cards stay the same from one test to the next, so you can compare two prompts.

![The advanced settings, with a test on a few cards](docs/advanced.png)

When a new version is out, Anki offers it at startup: click **Update**, then restart Anki. Your settings stay.

## How well it works

**[Explore the results in the interactive chart](https://aloisthibert.dev/en/anki/ankireword#set-up-the-model)**, or read the [full benchmark](tests/benchmark/README.md).

![Bars for eight models: right, original kept and wrong, in 26 languages and 14 kinds of cards](docs/benchmark-models.svg)

Another model (Claude) judged the wordings.

<details>
<summary>Sizes and times, on a GPU and on a CPU</summary>

| Model | Download | 26 languages | 14 kinds of cards | Seconds per card, GPU | Seconds per card, CPU |
|---|--:|--:|--:|--:|--:|
| `qwen3:8b` (recommended) | 5.2 GB | 81 | 91 | 0.2 to 0.3 | not measured |
| `gemma3:12b` | 8.2 GB | 86 | 93 | 0.9 to 2.0 | not measured |
| `gemma4:e4b` | 6.6 GB | 81 | 92 | 0.2 to 0.3 | not measured |
| `qwen3.5:9b` | 6.6 GB | 79 | 85 | 0.3 to 0.5 | not measured |
| `gemma3:4b` (recommended without a graphics card) | 3.4 GB | 74 | 81 | not measured | 2.5 to 4.4 |
| `qwen3.5:4b` | 3.3 GB | 68 | 85 | 0.2 to 0.5 | 3.3 to 5.7 |
| `qwen3.5:2b` | 2.7 GB | 44 | 29 | not measured | 1.9 to 4.0 |
| `qwen3:1.7b` | 1.4 GB | 32 | 20 | not measured | 1.0 to 1.4 |

Times are for a card under 50 characters and one over 100, on an RTX 3080 (GPU), or on a Ryzen 5 8600G with 6 cores and no graphics card (CPU).

</details>

## What can go wrong

- **The model can change the meaning of a question.** It can also swap two formulas, as in "is a greater than b". Compare with the original on the answer side when an answer surprises you.
- **You sometimes wait.** If a wording isn't ready, the card says "The model is rewording this question…" instead of showing the original. After 30 seconds, the original comes back.
- **Some questions keep their wording.** This happens under four words, when the card isn't written as a question or a cloze ("Hannibal is defeated by Rome"), or when the model's reply is unusable. Long cards with many blanks are the hardest.
- **Formulas, code, lists, tables and furigana never change.** Only the sentence around them is reworded.
- **Some languages work less well.** `qwen3:8b` has the most trouble with Khmer, Dutch, Finnish and Hebrew.
- **A shared deck can contain orders for the model.** The add-on tells the model to ignore them, and shows your original question if the reply adds HTML, a formula or a link, or is far too short or long. A trapped card can still get a misleading wording. The model only writes text: it can't open files or run commands.
- **If Ollama isn't running**, you see your original questions.

## Privacy

The model runs on your computer, and your cards stay there. Wordings are stored in the add-on's `user_files/cache.db`. At startup, the add-on asks GitHub for the number of the latest version.

## How it works

The add-on prepares the next few cards while you review, then a new wording for each card you see, ready for its next review.

HTML, images, sounds and cloze blanks are replaced with placeholders before a question goes to the model, then put back. The model reads formulas, and the add-on checks that they come back unchanged. If something is lost, the add-on tries again without bold and italics, then keeps the original. The hidden cloze text is never sent.

## Develop

```sh
ln -s "$PWD" ~/.local/share/Anki2/addons21/anki_review_llm
python3 tests/test_rephrase.py
sh tests/e2e.sh http://localhost:11434/v1 qwen3:8b
sh tests/e2e.sh http://localhost:11434/v1 qwen3:8b medical
python3 tests/injection.py http://localhost:11434/v1 qwen3:8b  # trapped cards
```

The second test runs the setup and a review in a throwaway Anki profile, with a real model. It needs Linux and a system-wide Anki.

The third reviews the test notes of one persona: `medical`, `language`, `developer`, `shared` (cards from shared decks) or `habits` (flags, undo, filtered deck). It fails if a card breaks, and lists the wordings that a person should read.

`tests/dataset` has 55 notes of the most common kinds, with their note types, a picture and a sound. They can test any add-on: `python3 tests/dataset/build.py notes.apkg` writes a deck to import.

`sh build.sh` writes the package to `dist/`.

### Release

Work on a branch and open a pull request. Its title starts with a type, and merging it into `main` publishes the release:

| Title | Example version change |
|---|---|
| `fix: …` | 1.2.0 → 1.2.1 |
| `feat: …` | 1.2.0 → 1.3.0 |
| `feat!: …`, for a change that breaks existing setups | 1.2.0 → 2.0.0 |
| `docs: …`, `ci: …`, `test: …` | No release |

Squash the pull request, so its title becomes the commit message. Don't edit the version in `manifest.json`: the workflow does it.

## License

[MIT](LICENSE.txt)
