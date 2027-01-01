---
tags: [python, gpt-20m, testing]
---

# Project and Testing

## Folders

```text
GPT-20M/
├── src/gpt20m/          the real code
│   ├── tokenizer/
│   ├── data/
│   ├── embeddings/
│   └── validation.py    shared input checks
├── tests/unit/          one part alone
├── tests/integration/   parts working together
├── scripts/             runnable demos
├── docs/                explanations
└── run.py               short commands
```

## Commands

```bash
python3 run.py setup     # first time on a computer
python3 run.py demo      # see a sentence go through
python3 run.py test      # run all tests
python3 run.py check     # everything, before a commit
```

## Words

| Word | Meaning |
| --- | --- |
| Virtual environment (`.venv`) | A private box of packages for one project |
| PyTorch | Library for tensors and neural networks |
| pytest | Runs the tests |
| ruff | Finds mistakes and tidies code |
| mypy | Checks the types |
| CPU / GPU | GPU trains much faster; CPU is fine for writing and testing |

## What I learned

- A `str` is also a sequence, so `encode_documents("hello")` treated each letter
  as a document. Now it raises an error.
- Do not keep a copy of every window. Store the tokens once and slice when
  needed.
- Large token files can stay on disk with a NumPy **memmap**.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`docs/overview.md`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/docs/overview.md): the whole project explained
- [`run.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/run.py): the commands
