---
tags: [llm, gpt-20m, quiz]
---

# Self-Check

Answer first, then open.

> [!question]- What does an LLM do?
> Guesses the next token.

> [!question]- Is `cat` the same token as ` cat`?
> No. The space is part of the token, so the IDs differ (9246 and 3797).

> [!question]- Why BPE instead of whole words?
> Smaller vocabulary, and no unknown words.

> [!question]- Input is `I like red`. The text is `I like red apples`. Target?
> `like red apples`

> [!question]- What is the shape of a batch of 8 windows of 16 tokens?
> (8, 16)

> [!question]- After embedding that batch with D = 256, what shape?
> (8, 16, 256)

> [!question]- Why do we need positional embeddings?
> So the model knows the order of the tokens.

> [!question]- Do embeddings have meaning before training?
> No. They are random.

> [!question]- Why many heads?
> Each can learn a different relation.

> [!question]- 256 numbers and 8 heads: head size?
> 32

> [!question]- What does `x +` do in a block?
> It is a shortcut, so gradients flow and deep stacks train.

> [!question]- Loss of an untrained model here?
> About 10.8, the log of 50,257.

> [!question]- What does temperature 0 do?
> Always takes the most likely token.
