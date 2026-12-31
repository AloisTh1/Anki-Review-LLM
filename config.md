To pick a model with a few clicks, close this window and open Tools > Reworded Questions. **Advanced** has every setting below, and a test on your cards.

- `enabled`: `false` turns the add-on off.
- `base_url`: address of an OpenAI-compatible server. Ollama: `http://localhost:11434/v1`. LM Studio: `http://localhost:1234/v1`.
- `model`: model name, as the server lists it.
- `api_key`: empty for a local server. Anki stores it unencrypted.
- `reasoning_effort`: `"none"` turns off thinking on Ollama, which is much faster. Use `""` if your server rejects the field.
- `temperature`: higher values vary the wording more.
- `timeout_s`: seconds before a request is dropped.
- `wait_s`: seconds before a hidden question comes back in its original wording.
- `min_words`: questions with fewer words keep their wording.
- `statements`: `true` also rewords cards that aren't written as a question or a cloze. The model may give the answer away.
- `hover_original`: `true` shows the original question when you point at **See the original**, under a reworded question.
- `show_stats`: `true` shows the card's reviews, lapses and interval under a reworded question.
- `prompt`: instructions for rewording.
- `skip_fields`: fields that keep their wording, by note type. **Choose Cards** in Tools > Reworded Questions fills this in.
- `setup_shown`: `true` once the setup window has opened by itself.
