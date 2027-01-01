---
tags: [llm, gpt-20m, position]
source: "Param.dev, How Positional Encoding & Multi-Head Attention Powers Transformers? (Feb 2025)"
---

# Positional Encoding

> [!info] Source blog
> [How Positional Encoding & Multi-Head Attention Powers Transformers?](https://medium.com/@paramahuja04/how-positional-encoding-multi-head-attention-powers-transformers-cad827f6700f) by Param.dev, in my own words, with corrections.

## The problem

Attention compares tokens but does not know their order. Without position,
"Tom chases Jerry" and "Jerry chases Tom" give each word the same result.

## Idea 1: use the number of the position

Tom = 1, chases = 2, Jerry = 3.

The trouble: numbers grow without limit. Position 5000 would drown the meaning
stored in the embedding.

## Idea 2: one sine wave

`sin(position)` stays between -1 and 1. But it repeats, so far apart positions
can look alike.

## Idea 3: many waves (the 2017 Transformer)

Each pair of dimensions gets a sine and a cosine, each pair slower than the last.

```text
PE(pos, 2i)   = sin(pos / 10000^(2i / d_model))
PE(pos, 2i+1) = cos(pos / 10000^(2i / d_model))
```

`pos` = position, `i` = pair number, `d_model` = vector size.

With `d_model = 4`:

```text
pos 0   [0.00,  1.00, 0.00, 1.00]
pos 1   [0.84,  0.54, 0.01, 1.00]
pos 2   [0.91, -0.42, 0.02, 1.00]
```

The first pair changes fast, the second slowly, like the hands of a clock.

## Add, do not join

Position values are **added** to the token vector, so the size stays `d_model`.
Joining them end to end would make every later layer bigger.

## Idea 4: learned positions (GPT, and ours)

Keep a table with one vector per position and let training fill it. It is simple
and works as well. The limit: the model cannot read past the table's length.

## Blog corrections

- It first says the waves are **appended**. They are **added**.
- The formula does not decide the number of pairs. It is always `d_model / 2`.
- Self-attention does not treat words independently. It compares them, but
  ignores their order.

See [[Embeddings]] and [[Modern-Topics]] (RoPE).

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/embeddings/embeddings.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/embeddings/embeddings.py): `PositionalEmbedding`, a learned table of 512 x 256
