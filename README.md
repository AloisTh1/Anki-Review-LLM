# Anki-Review-LLM

Anki add-on that shows a reworded question at each review, written by a local LLM (Ollama, LM Studio, any OpenAI-compatible server), so you learn the idea and not the wording. Notes are never modified; the answer side still shows the original question.

## How it works

- Each review shows the wording prepared during the previous review and asks the model for a new one in the background, so reviews never wait on the model. The first review of a card shows the original.
- HTML, MathJax, images, sounds and cloze blanks are replaced by placeholders before the text goes to the model and put back afterwards. If the model loses or reorders one, the original is shown. The cloze answer is never sent.
- Wordings are cached in `user_files/cache.db` and dropped when the note is edited.

## Install for development

```sh
ln -s "$PWD" ~/.local/share/Anki2/addons21/anki_review_llm
python3 tests/test_rephrase.py
```

Then set `base_url` and `model` in Tools > Add-ons > Anki-Review-LLM > Config.

## License

MIT, see `LICENSE.txt`.
