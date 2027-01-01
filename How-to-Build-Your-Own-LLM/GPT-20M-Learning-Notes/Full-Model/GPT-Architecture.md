---
tags: [llm, gpt-20m, architecture]
---

# The Full GPT Model

```text
token IDs                      (batch, tokens)
token + position embedding     (batch, tokens, 256)
9 x Transformer block          (batch, tokens, 256)
final layer norm               (batch, tokens, 256)
output layer                   (batch, tokens, 50257)  = logits
```

**Logits**: one raw score for every possible next token, at every position.

## Decoder-only

The 2017 Transformer had an **encoder** (reads the input) and a **decoder**
(writes the output), for translation. GPT keeps only the decoder style, with no
encoder. BERT keeps only the encoder.

## Parameters

| Part | Count |
| --- | --- |
| Token embedding | 12,865,792 |
| Position embedding | 131,072 |
| 9 blocks | 7,087,104 |
| Final norm | 512 |
| **Total** | **20,084,480** |

## Weight tying

The output layer reuses the token embedding table. This saves 12.9 million
parameters.

## Starting weights

Small random values (std 0.02). Smaller still for layers that add into a shortcut.

## Settings

context 512, d_model 256, heads 8, layers 9, feed-forward 1024, dropout 0.1.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/model/gpt.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/model/gpt.py): `GPT`, the whole model
- [`src/gpt20m/model/config.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/model/config.py): `GPTConfig`, the size settings
- [`docs/specification.md`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/docs/specification.md): every setting
