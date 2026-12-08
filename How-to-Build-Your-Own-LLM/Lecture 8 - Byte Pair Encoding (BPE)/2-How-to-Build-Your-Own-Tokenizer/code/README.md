# `minitokenizer` — Byte-Level BPE Tokenizer from Scratch

A clean, modular Python implementation of **Byte-Level Byte Pair Encoding (BPE)** modeled after Andrej Karpathy's `minbpe` and OpenAI's `tiktoken`.

## Repository Structure

```text
code/
├── pyproject.toml              # Package metadata & regex dependency
├── README.md                   # This guide
├── minitokenizer/
│   ├── __init__.py             # Public exports
│   ├── base.py                 # Tokenizer base class, get_stats(), merge(), save()/load()
│   ├── basic.py                # BasicTokenizer (pure-Python byte-level BPE)
│   └── regex_tokenizer.py      # RegexTokenizer (GPT-2/GPT-4 pre-tokenization + special tokens)
├── examples/
│   └── train_and_inspect.py    # Trains on the-verdict.txt and prints merge steps
├── tokenizer_playground.ipynb  # Interactive notebook (static input, file input, token viewer)
└── tests/
    └── test_tokenizer.py       # Unit tests (unittest)
```

## How It Works

1. **Base Representation (`0..255`):** Every string is converted to UTF-8 bytes (`text.encode("utf-8")`), guaranteeing zero `<|unk|>` tokens.
2. **Training (`max` frequency):** `get_stats()` counts adjacent pairs; `merge()` replaces the **most frequent** pair with the next ID (`256`, `257`, ...).
3. **Encoding (`min` merge rank):** `encode()` repeatedly merges whichever available pair has the **earliest learned rank** in `self.merges`.
4. **Decoding (`errors="replace"`):** `decode()` concatenates `self.vocab[id]` byte sequences and decodes UTF-8 safely.
5. **Regex & Special Tokens (`RegexTokenizer`):** Splits text with `GPT4_SPLIT_PATTERN` before BPE runs and enforces `allowed_special` (`"none_raise"` by default, matching `tiktoken`).

## How to Run

```bash
# Run the full test suite
"/home/neel/Desktop/Notes/How-to-Build-Your-Own-LLM/.venv/bin/python" -m unittest discover -s tests -v

# Run the training & inspection example on the-verdict.txt
"/home/neel/Desktop/Notes/How-to-Build-Your-Own-LLM/.venv/bin/python" examples/train_and_inspect.py
```

