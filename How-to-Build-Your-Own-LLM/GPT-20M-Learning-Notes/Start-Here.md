---
tags: [llm, gpt-20m, index]
project: GPT-20M
---

# GPT-20M: Start Here

My learning notes from building a small GPT from scratch.

## The one idea

An LLM does one job: **given some tokens, guess the next one.**
To write a sentence it guesses, adds the guess to the end, and guesses again.

## The pipeline

```text
text -> tokens -> token IDs -> windows -> batch -> vectors -> attention -> ... -> next token
        \______________________ built _____________________/   \______ not built _______/
```

## Folders, in reading order

**Tokenizer/**: text to numbers
- [[Tokenizer-and-BPE]]

**Dataset/**: numbers to practice questions
- [[Sequence-and-Batch]]

**Embeddings/**: numbers to vectors
- [[Embeddings]]

**Attention/**: learning now, not coded yet
1. [[Why-Attention]]
2. [[Query-Key-Value]]
3. [[Attention-Worked-Example]]

**Project/**: how the code is organised
- [[Project-and-Testing]]

**Reference/**: look things up and test myself
- [[Vocabulary]]
- [[Self-Check]]

## Progress

- [x] Tokenizer
- [x] Dataset (sequence, window, batch)
- [x] Token and positional embeddings
- [ ] Self-attention (next)
- [ ] Causal and multi-head attention
- [ ] Transformer block
- [ ] Full model
- [ ] Training
- [ ] Text generation
