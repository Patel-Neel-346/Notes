---
tags: [llm, gpt-20m, embeddings]
---

# Embeddings

A token ID is only a label. ID 3797 is not "bigger" in meaning than 319.
So each ID gets a **vector**: a list of numbers the model can learn from.

## Token embedding

A table with one row per token.

```text
50,257 rows (tokens)  x  D columns (numbers per token)

"The" (464)    -> row 464   -> [-1.19, -1.29,  0.00, -0.77]
" cat" (3797)  -> row 3797  -> [-0.44, -0.06, -0.67, -0.07]
```

- **D** is the **embedding dimension**. Here D = 4 to keep it readable.
- It is a lookup: no maths, just picking a row.

## Positional embedding

The token vector alone does not say **where** the token is. A second table has
one row per position.

```text
position 0 -> [-0.49,  0.47, -0.02, -1.11]
position 1 -> [-1.40, -0.13, -0.76, -1.05]
```

## Add them

```text
"The"        [-1.19, -1.29,  0.00, -0.77]
position 0 + [-0.49,  0.47, -0.02, -1.11]
           = [-1.68, -0.83, -0.02, -1.88]
```

(Values are rounded, so a last digit can be off by 0.01.)

## Shapes

```text
token IDs          (batch, tokens)      (2, 4)
token vectors      (batch, tokens, D)   (2, 4, 4)
position vectors          (tokens, D)      (4, 4)
result             (batch, tokens, D)   (2, 4, 4)
```

## Important

- The tables start **random**, so the numbers mean nothing yet.
- **Training** slowly changes them. Then similar tokens end up with similar
  vectors.
- These numbers are **parameters**. With D = 256 the token table alone has
  50,257 x 256 = **12.9 million**, more than half of my 20M budget.

## Dropout

During training, randomly set some values to zero so the model does not depend
too much on any one of them. Turned off when using the model.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/embeddings/embeddings.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/embeddings/embeddings.py): the three embedding classes
