---
tags: [llm, gpt-20m, evaluation]
---

# Evaluation

Measured on **validation** text the model never trained on.

| Measure | Meaning | Better |
| --- | --- | --- |
| Loss | Error of the next-token guess | Lower |
| Perplexity | `e^loss` | Lower |
| Accuracy | Top guess was right | Higher |
| Repetition rate | Generated text looping | Lower |

Numbers are not enough: **read the samples** too.

## Testing the code is different

**Unit tests** check one part, **integration tests** check parts together. Passing
tests mean the code works, not that the model is good.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/evaluation/metrics.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/evaluation/metrics.py): the measures
- [`scripts/evaluate.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/scripts/evaluate.py): `python3 run.py evaluate`
- [`scripts/smoke_run.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/scripts/smoke_run.py): `python3 run.py smoke`, whole pipeline
