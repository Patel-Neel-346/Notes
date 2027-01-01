---
tags: [llm, gpt-20m, glossary]
---

# Vocabulary

## Text and data

| Word | Simple meaning |
| --- | --- |
| Corpus | All the text used for training |
| Token | A piece of text |
| Token ID | The number of a token |
| Vocabulary | All the tokens the model knows |
| Tokenizer | Turns text into IDs and back |
| BPE | Builds tokens by joining frequent pairs |
| Sequence | Tokens in order |
| Context length | Most tokens seen at once |
| Stride | How far the window moves |
| Batch | Windows processed together |
| Epoch | One pass over all the data |

## Numbers

| Word | Simple meaning |
| --- | --- |
| Scalar | One number |
| Vector | A list of numbers |
| Matrix | A table of numbers |
| Tensor | Any of these, with any number of dimensions |
| Shape | Size of each dimension, like `(2, 4, 256)` |
| `dtype` | Kind of number: `long` (whole) or `float` (decimal) |

## Model

| Word | Simple meaning |
| --- | --- |
| Parameter | A number the model learns |
| Weights | Another name for most parameters |
| Embedding | The vector for a token or position |
| Layer | One step of the model |
| Forward pass | Input goes through to output |
| Gradient | Which way to change each parameter |
| Backward pass | Works out the gradients |
| Seed | Fixes the randomness so a run can be repeated |

## Attention

| Word | Simple meaning |
| --- | --- |
| Context vector | A token's vector after mixing in others |
| Dot product | Multiply matching numbers, then add |
| Attention score | Raw dot product of a query and a key |
| Attention weight | Score after softmax |
| Query, Key, Value | Looking for, offering, passing on |
| Softmax | Turns scores into weights that add up to 1 |

## Model and training

| Word | Simple meaning |
| --- | --- |
| Multi-head | Several attentions side by side |
| Causal mask | Hides future tokens |
| Loss | How wrong the guess was |
| Optimizer | Applies the changes to parameters |
| Checkpoint | A saved copy of the model |
| Logits | Raw scores before softmax |
| Layer norm | Keeps a vector's values in a steady range |
| GELU | Smooth activation function |
| Residual connection | Adds a layer's input to its output |
| Weight tying | Two layers share one table |
| Learning rate | Size of each update |
| Perplexity | e to the power of the loss |
| Temperature | Controls randomness when generating |
