# `minitokenizer` — Byte-Level BPE Tokenizer from Scratch

A clean, modular Python implementation of **Byte-Level Byte Pair Encoding (BPE)** modeled after Andrej Karpathy's `minbpe` and OpenAI's `tiktoken`.

## Repository Structure

```text
code/
├── pyproject.toml                  # Package metadata & regex dependency
├── README.md                       # Architecture, differences, limitations & run guide
├── minitokenizer/
│   ├── __init__.py                 # Public exports
│   ├── base.py                     # Tokenizer base class, get_stats(), merge(), save()/load()
│   ├── basic.py                    # BasicTokenizer (pure-Python byte-level BPE)
│   └── regex_tokenizer.py          # RegexTokenizer (GPT-2/GPT-4 pre-tokenization + special tokens)
├── examples/
│   ├── train_and_inspect.py        # Trains on the-verdict.txt and prints merge steps
│   └── benchmark.py                # Reproducible train/encode/decode & memory benchmarks
├── tokenizer_playground.ipynb      # Interactive notebook (static input, file input, token viewer)
└── tests/
    ├── test_tokenizer.py           # Algorithmic, fuzzing, serialization & security tests
    └── test_gpt2_compatibility.py  # Exact token-ID verification vs. OpenAI tiktoken GPT-2
```

## `BasicTokenizer` vs. `RegexTokenizer`

| Feature | `BasicTokenizer` | `RegexTokenizer` |
| :--- | :--- | :--- |
| **Dependencies** | Pure Python stdlib only | Requires `regex` (`\p{L}`, `\p{N}`) |
| **Pre-tokenization** | None — BPE runs across the entire UTF-8 byte stream | Splits text first using `GPT4_SPLIT_PATTERN` / `GPT2_SPLIT_PATTERN` so merges never cross spaces/punctuation |
| **Special Tokens** | Not supported | Supports `register_special_tokens()` & `allowed_special` (`"none_raise"`, `"none"`, `"all"`, or set) |
| **Best Use** | Understanding raw BPE mechanics | Practical GPT-2 / GPT-4 style tokenization |

## Educational Core vs. Additional Engineering

- **From Karpathy's `minbpe` / Lecture:** UTF-8 byte base (`0–255`), `get_stats()`, non-overlapping `merge()`, training (`max` frequency) vs. encoding (`min` merge rank), `decode(..., errors="replace")`, `.model`/`.vocab` format, and regex pre-tokenization.
- **Additional Engineering Added Here:**
  - Modular `pyproject.toml` package layout + `unittest` & `benchmark.py` suite.
  - Strict `.model` header, bounds, duplicate-merge, and ID-collision validation in `base.py:load()`.
  - Special-token ID collision checks and longest-match-first regex splitting in `regex_tokenizer.py`.
  - Exact GPT-2 token-ID compatibility test (`GPT2CompatibleTokenizer` in `tests/test_gpt2_compatibility.py`) verified against `tiktoken.get_encoding("gpt2")`.

## Limitations & Compatibility Boundaries

- **Training / Encoding Speed:** `train()` and `encode()` re-scan token lists in pure Python ($O(M \cdot N)$ per merge/step), making large corpora (tens of MBs+) much slower than `tiktoken`'s Rust `BinaryHeap` implementation.
- **GPT-2 Byte-Shuffle:** Training from scratch starts with raw byte IDs `0..255` in natural order; matching OpenAI's released `gpt2` IDs requires applying GPT-2's `bytes_to_unicode` byte permutation (demonstrated in `tests/test_gpt2_compatibility.py`).
- **Single-Line Pattern Serialization:** `.model` stores `self.pattern` on one line, so custom regexes must not contain literal `\n` characters.

## How to Run

```bash
# Run the full test suite (unit, fuzzing, security, and GPT-2 reference compatibility)
"/home/neel/Desktop/Notes/How-to-Build-Your-Own-LLM/.venv/bin/python" -m unittest discover -s tests -v

# Run reproducibility & scalability benchmarks
"/home/neel/Desktop/Notes/How-to-Build-Your-Own-LLM/.venv/bin/python" examples/benchmark.py

# Run the training & inspection example on the-verdict.txt
"/home/neel/Desktop/Notes/How-to-Build-Your-Own-LLM/.venv/bin/python" examples/train_and_inspect.py
```
