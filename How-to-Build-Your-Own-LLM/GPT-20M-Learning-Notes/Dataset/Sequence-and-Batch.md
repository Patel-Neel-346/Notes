---
tags: [llm, gpt-20m, dataset]
---

# Sequence, Window, Batch

## Sequence

Tokens in order. Order matters: "dog bites man" is not "man bites dog".

## Context length

The most tokens the model can look at in one go. A **window** is a piece of the
text with that many tokens.

## Input and target

The target is the input moved **one step ahead**. With context length 4:

```text
input   : The  cat  sat  on
target  : cat  sat  on   the
```

So one window gives 4 practice questions:

| Model sees | Should guess |
| --- | --- |
| The | cat |
| The cat | sat |
| The cat sat | on |
| The cat sat on | the |

The text itself is the answer key. Nobody has to label it. This is called
**self-supervised learning**.

## Stride

How far the window moves each time. Text: `The cat sat on the mat .`

```text
stride 1:  [The cat sat on] [cat sat on the] [sat on the mat]   overlapping
stride 4:  [The cat sat on]                                     no overlap
```

(With stride 4 the rest is too short for a second window.)

## Batch

Several windows processed together, which is faster.

```text
batch_size = 2, context_length = 4

[[ The, cat, sat, on ],
 [ cat, sat, on,  the ]]     shape (2, 4) = (batch, tokens)
```

- **Epoch**: one full pass over the training data
- **Shuffle**: mix the order of windows each epoch
- **drop_last**: skip a final batch that is not full

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/data/dataset.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/data/dataset.py): `GPTDataset`, `create_dataloader`
