---
tags: [llm, gpt-20m, generation]
---

# Text Generation

```text
prompt -> model -> scores for the next token -> pick one -> add it -> repeat
```

This is **autoregressive** generation. It stops at `<|endoftext|>` or a length
limit. Only the last 512 tokens are read.

| Method | What it does |
| --- | --- |
| Greedy | Always the best token. Safe but repetitive |
| Temperature | Divide scores by T. Low = careful, high = creative |
| Top-k | Choose among the k best |
| Top-p (nucleus) | Choose among the best that together reach probability p |

Our defaults: temperature 0.8, top-k 50.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/generation/sample.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/generation/sample.py): `choose_token` and `generate`
- [`scripts/generate.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/scripts/generate.py): `python3 run.py generate`
