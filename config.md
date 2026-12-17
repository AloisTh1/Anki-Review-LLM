- `enabled`: turn rewording on or off.
- `base_url`: any OpenAI-compatible server. Ollama: `http://localhost:11434/v1`. LM Studio: `http://localhost:1234/v1`.
- `model`: model name as the server knows it.
- `api_key`: leave empty for local servers.
- `reasoning_effort`: `"none"` turns off thinking on Ollama (a reply takes under a second instead of ~30 s). Set it to `""` if your server rejects the field.
- `prompt`: instructions sent to the model. Keep the sentence about the ⟦0⟧ placeholders.

The first review of a card shows the original; each review prepares the wording for the next one.
