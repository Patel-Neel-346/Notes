---
tags: [llm, gpt-20m, training]
---

# Running a Training

## Data preparation

1. Clean the text
2. Drop empty and identical documents
3. Split into **train** and **validation** (never mixed)
4. Tokenize and save as `train.bin`, `val.bin` (16-bit numbers)

Planned data: **TinyStories**, simple short stories.

## Words to know

| Word | Meaning |
| --- | --- |
| Step | One weight update |
| Gradient accumulation | Add 8 small batches before one update (batch 8 acts like 64) |
| Mixed precision | 16-bit maths: faster, less memory. T4 uses float16 |
| Checkpoint | Saved model, so training can resume |
| Seed | Makes random choices repeatable |
| Overfitting | Train loss falls but validation loss rises |

## Our plan

20,000 steps, about 655 million tokens.

| Machine | Time |
| --- | --- |
| Office PC, no GPU | about 22 days |
| Colab T4 | a few hours (estimate) |

## Status

- [x] Code written and tested on CPU
- [ ] Trial run on Colab
- [ ] Full pretraining
- [ ] Instruction fine-tuning (needed to answer questions; not coded)

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/data/prepare.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/data/prepare.py): cleaning, split, token files
- [`src/gpt20m/training/checkpoint.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/training/checkpoint.py): save and load
- [`configs/gpt20m.json`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/configs/gpt20m.json): training settings
- [`notebooks/train_colab.ipynb`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/notebooks/train_colab.ipynb): train on Google Colab
- [`scripts/train.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/scripts/train.py): command line
