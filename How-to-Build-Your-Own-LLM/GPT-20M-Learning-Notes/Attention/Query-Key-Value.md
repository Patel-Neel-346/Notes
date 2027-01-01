---
tags: [llm, gpt-20m, attention, qkv]
---

# Query, Key, Value, Softmax

> [!info] Source blog
> [What is the Self-Attention Mechanism in Transformers?](https://medium.com/%40paramahuja04/what-is-the-self-attention-mechanism-in-transformers-4205070d719d) by Param.dev.

## Why three vectors?

Using the embedding directly has nothing to learn. So each token is multiplied
by three **learned** matrices:

| Vector | Made by | Means | Search analogy |
| --- | --- | --- | --- |
| **Query** | `Q = E x Wq` | What am I looking for? | Your search text |
| **Key** | `K = E x Wk` | What do I offer? | Page title |
| **Value** | `V = E x Wv` | What do I pass on? | Page content |

`E` is the table of token vectors in the sentence.

## The formula

```text
weights = softmax( Q x K(transposed) / sqrt(d_k) )
context = weights x V
```

`d_k` is the size of a key vector.

**Why divide by sqrt(d_k)?** With long vectors, dot products get large. Softmax
then gives almost everything to one token, and training learns slowly.

## Softmax

Turns any scores into positive numbers that add up to 1.

```text
softmax(x_i) = e^x_i / (sum of e^x_j)
```

Scores for "bank": river 5.2, money 3.8, the 1.1

```text
river 0.79    money 0.20    the 0.01
```

> [!note] Correction
> The blog shows 0.7, 0.2, 0.1. The real result is above. Softmax makes the
> biggest score stand out more.

## Shapes

For `T` tokens:

```text
Q, K, V    (T, d_k)
scores     (T, T)      every token against every token
weights    (T, T)      each row adds up to 1
context    (T, d_k)    one new vector per token
```

With a batch, add `batch` in front of each shape.

Every token **keeps its own** context vector. In GPT they are not added into one
vector for the sentence. The last token's output is used to guess the next
token.

Next: [[Attention-Worked-Example]]

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/attention/self_attention.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/attention/self_attention.py): Q, K, V and softmax
