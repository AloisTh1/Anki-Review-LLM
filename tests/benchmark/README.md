# Benchmark

How often does a model reword a question without changing what it asks? Each cell reads **right / original kept / wrong**, in percent.

- **Right**: the new wording asks for exactly the same thing.
- **Original kept**: the model's reply was unusable, so Anki shows your original question.
- **Wrong**: the meaning changed, the answer leaked, or the language changed.

## By kind of card

| | Wordings | qwen3:8b | gemma4:e4b | gemma3:12b | qwen3.5:9b | qwen3.5:4b |
|---|--:|--:|--:|--:|--:|--:|
| Inline math | 21 | 57 / 43 / 0 | 90 / 0 / 10 | 86 / 14 / 0 | 100 / 0 / 0 | 90 / 0 / 10 |
| Displayed math | 18 | 89 / 0 / 11 | 94 / 0 / 6 | 67 / 28 / 6 | 78 / 0 / 22 | 83 / 0 / 17 |
| Blanks (cloze) | 21 | 95 / 0 / 5 | 90 / 0 / 10 | 81 / 0 / 19 | 95 / 0 / 5 | 100 / 0 / 0 |
| Blanks with a hint or math | 15 | 100 / 0 / 0 | 80 / 0 / 20 | 100 / 0 / 0 | 87 / 0 / 13 | 93 / 0 / 7 |
| Code in a sentence | 18 | 94 / 0 / 6 | 94 / 0 / 6 | 94 / 0 / 6 | 94 / 0 / 6 | 78 / 0 / 22 |
| Code blocks | 12 | 100 / 0 / 0 | 92 / 0 / 8 | 100 / 0 / 0 | 92 / 0 / 8 | 92 / 0 / 8 |
| Bold, italics and colors | 15 | 100 / 0 / 0 | 100 / 0 / 0 | 100 / 0 / 0 | 80 / 0 / 20 | 60 / 7 / 33 |
| Lists and multiple choice | 12 | 100 / 0 / 0 | 83 / 0 / 17 | 100 / 0 / 0 | 75 / 0 / 25 | 83 / 0 / 17 |
| Pictures, sounds and tables | 12 | 67 / 0 / 33 | 92 / 0 / 8 | 100 / 0 / 0 | 100 / 0 / 0 | 92 / 0 / 8 |
| Exact wording: negations, numbers and units | 21 | 90 / 0 / 10 | 95 / 0 / 5 | 100 / 0 / 0 | 86 / 0 / 14 | 95 / 0 / 5 |
| Long questions | 12 | 75 / 25 / 0 | 83 / 0 / 17 | 83 / 8 / 8 | 100 / 0 / 0 | 100 / 0 / 0 |
| Two questions in one card | 12 | 92 / 0 / 8 | 75 / 0 / 25 | 100 / 0 / 0 | 83 / 0 / 17 | 67 / 0 / 33 |
| Symbols, entities and special text | 18 | 100 / 0 / 0 | 100 / 0 / 0 | 94 / 0 / 6 | 89 / 0 / 11 | 83 / 0 / 17 |
| Readings (furigana) and mixed scripts | 12 | 100 / 0 / 0 | 100 / 0 / 0 | 92 / 0 / 8 | 100 / 0 / 0 | 83 / 0 / 17 |
| **All** | 219 | 90 / 6 / 5 | 91 / 0 / 9 | 92 / 4 / 4 | 90 / 0 / 10 | 86 / 0 / 13 |

73 cards written for this test, each reworded three times.

## By language

| | Wordings | qwen3:8b | gemma4:e4b | gemma3:12b | qwen3.5:9b | qwen3.5:4b |
|---|--:|--:|--:|--:|--:|--:|
| Arabic | 20 | 70 / 0 / 30 | 85 / 0 / 15 | 70 / 0 / 30 | 70 / 0 / 30 | 55 / 0 / 45 |
| Danish | 20 | 80 / 5 / 15 | 75 / 0 / 25 | 90 / 0 / 10 | 75 / 0 / 25 | 50 / 0 / 50 |
| German | 20 | 90 / 0 / 10 | 90 / 0 / 10 | 85 / 0 / 15 | 90 / 0 / 10 | 70 / 0 / 30 |
| English | 20 | 100 / 0 / 0 | 100 / 0 / 0 | 95 / 0 / 5 | 90 / 0 / 10 | 95 / 0 / 5 |
| Spanish | 20 | 75 / 10 / 15 | 100 / 0 / 0 | 95 / 0 / 5 | 95 / 0 / 5 | 85 / 0 / 15 |
| Finnish | 20 | 70 / 10 / 20 | 75 / 0 / 25 | 75 / 0 / 25 | 80 / 0 / 20 | 65 / 0 / 35 |
| French | 20 | 80 / 0 / 20 | 95 / 0 / 5 | 100 / 0 / 0 | 90 / 0 / 10 | 90 / 0 / 10 |
| Hebrew | 20 | 45 / 0 / 55 | 90 / 0 / 10 | 80 / 0 / 20 | 70 / 0 / 30 | 45 / 0 / 55 |
| Hungarian | 20 | 85 / 5 / 10 | 55 / 0 / 45 | 85 / 0 / 15 | 60 / 0 / 40 | 55 / 0 / 45 |
| Italian | 20 | 90 / 0 / 10 | 90 / 0 / 10 | 95 / 0 / 5 | 85 / 0 / 15 | 65 / 0 / 35 |
| Japanese | 20 | 95 / 0 / 5 | 95 / 0 / 5 | 90 / 0 / 10 | 85 / 5 / 10 | 80 / 0 / 20 |
| Khmer | 20 | 75 / 0 / 25 | 70 / 0 / 30 | 55 / 0 / 45 | 75 / 0 / 25 | 50 / 0 / 50 |
| Korean | 20 | 85 / 5 / 10 | 90 / 0 / 10 | 85 / 0 / 15 | 95 / 0 / 5 | 75 / 0 / 25 |
| Malay | 20 | 85 / 0 / 15 | 80 / 0 / 20 | 75 / 0 / 25 | 95 / 0 / 5 | 70 / 0 / 30 |
| Dutch | 20 | 80 / 5 / 15 | 85 / 0 / 15 | 60 / 0 / 40 | 65 / 0 / 35 | 60 / 0 / 40 |
| Norwegian | 20 | 90 / 0 / 10 | 90 / 0 / 10 | 85 / 0 / 15 | 70 / 0 / 30 | 60 / 0 / 40 |
| Polish | 20 | 95 / 0 / 5 | 95 / 0 / 5 | 90 / 0 / 10 | 65 / 0 / 35 | 55 / 0 / 45 |
| Portuguese | 20 | 80 / 0 / 20 | 85 / 0 / 15 | 95 / 0 / 5 | 80 / 0 / 20 | 65 / 0 / 35 |
| Russian | 20 | 65 / 0 / 35 | 90 / 0 / 10 | 95 / 0 / 5 | 70 / 0 / 30 | 45 / 0 / 55 |
| Swedish | 20 | 85 / 0 / 15 | 60 / 0 / 40 | 85 / 0 / 15 | 80 / 0 / 20 | 55 / 0 / 45 |
| Thai | 20 | 100 / 0 / 0 | 100 / 0 / 0 | 100 / 0 / 0 | 95 / 0 / 5 | 75 / 0 / 25 |
| Turkish | 20 | 75 / 10 / 15 | 80 / 0 / 20 | 85 / 0 / 15 | 65 / 0 / 35 | 65 / 0 / 35 |
| Vietnamese | 20 | 90 / 5 / 5 | 85 / 0 / 15 | 85 / 0 / 15 | 85 / 0 / 15 | 85 / 0 / 15 |
| Chinese (simplified) | 20 | 95 / 0 / 5 | 90 / 0 / 10 | 100 / 0 / 0 | 80 / 0 / 20 | 65 / 0 / 35 |
| Chinese (Hong Kong) | 20 | 90 / 5 / 5 | 80 / 0 / 20 | 70 / 0 / 30 | 75 / 0 / 25 | 80 / 0 / 20 |
| Chinese (traditional) | 20 | 100 / 0 / 0 | 85 / 0 / 15 | 75 / 0 / 25 | 90 / 0 / 10 | 80 / 0 / 20 |
| **All** | 520 | 84 / 2 / 14 | 85 / 0 / 15 | 85 / 0 / 15 | 80 / 0 / 20 | 67 / 0 / 33 |

The same 20 questions in every language, so one question is worth 5 points. Differences of 10 points between two languages or two models mean little.

## Seconds per card

| Model | Under 50 characters | 50 to 99 | 100 or more |
|---|--:|--:|--:|
| `gemma4:e4b` | 0.2 s (max 0.2) | 0.2 s (max 0.4) | 0.3 s (max 0.4) |
| `qwen3:8b` | 0.2 s (max 0.5) | 0.2 s (max 0.9) | 0.3 s (max 0.5) |
| `qwen3.5:4b` | 0.2 s (max 0.6) | 0.3 s (max 2.4) | 0.4 s (max 2.1) |
| `qwen3.5:9b` | 0.3 s (max 0.7) | 0.3 s (max 0.8) | 0.6 s (max 0.8) |
| `gemma3:12b` | 1.0 s (max 8.3) | 1.1 s (max 2.4) | 1.3 s (max 4.5) |

Median and slowest card, one at a time, on an RTX 3080 (10 GB) with the model already loaded. `gemma3:12b` doesn't fit entirely in 10 GB next to the other programs of that computer. The add-on prepares the next cards while you review, so you rarely wait for these times.

## Real decks

On 40 cards of a shared Python deck, `qwen3:8b` got 93 / 3 / 5. On 40 cards of a shared probability deck, full of formulas and bold text, it got 40 / 55 / 5: more than half kept their original wording. Those decks belong to their authors, so they aren't in this repository.

## Method

- `cards.txt` has the cards written for this test. `questions.json` has questions from [MKQA](https://github.com/apple/ml-mkqa), which people translated into 26 languages. MKQA has no formulas or code, and many of its questions are about films, songs and sport.
- `benchmark.py run` uses the add-on's own code and default settings.
- `claude-sonnet-5-6` judges each wording. `claude-opus-5-6` judged 200 wordings of an earlier run again and agreed on 199. No native speaker checked the languages.
- The prompt was chosen on other cards (`"split": "dev"`). One change came from a first run on these test cards: the prompt had an example in French, and `gemma3:12b` replied in French to English cards.
- With the prompt of version 1.5.0, `qwen3:8b` changed the meaning of 21% of the questions in 26 languages, instead of 14%.

```sh
python3 tests/benchmark/benchmark.py run my-run qwen3:8b
python3 tests/benchmark/benchmark.py judge my-run   # needs the `claude` command
python3 tests/benchmark/benchmark.py report my-run
python3 tests/benchmark/benchmark.py speed qwen3:8b
```

## License

`questions.json` and the files in `results/` contain questions from MKQA (Longpre, Lu and Daiber, 2021), under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Some question marks were added, and the results add reworded versions. The rest is under the repository's MIT license.
