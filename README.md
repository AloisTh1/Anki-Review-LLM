<p align="center"><img src="docs/logo.svg" alt="AnkiReword" width="420"></p>

# AnkiReword

If you always see the same sentence, you end up recognizing the sentence. This Anki add-on rewords your questions with an LLM, so each review asks the same thing in different words.

You review as usual. The answer side shows your original question, and your notes are never modified.

AnkiReword used to be called Anki-Review-LLM. Install it over the old one: your settings stay.

To see the original question before the answer, right-click the question and choose **Show Original Question**.

![A review with a reworded question](docs/question.png)

*The card says "What is the difference between a push and a pull subscription in Pub/Sub?"*

## Install

1. Download the `.ankiaddon` file from the [latest release](https://github.com/AloisTh1/AnkiReword/releases/latest).
2. In Anki, open Tools > Add-ons > Install from file, and pick it.
3. Restart Anki. A window opens and guides you:
   - If you don't have [Ollama](https://ollama.com), it links to the download. Ollama is free and runs the model on your computer.
   - If Ollama has no model, it downloads one for you.
   - Pick a model and click **Use This Model**. **Try It** shows an example first.

![The window that lists your models](docs/setup.png)

To change the model later, open Tools > Reworded Questions.

LM Studio works too. For another OpenAI-compatible server, set its address in Tools > Reworded Questions > **Advanced**. [config.md](config.md) describes every setting.

## Choose which cards are reworded

Basic and cloze cards are both reworded. To leave some out, open Tools > Reworded Questions and click **Choose Cards**. Uncheck a note type, or only some of its fields.

![The list of note types and fields](docs/cards.png)

## Advanced settings

**Tools > Reworded Questions > Advanced** has the prompt, the server and every other setting. Change the prompt, then click **Test on 5 Cards** to see the result on your own deck before you save. The cards stay the same from one test to the next, so you can compare two prompts.

![The advanced settings, with a test on a few cards](docs/advanced.png)

Your settings stay when you update the add-on.

## How well it works

How often the new wording asks exactly the same thing, in percent, as judged by another model (Claude). The rest changed the meaning, or kept your original question because the reply was unusable. The [benchmark](tests/benchmark/README.md) has both figures, more models and the method.

![Bars for five models: right, original kept and wrong, in 26 languages and 14 kinds of cards](docs/benchmark-models.svg)

| Model | Download | 26 languages | 14 kinds of cards | Seconds per card, GPU | Seconds per card, CPU |
|---|--:|--:|--:|--:|--:|
| `qwen3:8b` (recommended) | 5.2 GB | 81 | 91 | 0.2 to 0.3 | not measured |
| `gemma3:12b` | 8.2 GB | 86 | 93 | 0.9 to 2.0 | not measured |
| `gemma4:e4b` | 6.6 GB | 81 | 92 | 0.2 to 0.3 | not measured |
| `qwen3.5:9b` | 6.6 GB | 79 | 85 | 0.3 to 0.5 | not measured |
| `qwen3.5:4b` | 3.3 GB | 68 | 85 | 0.2 to 0.5 | 3.3 to 5.7 |

Times are for a card under 50 characters and one over 100, on an RTX 3080 (GPU), or on a Ryzen 5 8600G with 6 cores and no graphics card (CPU).

<details>
<summary>By language</summary>

| Language | `qwen3:8b` | `gemma3:12b` |
|---|--:|--:|
| Chinese (traditional) | 100 | 75 |
| Chinese (Hong Kong) | 95 | 75 |
| Chinese (simplified) | 95 | 90 |
| English | 95 | 95 |
| Thai | 95 | 100 |
| Italian | 90 | 95 |
| Japanese | 90 | 95 |
| Malay | 90 | 70 |
| Portuguese | 90 | 95 |
| Swedish | 90 | 80 |
| Hungarian | 85 | 80 |
| Korean | 85 | 90 |
| Spanish | 85 | 100 |
| Arabic | 80 | 80 |
| Danish | 80 | 95 |
| French | 80 | 100 |
| German | 80 | 80 |
| Norwegian | 80 | 95 |
| Polish | 80 | 100 |
| Vietnamese | 80 | 85 |
| Russian | 75 | 90 |
| Turkish | 70 | 85 |
| Hebrew | 60 | 90 |
| Dutch | 55 | 70 |
| Finnish | 55 | 85 |
| Khmer | 45 | 55 |

</details>

<details>
<summary>By kind of card</summary>

| Kind of card | `qwen3:8b` | `gemma3:12b` |
|---|--:|--:|
| Blanks with a hint or math | 100 | 100 |
| Bold, italics and colors | 100 | 100 |
| Code blocks | 100 | 100 |
| Lists and multiple choice | 100 | 100 |
| Readings (furigana) and mixed scripts | 100 | 100 |
| Symbols, entities and special text | 100 | 100 |
| Two questions in one card | 100 | 100 |
| Blanks (cloze) | 95 | 81 |
| Exact wording: negations, numbers and units | 95 | 100 |
| Code in a sentence | 94 | 100 |
| Displayed math | 89 | 67 |
| Long questions | 75 | 83 |
| Inline math | 67 | 86 |
| Pictures, sounds and tables | 67 | 100 |

</details>

These two tables are rough: each language has 20 questions and each kind has 4 to 7 cards. In another run, one language moved by 30 points.

`gemma3:12b` is the most accurate, if your graphics card has room for it.

## What can go wrong

- **The model can change the meaning of a question.** It can also swap two formulas, as in "is a greater than b". Compare with the original on the answer side when an answer surprises you.
- **You sometimes wait.** If a wording isn't ready, the card says "The model is rewording this question…" instead of showing the original. After 30 seconds, the original comes back.
- **Some questions keep their wording.** This happens under four words, when the card isn't written as a question or a cloze ("Hannibal is defeated by Rome"), or when the model's reply is unusable. Long cards with many blanks are the hardest.
- **Formulas, code, lists, tables and furigana never change.** Only the sentence around them is reworded.
- **Some languages work less well.** `qwen3:8b` has the most trouble with Khmer, Dutch, Finnish and Hebrew.
- **A shared deck can contain orders for the model.** The add-on tells the model to ignore them, and shows your original question if the reply adds HTML, a formula or a link, or is far too short or long. A trapped card can still get a misleading wording. The model only writes text: it can't open files or run commands.
- **If Ollama isn't running**, you see your original questions.

## Privacy

With a model on your computer, your cards stay there. If you set another server, it receives the text of your questions. Wordings are stored in the add-on's `user_files/cache.db`.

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
