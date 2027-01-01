---
tags: [llm, gpt-20m, transformer]
---

# Layer Norm, GELU, Feed-Forward, Dropout

## Layer normalization

Rescales each token's vector to mean 0 and variance 1, then applies a learned
scale and shift.

```text
y = scale * (x - mean) / sqrt(variance + eps) + shift
```

Why: values stay in a steady range through many layers, so training is stable.

## GELU

A smooth activation, a soft form of ReLU. Small negative values pass a little
instead of becoming exactly 0.

Why: without a non-linear step, many linear layers equal one linear layer.

## Feed-forward network

```text
256 -> 1024 -> GELU -> 256
```

Applied to each token alone. **Attention mixes tokens, feed-forward processes
each one.** It holds about two thirds of a block's parameters.

## Dropout

Randomly sets some values to 0 while training (ours: 0.1), so the model does not
rely on any single one. Off when generating.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/model/layers.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/model/layers.py): `LayerNorm`, `GELU`, `FeedForward`, written by hand
