---
tags: [llm, gpt-20m, training]
---

# Loss, Backpropagation, Optimizer

## The training loop

```text
take a batch -> guess -> measure error -> find the direction -> update -> repeat
```

## Cross-entropy loss

```text
loss = -log(probability given to the correct next token)
```

| Probability of right token | Loss |
| --- | --- |
| 1.0 | 0 |
| 0.5 | 0.69 |
| 0.01 | 4.6 |
| 1 / 50257 (random guess) | 10.8 |

So an untrained model starts near **10.8**.

**Perplexity** = `e^loss`: roughly how many tokens the model hesitates between.

## Backpropagation

Works out, for every parameter, how the loss changes if it changes. That is the
**gradient**. PyTorch does it for us.

## AdamW

The optimizer. It moves each weight against its gradient, keeps a memory of past
gradients, and shrinks weights a little (**weight decay**, ours 0.1, not on
norms).

## Learning rate

The step size. Ours **warms up** to 0.0006 over 1,000 steps, then falls along a
**cosine** curve to 0.00006.

## Gradient clipping

If the gradients are too large (above 1.0), scale them down.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/training/loss.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/training/loss.py): cross-entropy
- [`src/gpt20m/training/schedule.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/training/schedule.py): warm-up and cosine
- [`src/gpt20m/training/trainer.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/training/trainer.py): the loop, AdamW, clipping
