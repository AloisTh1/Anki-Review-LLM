# Benchmark

**[Explore the results in the interactive chart](https://aloisthibert.dev/en/anki/ankireword#set-up-the-model)**

How often does a model reword a question without changing what it asks? Each cell reads **right / original kept / wrong**, in percent.

- **Right**: the new wording asks for exactly the same thing.
- **Original kept**: the model's reply was unusable, so Anki shows your original question.
- **Wrong**: the meaning changed, the answer leaked, or the language changed.

![Bars for eight models: right, original kept and wrong, in 26 languages and 14 kinds of cards](../../docs/benchmark-models.svg)

`gemma3:4b`, `qwen3.5:2b` and `qwen3:1.7b` wrote their wordings on the CPU, the others on the GPU.

## By kind of card

![Right wordings by kind of card and model](../../docs/benchmark-kinds.svg)

<details>
<summary>Show the table</summary>

| | Cards | qwen3:8b | gemma4:e4b | gemma3:12b | qwen3.5:9b | gemma3:4b | qwen3.5:4b | qwen3.5:2b | qwen3:1.7b |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Inline math | 7 | 67 / 33 / 0 | 86 / 0 / 14 | 86 / 14 / 0 | 90 / 5 / 5 | 43 / 29 / 29 | 81 / 14 / 5 | 52 / 38 / 10 | 5 / 95 / 0 |
| Displayed math | 6 | 89 / 0 / 11 | 100 / 0 / 0 | 67 / 33 / 0 | 78 / 0 / 22 | 94 / 0 / 6 | 72 / 0 / 28 | 6 / 78 / 17 | 0 / 100 / 0 |
| Blanks (cloze) | 7 | 95 / 0 / 5 | 100 / 0 / 0 | 81 / 0 / 19 | 100 / 0 / 0 | 90 / 0 / 10 | 100 / 0 / 0 | 19 / 81 / 0 | 29 / 33 / 38 |
| Blanks with a hint or math | 5 | 100 / 0 / 0 | 80 / 0 / 20 | 100 / 0 / 0 | 67 / 7 / 27 | 80 / 13 / 7 | 93 / 0 / 7 | 7 / 87 / 7 | 7 / 93 / 0 |
| Code in a sentence | 6 | 94 / 0 / 6 | 83 / 0 / 17 | 100 / 0 / 0 | 89 / 0 / 11 | 94 / 0 / 6 | 78 / 0 / 22 | 33 / 28 / 39 | 22 / 67 / 11 |
| Code blocks | 4 | 100 / 0 / 0 | 100 / 0 / 0 | 100 / 0 / 0 | 92 / 0 / 8 | 100 / 0 / 0 | 100 / 0 / 0 | 8 / 92 / 0 | 0 / 100 / 0 |
| Bold, italics and colors | 5 | 100 / 0 / 0 | 93 / 0 / 7 | 100 / 0 / 0 | 67 / 0 / 33 | 80 / 0 / 20 | 87 / 0 / 13 | 27 / 27 / 47 | 60 / 20 / 20 |
| Lists and multiple choice | 4 | 100 / 0 / 0 | 92 / 0 / 8 | 100 / 0 / 0 | 75 / 0 / 25 | 92 / 8 / 0 | 75 / 0 / 25 | 0 / 100 / 0 | 0 / 92 / 8 |
| Pictures, sounds and tables | 4 | 67 / 0 / 33 | 100 / 0 / 0 | 100 / 0 / 0 | 92 / 0 / 8 | 100 / 0 / 0 | 75 / 8 / 17 | 0 / 100 / 0 | 0 / 100 / 0 |
| Exact wording: negations, numbers and units | 7 | 95 / 0 / 5 | 100 / 0 / 0 | 100 / 0 / 0 | 95 / 0 / 5 | 81 / 0 / 19 | 90 / 0 / 10 | 71 / 0 / 29 | 52 / 48 / 0 |
| Long questions | 4 | 75 / 25 / 0 | 83 / 17 / 0 | 83 / 0 / 17 | 100 / 0 / 0 | 75 / 0 / 25 | 100 / 0 / 0 | 50 / 0 / 50 | 25 / 25 / 50 |
| Two questions in one card | 4 | 100 / 0 / 0 | 67 / 0 / 33 | 100 / 0 / 0 | 75 / 0 / 25 | 50 / 0 / 50 | 58 / 0 / 42 | 25 / 0 / 75 | 0 / 100 / 0 |
| Symbols, entities and special text | 6 | 100 / 0 / 0 | 100 / 0 / 0 | 100 / 0 / 0 | 94 / 0 / 6 | 100 / 0 / 0 | 89 / 0 / 11 | 33 / 11 / 56 | 33 / 67 / 0 |
| Readings (furigana) and mixed scripts | 4 | 100 / 0 / 0 | 92 / 0 / 8 | 100 / 0 / 0 | 67 / 0 / 33 | 58 / 0 / 42 | 83 / 0 / 17 | 42 / 8 / 50 | 25 / 67 / 8 |
| **All** | 73 | 91 / 5 / 4 | 92 / 1 / 7 | 93 / 4 / 3 | 85 / 1 / 14 | 81 / 4 / 15 | 85 / 2 / 13 | 29 / 45 / 26 | 20 / 70 / 10 |

73 cards written for this test, each reworded three times. With 4 to 7 cards per row, one card is worth 14 to 25 points: compare models on the last row only.

</details>

## By language

![Right wordings by language and model](../../docs/benchmark-languages.svg)

<details>
<summary>Show the table</summary>

| | Cards | qwen3:8b | gemma4:e4b | gemma3:12b | qwen3.5:9b | gemma3:4b | qwen3.5:4b | qwen3.5:2b | qwen3:1.7b |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Arabic | 20 | 80 / 0 / 20 | 75 / 0 / 25 | 80 / 0 / 20 | 60 / 0 / 40 | 60 / 0 / 40 | 65 / 0 / 35 | 45 / 0 / 55 | 20 / 20 / 60 |
| Danish | 20 | 80 / 0 / 20 | 50 / 0 / 50 | 95 / 0 / 5 | 75 / 0 / 25 | 55 / 0 / 45 | 45 / 0 / 55 | 40 / 10 / 50 | 15 / 65 / 20 |
| German | 20 | 80 / 5 / 15 | 80 / 5 / 15 | 80 / 0 / 20 | 80 / 5 / 15 | 95 / 0 / 5 | 75 / 0 / 25 | 55 / 0 / 45 | 55 / 40 / 5 |
| English | 20 | 95 / 0 / 5 | 100 / 0 / 0 | 95 / 0 / 5 | 95 / 0 / 5 | 90 / 0 / 10 | 90 / 5 / 5 | 60 / 20 / 20 | 25 / 75 / 0 |
| Spanish | 20 | 85 / 5 / 10 | 85 / 0 / 15 | 100 / 0 / 0 | 90 / 0 / 10 | 90 / 0 / 10 | 80 / 5 / 15 | 50 / 0 / 50 | 55 / 45 / 0 |
| Finnish | 20 | 55 / 20 / 25 | 85 / 0 / 15 | 85 / 0 / 15 | 85 / 0 / 15 | 70 / 0 / 30 | 30 / 0 / 70 | 45 / 0 / 55 | 20 / 55 / 25 |
| French | 20 | 80 / 0 / 20 | 90 / 0 / 10 | 100 / 0 / 0 | 75 / 0 / 25 | 90 / 0 / 10 | 80 / 0 / 20 | 60 / 5 / 35 | 50 / 40 / 10 |
| Hebrew | 20 | 60 / 0 / 40 | 65 / 0 / 35 | 90 / 0 / 10 | 75 / 0 / 25 | 70 / 0 / 30 | 50 / 0 / 50 | 5 / 0 / 95 | 40 / 5 / 55 |
| Hungarian | 20 | 85 / 5 / 10 | 60 / 0 / 40 | 80 / 0 / 20 | 45 / 0 / 55 | 50 / 0 / 50 | 55 / 0 / 45 | 40 / 5 / 55 | 30 / 15 / 55 |
| Italian | 20 | 90 / 0 / 10 | 85 / 0 / 15 | 95 / 0 / 5 | 95 / 0 / 5 | 70 / 0 / 30 | 60 / 0 / 40 | 40 / 5 / 55 | 65 / 20 / 15 |
| Japanese | 20 | 90 / 0 / 10 | 90 / 0 / 10 | 95 / 0 / 5 | 70 / 0 / 30 | 80 / 5 / 15 | 75 / 0 / 25 | 40 / 0 / 60 | 30 / 10 / 60 |
| Khmer | 20 | 45 / 5 / 50 | 60 / 0 / 40 | 55 / 0 / 45 | 80 / 0 / 20 | 50 / 0 / 50 | 60 / 0 / 40 | 15 / 0 / 85 | 20 / 50 / 30 |
| Korean | 20 | 85 / 5 / 10 | 80 / 0 / 20 | 90 / 0 / 10 | 100 / 0 / 0 | 85 / 0 / 15 | 75 / 0 / 25 | 30 / 0 / 70 | 55 / 10 / 35 |
| Malay | 20 | 90 / 0 / 10 | 90 / 0 / 10 | 70 / 0 / 30 | 85 / 0 / 15 | 95 / 0 / 5 | 85 / 0 / 15 | 55 / 5 / 40 | 60 / 35 / 5 |
| Dutch | 20 | 55 / 10 / 35 | 70 / 0 / 30 | 70 / 0 / 30 | 85 / 0 / 15 | 55 / 0 / 45 | 60 / 0 / 40 | 25 / 10 / 65 | 40 / 30 / 30 |
| Norwegian | 20 | 80 / 10 / 10 | 75 / 0 / 25 | 95 / 0 / 5 | 60 / 0 / 40 | 75 / 0 / 25 | 65 / 0 / 35 | 40 / 0 / 60 | 15 / 65 / 20 |
| Polish | 20 | 80 / 10 / 10 | 85 / 0 / 15 | 100 / 0 / 0 | 85 / 0 / 15 | 65 / 0 / 35 | 80 / 0 / 20 | 60 / 0 / 40 | 30 / 50 / 20 |
| Portuguese | 20 | 90 / 0 / 10 | 80 / 0 / 20 | 95 / 0 / 5 | 90 / 0 / 10 | 65 / 0 / 35 | 65 / 0 / 35 | 55 / 5 / 40 | 30 / 60 / 10 |
| Russian | 20 | 75 / 0 / 25 | 80 / 0 / 20 | 90 / 0 / 10 | 80 / 0 / 20 | 90 / 0 / 10 | 60 / 0 / 40 | 35 / 15 / 50 | 25 / 40 / 35 |
| Swedish | 20 | 90 / 0 / 10 | 65 / 0 / 35 | 80 / 0 / 20 | 65 / 0 / 35 | 55 / 0 / 45 | 45 / 0 / 55 | 25 / 5 / 70 | 25 / 35 / 40 |
| Thai | 20 | 95 / 0 / 5 | 95 / 0 / 5 | 100 / 0 / 0 | 90 / 0 / 10 | 100 / 0 / 0 | 85 / 0 / 15 | 40 / 10 / 50 | 40 / 15 / 45 |
| Turkish | 20 | 70 / 15 / 15 | 95 / 0 / 5 | 85 / 0 / 15 | 65 / 0 / 35 | 60 / 0 / 40 | 70 / 0 / 30 | 40 / 0 / 60 | 25 / 5 / 70 |
| Vietnamese | 20 | 80 / 10 / 10 | 100 / 0 / 0 | 85 / 0 / 15 | 80 / 0 / 20 | 90 / 0 / 10 | 70 / 0 / 30 | 50 / 5 / 45 | 35 / 30 / 35 |
| Chinese (simplified) | 20 | 95 / 0 / 5 | 95 / 0 / 5 | 90 / 0 / 10 | 75 / 0 / 25 | 75 / 0 / 25 | 85 / 0 / 15 | 65 / 0 / 35 | 15 / 5 / 80 |
| Chinese (Hong Kong) | 20 | 95 / 0 / 5 | 80 / 0 / 20 | 75 / 0 / 25 | 80 / 0 / 20 | 75 / 0 / 25 | 80 / 0 / 20 | 55 / 5 / 40 | 5 / 10 / 85 |
| Chinese (traditional) | 20 | 100 / 0 / 0 | 85 / 0 / 15 | 75 / 5 / 20 | 95 / 0 / 5 | 80 / 0 / 20 | 85 / 0 / 15 | 75 / 5 / 20 | 20 / 0 / 80 |
| **All** | 520 | 81 / 4 / 15 | 81 / 0 / 19 | 86 / 0 / 13 | 79 / 0 / 21 | 74 / 0 / 25 | 68 / 0 / 31 | 44 / 4 / 52 | 32 / 32 / 36 |

The same 20 questions in every language, so one question is worth 5 points. Between two runs of the same model, the figure of a language moved by 5 to 10 points in most cases, and by up to 35. Only the last row is good for comparing models.

</details>

## Seconds per card

<details>
<summary>Show the table</summary>

| Model | Runs on | Under 50 characters | 50 to 99 | 100 or more |
|---|---|--:|--:|--:|
| `qwen3:8b` | GPU | 0.2 s (max 0.6) | 0.2 s (max 0.9) | 0.3 s (max 0.7) |
| `gemma4:e4b` | GPU | 0.2 s (max 0.2) | 0.2 s (max 0.4) | 0.3 s (max 0.5) |
| `qwen3.5:4b` | GPU | 0.2 s (max 0.9) | 0.3 s (max 0.6) | 0.5 s (max 1.6) |
| `qwen3.5:9b` | GPU | 0.3 s (max 0.7) | 0.3 s (max 0.8) | 0.5 s (max 0.8) |
| `gemma3:12b` | GPU | 0.9 s (max 1.3) | 1.1 s (max 2.2) | 2.0 s (max 3.8) |
| `qwen3:1.7b` | CPU | 1.0 s (max 1.8) | 1.4 s (max 2.9) | 1.4 s (max 2.8) |
| `qwen3.5:2b` | CPU | 1.9 s (max 4.6) | 4.0 s (max 8.1) | 4.0 s (max 6.1) |
| `gemma3:4b` | CPU | 2.5 s (max 6.2) | 3.0 s (max 10.7) | 4.4 s (max 12.8) |
| `qwen3.5:4b` | CPU | 3.3 s (max 8.9) | 3.6 s (max 11.8) | 5.7 s (max 10.9) |

Median and slowest card, one at a time, with the model already loaded. GPU is an RTX 3080 (10 GB). CPU is a Ryzen 5 8600G (6 cores) without its graphics chip, on a server that was also running other programs. `gemma3:12b` doesn't fit entirely on that GPU next to other programs. The add-on prepares the next cards while you review, so you rarely wait for these times.

</details>

## Real decks

On 40 cards of a shared Python deck, `qwen3:8b` got 93 / 3 / 5. On 40 cards of a shared probability deck, full of formulas and bold text, it got 40 / 58 / 3: more than half kept their original wording. Those decks belong to their authors, so they aren't in this repository and you can't check these two results.

## Method

<details>
<summary>Show the method and the commands</summary>

- `cards.txt` has the cards written for this test. `questions.json` has questions from [MKQA](https://github.com/apple/ml-mkqa), which people translated into 26 languages. MKQA has no formulas or code, and many of its questions are about films, songs and sport.
- `benchmark.py run` uses the add-on's own code and default settings. Cards in a language without the Latin alphabet are left out of the times, which use 20 cards at most per length.
- `claude-sonnet-5-6` judges each wording. `claude-opus-5-6` judged 200 wordings of an earlier run again and agreed on 199 (those verdicts aren't published). No native speaker checked the languages.
- The prompt was chosen on other cards (`"split": "dev"`). One change came from a first run on these test cards: the prompt had an example in French, and `gemma3:12b` replied in French to English cards.
- With the prompt of version 1.5.0, `qwen3:8b` got 78 / 0 / 22 in the 26 languages, instead of 81 / 4 / 15. On the 73 cards it got 94 / 1 / 5, instead of 91 / 5 / 4.
- When the same wording came up more than once, the judge gave it a different verdict in 3 cases out of 249.

```sh
python3 tests/benchmark/benchmark.py run my-run qwen3:8b
python3 tests/benchmark/benchmark.py judge my-run   # needs the `claude` command
python3 tests/benchmark/benchmark.py report my-run
python3 tests/benchmark/benchmark.py charts my-run   # replaces the charts in docs/
python3 tests/benchmark/benchmark.py speed qwen3:8b
```

</details>

## License

`questions.json` and the files in `results/` contain questions from MKQA (Longpre, Lu and Daiber, 2021), under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Some question marks were added, and the results add reworded versions. The rest is under the repository's MIT license.
