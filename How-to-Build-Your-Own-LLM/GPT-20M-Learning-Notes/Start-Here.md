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

**Attention/**: tokens share information
1. [[Why-Attention]]
2. [[Query-Key-Value]]
3. [[Attention-Worked-Example]]

**Positional-Encoding/**: word order
- [[Positional-Encoding]]

**Multi-Head-Attention/**
- [[Multi-Head-Attention]]

**Transformer-Block/**
1. [[Layer-Norm-and-Feed-Forward]]
2. [[Transformer-Block]]

**Full-Model/**
- [[GPT-Architecture]]

**Training/**
1. [[Loss-and-Optimizer]]
2. [[Running-a-Training]]

**Generation/** and **Evaluation/**
- [[Text-Generation]]
- [[Evaluation]]

**Papers/**
- [[Core-Papers]]
- [[Training-and-Data-Papers]]

**Project/**: how the code is organised
- [[Project-and-Testing]]

**Reference/**
- [[Vocabulary]]
- [[Self-Check]]
- [[Modern-Topics]]

## Progress (code)

- [x] Tokenizer, dataset, embeddings
- [x] Self, causal and multi-head attention
- [x] Transformer block and full model
- [x] Training, generation and evaluation code
- [ ] Trial run on Colab
- [ ] Full pretraining
- [ ] Instruction fine-tuning

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT/tree/feat/final-model)
