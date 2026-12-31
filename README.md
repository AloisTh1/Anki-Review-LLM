<img src="docs/logo.svg" alt="Anki-Review-LLM" width="420">

# Anki-Review-LLM

If you always see the same sentence, you end up recognizing the sentence. This Anki add-on rewords your questions with an LLM, so each review asks the same thing in different words.

You review as usual. The answer side shows your original question, and your notes are never modified.

Point at **See the original** under the question to read it without flipping the card. The same line shows the card's reviews, lapses and interval. You can turn off either one in the advanced settings.

![A review with a reworded question](docs/question.png)

*The card says "What is the difference between a push and a pull subscription in Pub/Sub?"*

## Install

1. Download the `.ankiaddon` file from the [latest release](https://github.com/AloisTh1/Anki-Review-LLM/releases/latest).
2. In Anki, open Tools > Add-ons > Install from file, and pick it.
3. Restart Anki. A window opens and guides you:
   - If you don't have [Ollama](https://ollama.com), it links to the download. Ollama is free and runs the model on your computer.
   - If Ollama has no model, it downloads one for you.
   - If you already have models, it lists them. **Try It** shows an example.

![The window that lists your models](docs/setup.png)

To change the model later, open Tools > Reworded Questions.

## Choose which cards are reworded

Basic and cloze cards are both reworded. To leave some out, open Tools > Reworded Questions and click **Choose Cards**. Uncheck a note type, or only some of its fields.

![The list of note types and fields](docs/cards.png)

It also finds models in LM Studio. For another OpenAI-compatible server, set its address in Tools > Add-ons > Anki-Review-LLM > Config. [config.md](config.md) describes every setting.

Tested on Anki 24.11, 25.09 and 26.11 for Linux with Ollama. AnkiDroid and AnkiMobile don't run add-ons.

## Advanced settings

**Tools > Reworded Questions > Advanced** has the prompt, the server and every other setting. Change the prompt, then click **Test on 5 Cards** to see the result on your own deck before you save. The cards stay the same from one test to the next, so you can compare two prompts.

![The advanced settings, with a test on five cards](docs/advanced.png)

Your settings stay when you update the add-on.

## Which model

| Model | Download | Notes |
|---|---|---|
| `qwen3:8b` | 5.2 GB | Recommended |
| `qwen3.5:4b` | 3.3 GB | For smaller computers. Its wordings are less precise, and it sometimes drops bold or italics. |

`qwen3:4b` and `gemma3:4b` failed on most of our test questions.

## What can go wrong

- **The model can change the meaning of a question.** Compare with the original on the answer side when an answer surprises you.
- **You sometimes wait.** If a wording isn't ready, the card says "The model is rewording this question…" instead of showing the original. After 30 seconds, the original comes back.
- **Some questions keep their wording.** This happens under four words, when the card isn't written as a question or a cloze ("Hannibal is defeated by Rome"), or when the model's reply is unusable. Long cards with many blanks are the hardest.
- **Code, lists, tables and furigana never change.** Only the sentence around them is reworded.
- **Some languages work less well.** In our tests, `qwen3:8b` changed the meaning of an Arabic question.
- **A shared deck can contain orders for the model.** The add-on tells the model to ignore them, and shows your original question if the reply adds HTML, a formula or a link, or is far too short or long. A trapped card can still get a misleading wording. The model only writes text: it can't open files or run commands.
- **If Ollama isn't running**, you see your original questions.

## Privacy

With a model on your computer, your cards stay there. If you set another server, it receives the text of your questions. Wordings are stored in the add-on's `user_files/cache.db`.

## How it works

The add-on prepares the next few cards while you review, then a new wording for each card you see, ready for its next review.

HTML, MathJax, images, sounds and cloze blanks are replaced with placeholders before a question goes to the model, then put back. If the model loses one, the add-on tries again without bold and italics, then keeps the original. The hidden cloze text is never sent.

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
