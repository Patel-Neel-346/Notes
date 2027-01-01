---
tags: [llm, gpt-20m, attention]
source: "Param.dev, What is the Self-Attention Mechanism in Transformers? (Jan 2025), in my own words, with corrections"
---

# Why Attention

Read [[Embeddings]] first.

> [!info] Source blog
> [What is the Self-Attention Mechanism in Transformers?](https://medium.com/%40paramahuja04/what-is-the-self-attention-mechanism-in-transformers-4205070d719d) by Param.dev.
> The corrections to it are noted in these attention notes.

## The problem

After embedding, each token is **alone**. It knows nothing about the others.

The word "bank" gets the same token vector in both of these:

- "money in the **bank**"
- "the river **bank**"

That vector is **static** (same everywhere). We need a **dynamic** one that
changes with the sentence. This new vector is the **context vector**.

## Before Transformers

**RNN** and **LSTM** read one word at a time.

| Problem | Why |
| --- | --- |
| Forgets | Early words fade in long sentences |
| Slow | Words cannot be processed in parallel |

Attention (the 2017 paper *Attention Is All You Need*) lets every token look
**directly** at other tokens, all at once. That suits GPUs.

It is like being at a party: you listen to the voices that matter and ignore
the noise.

## Turning words into numbers

| Method | Idea | Weakness |
| --- | --- | --- |
| One-hot | Cat `[1,0,0]`, Sat `[0,1,0]` | Huge, no meaning |
| Bag of words | Count the words | Loses order |
| **Embeddings** | Learned list of numbers | Used in LLMs |

Words **used in similar ways** get similar vectors ("cat" near "dog"). In GPT
these are learned during training, not fixed in advance.

## The simple idea of self-attention

For each token:

1. Compare it with the tokens (a **score**)
2. Turn the scores into **weights** that add up to 1
3. New vector = weighted mix of the vectors

```text
new "cat" = w1 x cat + w2 x likes + w3 x pizza
```

The score is a **dot product**: multiply number by number, then add.

```text
[1, 0] . [1, 1] = (1 x 1) + (0 x 1) = 1
```

A bigger score means the two vectors point in a more similar direction.

> [!note] Score is not weight
> The **score** is the raw dot product. The **weight** is what we get after
> softmax. The blog uses the words as if they were the same.

Next: [[Query-Key-Value]]

## Blog corrections, all in one place

| The blog says | Correct |
| --- | --- |
| Score and attention weight are the same | Weight = score after softmax |
| `V = X x W_V` | `V = E x W_V` |
| `Y = W x E(transposed)` | `Y = W x E` |
| Softmax of 5.2, 3.8, 1.1 gives 0.7, 0.2, 0.1 | About 0.79, 0.20, 0.01 |
| `S` is the softmax function | `S` is the weights softmax produces |
| Context vectors are added into one | Each token keeps its own |
| Words that sound alike get similar vectors | Words **used** alike do |
| Embeddings are pre-defined | GPT learns them in training |
| (not mentioned) | GPT uses a causal mask |

**Also from the blog:** CNN models such as ByteNet and ConvS2S read less
one-by-one than RNNs, but need more layers to connect far apart words.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/attention/self_attention.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/attention/self_attention.py): `SelfAttention`
