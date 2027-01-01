---
tags: [llm, gpt-20m, transformer]
---

# Transformer Block

```text
x = x + attention(norm(x))
x = x + feed_forward(norm(x))
```

## Residual (shortcut) connection

The `x +` part. The layer only has to learn a **change**, and gradients have a
direct road back. Without it, deep networks train badly.

## Pre-norm

The norm comes **before** each layer, as in GPT-2. The 2017 paper put it after.
Pre-norm trains more steadily.

## Stacking

Output shape equals input shape, so blocks stack. We use 9. Early layers tend to
handle simple patterns and later ones broader meaning.

## Parameters in one block

| Part | Parameters |
| --- | --- |
| Q, K, V, output (4 x 256 x 256) | 262,144 |
| Feed-forward (2 x 256 x 1024) | 524,288 |
| Two norms (4 x 256) | 1,024 |
| **Total** | **787,456** |

See [[Layer-Norm-and-Feed-Forward]].

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/model/block.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/model/block.py): `TransformerBlock`
