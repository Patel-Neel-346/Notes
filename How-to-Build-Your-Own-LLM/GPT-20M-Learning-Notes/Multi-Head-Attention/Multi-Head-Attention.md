---
tags: [llm, gpt-20m, attention, multi-head]
source: "Param.dev, How Positional Encoding & Multi-Head Attention Powers Transformers? (Feb 2025)"
---

# Multi-Head Attention

Read [[Query-Key-Value]] first.

> [!info] Source blog
> [How Positional Encoding & Multi-Head Attention Powers Transformers?](https://medium.com/@paramahuja04/how-positional-encoding-multi-head-attention-powers-transformers-cad827f6700f) by Param.dev.

## Why one head is not enough

One head gives one set of weights per token. Language has many relations at once:

| Case | Example |
| --- | --- |
| Word with two meanings | river **bank**, money **bank** |
| Unclear pronoun | John gave Mark **his** book |
| Far apart words | The **dog** that chased the cat **ran** |
| Negation | I did **not** see John |
| Unstated cause | He did not study, **so** he failed |

Several heads can each learn a different relation. Training decides which; no head
is told its job, and they are not always easy to explain.

## How it works

1. Make Q, K, V for every token
2. Split each into `h` smaller pieces (heads)
3. Each head does attention on its own piece
4. Join the results
5. Multiply by an output matrix `W_O`, which mixes what the heads found

```text
head_size = d_model / h
```

| | Paper | Ours |
| --- | --- | --- |
| d_model | 512 | 256 |
| Heads | 8 | 8 |
| Head size | 64 | 32 |

## Shapes

```text
x                 (batch, tokens, 256)
Q, K, V           (batch, 8, tokens, 32)
weights           (batch, 8, tokens, tokens)
joined            (batch, tokens, 256)
after W_O         (batch, tokens, 256)
```

Splitting costs about the same as one big head.

## Blog corrections

- `1x51` is a typo for `1x512`.
- Q, K, V for one word are `1x64` **per head**, 512 only all together.
- `W_O` means **output**. It mixes the heads; it does not rank them.
- The original 8 heads x 3 gives 24 matrices of `512x64`, plus `W_O`.

## Causal

GPT blocks later tokens in every head. See [[Attention-Worked-Example]].

**BertViz** is a tool that draws which words each head looks at.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/attention/multi_head.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/attention/multi_head.py): `MultiHeadAttention`, the one the model uses
- [`src/gpt20m/attention/causal_attention.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/attention/causal_attention.py): one causal head, with dropout
- [`tests/unit/test_causal_attention.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/tests/unit/test_causal_attention.py): proves a future token changes nothing earlier
