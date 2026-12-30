Changes apply to the next card. Shortcuts apply the next time you open a deck.

- `enabled`: `false` turns the add-on off.
- `base_url`: address of an OpenAI-compatible server. Ollama: `http://localhost:11434/v1`. LM Studio: `http://localhost:1234/v1`.
- `model`: model name, as the server lists it.
- `api_key`: empty for a local server. Anki stores it unencrypted.
- `answer_box`: `false` hides the box where you type your answer.
- `shortcuts`: `toggle` switches between original and reworded, `reword` asks for another wording, `answer` moves to the answer box. An empty value removes the shortcut.
- `reasoning_effort`: `"none"` turns off thinking on Ollama, which is much faster. Use `""` if your server rejects the field.
- `temperature`: higher values vary the wording more.
- `timeout_s`: seconds before a request is dropped.
- `prompt`: instructions for rewording. Keep the sentence about the ⟦0⟧ placeholders, or every wording will be discarded.
- `check_prompt`: instructions for checking answers. Keep the words CORRECT, PARTIAL and WRONG.
