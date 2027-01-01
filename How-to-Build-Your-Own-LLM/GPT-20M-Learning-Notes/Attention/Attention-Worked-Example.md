---
tags: [llm, gpt-20m, attention, example]
---

# Worked Example

To keep it small, `Q = K = V = E` (no learned matrices).

```text
cat [1, 0]
sat [0, 1]
mat [1, 1]
```

## 1. Scores (every dot product)

```text
        cat  sat  mat
cat      1    0    1
sat      0    1    1
mat      1    1    2
```

## 2. Divide by sqrt(2), then softmax each row

```text
        cat   sat   mat
cat    0.40  0.20  0.40
sat    0.20  0.40  0.40
mat    0.25  0.25  0.50
```

## 3. Mix the vectors

```text
new cat = 0.40 x [1,0] + 0.20 x [0,1] + 0.40 x [1,1] = [0.80, 0.60]
new sat = [0.60, 0.80]
new mat = [0.75, 0.75]
```

"cat" was `[1, 0]`. Now it carries some of "sat" and "mat" too.

## Causal attention (what GPT uses)

GPT guesses the **next** token, so a token must not see the future. The later
positions are blocked **before** softmax (set to minus infinity).

```text
        cat   sat   mat
cat    1.00  0.00  0.00
sat    0.33  0.67  0.00
mat    0.25  0.25  0.50
```

```text
new cat = [1.00, 0.00]
new sat = [0.33, 0.67]
new mat = [0.75, 0.75]
```

So in "the bank by the river", "bank" **cannot** see "river", because it comes
later. The tokens at and after "river" are the ones that can use both.

BERT looks both ways. GPT looks only back.

## Multi-head attention (later)

Several attentions run side by side, each with its own matrices, so each can
learn a different kind of relation. Their results are joined.

## Where it sits

```text
token + position vectors -> [ attention -> feed-forward ] x many layers -> next token
                             \____ Transformer block ____/
```

Attention by itself ignores order. Order comes from the position vectors
([[Embeddings]]), and the causal mask decides who can see whom.

## Check myself

> [!question]- Why softmax?
> To turn scores into weights that add up to 1.

> [!question]- Shape of the weights for 4 tokens?
> (4, 4)

> [!question]- In causal attention, what can the first token see?
> Only itself.
