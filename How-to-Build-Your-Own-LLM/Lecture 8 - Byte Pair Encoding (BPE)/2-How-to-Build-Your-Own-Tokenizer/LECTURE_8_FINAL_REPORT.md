---
tags:
  - llm
  - tokenization
  - bpe
  - minitokenizer
  - audit-report
lecture: 8
series: Building Large Language Models from Scratch
related:
  - "[[8.3.Build-Your-Own-GPT-Tokenizer]]"
  - "[[0.LLM-and-AI-Agents-Roadmap]]"
---

# 📋 Lecture 8 Final Report — `minitokenizer` Reference & Audit Summary

> [!note] Status: **Ready for NanoGPT**
> `minitokenizer` passed a full second-stage technical audit (**17 / 17** tests, **300** randomized multilingual fuzz strings, **8** corrupted `.model` rejections, and exact GPT-2 token-ID parity on all tested cases). Keep this implementation and its saved `.model` / `.vocab` files for dataset preparation in NanoGPT.

---

## 1. End-to-End Pipeline Diagrams

### Encoding & Decoding Flow
```text
Raw Text ("Hello world! 🙂")
   │
   ▼  Special-Token Gate (allowed_special: none_raise / none / all / set)
   │
   ▼  Regex Pre-Tokenization (cl100k_base / gpt2 split pattern -> regex chunks)
   │
   ▼  UTF-8 Bytes per Chunk (integers 0..255)
   │
   ▼  BPE Merge Loop (lowest learned rank in self.merges within each chunk)
   │
   ▼  Integer Token IDs  ──▶  [NanoGPT Embedding Table Lookup]

Decode Path:
Integer Token IDs ──▶ self.vocab[id] (bytes) ──▶ b"".join(...) ──▶ UTF-8 (errors="replace") ──▶ Text
```

### Observed Encoding Trace (`"painted"`, `vocab_size=320` on `the-verdict.txt`)
*(Note: IDs `260`, `309`, and `316` are **not** the first three global merges in the corpus — they are the **first three applicable merges** for `"painted"`, corresponding to the **5th**, **54th**, and **61st** global merges learned during training, applied in ascending rank order `260 < 309 < 316`.)*

```text
Initial:          p  a  i  n  t  e  d
Applicable 1:     p  a  in  t  e  d      (b'i' + b'n'  -> b'in',  id=260, global merge #5)
Applicable 2:     p  a  in  t  ed        (b'e' + b'd'  -> b'ed',  id=309, global merge #54)
Applicable 3:     p  ain  t  ed          (b'a' + b'in' -> b'ain', id=316, global merge #61)
```

---

## 2. Complete Architecture of `minitokenizer`

```text
code/
├── pyproject.toml                  # Package metadata & regex>=2022.1.18 dependency
├── README.md                       # Documentation, differences & limitations
├── minitokenizer/
│   ├── __init__.py                 # Public exports
│   ├── base.py                     # Tokenizer base, get_stats(), merge(), save()/load()
│   ├── basic.py                    # BasicTokenizer (pure-Python byte-level BPE)
│   └── regex_tokenizer.py          # RegexTokenizer (regex pre-split + special tokens)
├── examples/
│   ├── train_and_inspect.py        # Trains on the-verdict.txt & prints merges
│   ├── inspect_tokenizer.py        # CLI token inspector + BPE merge visualizer
│   ├── experiment_report.py        # Vocab size vs. compression & speed experiment
│   └── benchmark.py                # Scalability & memory benchmarks (with tracemalloc)
├── tokenizer_playground.ipynb      # 16-cell interactive test notebook
└── tests/
    ├── test_tokenizer.py           # 15 unit, fuzzing, serialization & security tests
    └── test_gpt2_compatibility.py  # 2 GPT-2 exact token-ID reference tests
```

---

## 3. Major Functions & Classes

- **`get_stats(ids, counts=None)` ([base.py](code/minitokenizer/base.py)):** Counts frequency of every adjacent tuple `(ids[i], ids[i+1])` using `zip(ids, ids[1:])`.
- **`merge(ids, pair, idx)` ([base.py](code/minitokenizer/base.py)):** Scans left-to-right; replaces non-overlapping occurrences of `pair` with `idx` (`i += 2` on match, `i += 1` otherwise).
- **`Tokenizer._build_vocab()` ([base.py](code/minitokenizer/base.py)):** Reconstructs `token_id -> bytes` starting from `0..255`, then replaying `self.merges` in insertion order (`vocab[p0] + vocab[p1]`), plus `special_tokens`.
- **`Tokenizer.save(prefix)` & `load(model_file)` ([base.py](code/minitokenizer/base.py)):** Saves `.model` (version header, regex pattern, special tokens, merge list) and human-readable `.vocab`. `load()` validates headers, non-negative special counts, duplicate merges, out-of-range IDs, and special-token ID collisions.
- **`BasicTokenizer` ([basic.py](code/minitokenizer/basic.py)):** Pure-Python BPE over raw UTF-8 bytes without regex splitting or special tokens.
- **`RegexTokenizer` ([regex_tokenizer.py](code/minitokenizer/regex_tokenizer.py)):** Splits text into **regex-generated chunks** using `GPT4_SPLIT_PATTERN` (the **`cl100k_base` pre-tokenization pattern**) or `GPT2_SPLIT_PATTERN` and runs BPE independently **within each chunk** (so merges cannot cross chunk boundaries, though a chunk is defined by the regex rather than strictly linguistic words or punctuation). Enforces `register_special_tokens()` collision checks and `allowed_special` (`"none_raise"`, `"none"`, `"all"`, or set).

---

## 4. Training vs. Encoding Selection Rules

| Phase | Selection Rule | Why |
| :--- | :--- | :--- |
| **BPE Training** | `max(stats, key=stats.get)` (**most frequent pair**) | Discovers the highest-impact compression merges in the corpus |
| **BPE Encoding** | `min(stats, key=lambda p: self.merges.get(p, inf))` (**earliest learned rank**) | Later merges can depend on tokens created by earlier merges |

---

## 5. Test Coverage & Actual Results (**17 / 17 Passed in 1.383s**)

```text
Ran 17 tests in 1.383s — OK
```

- **GPT-2 Reference (`TestGPT2ReferenceCompatibility`):** Verified exact token-ID equality (`actual == expected`) and exact `decode()` round-trips against `tiktoken.get_encoding("gpt2")` across English prose, contractions, numbers, indented Python, Hindi (`नमस्ते`), Korean (`안녕하세요`), Japanese (`こんにちは`), Arabic (`مرحبا`), Emoji (`🙂🚀🔥`), gibberish (`Akwirw ier`), trailing spaces, and `<|endoftext|>` (`allowed_special={"<|endoftext|>"}` and `"none"`).
- **Algorithmic & Serialization (`TestAlgorithmicInvariants`):** Overlapping merges (`[1,1,1]`, `[1,1,1,1]`), lowest-rank priority, deterministic tie-breaking, zero merges (`vocab_size=256`), early stop with no repeated pairs, empty-merge save/load, 8 corrupted `.model` rejections, unknown IDs raising `ValueError`, `55k+` char stress test, and special-token collision/prefix checks.
- **Randomized Fuzzing (`TestPropertyBasedFuzzing`):** 300 seeded (`random.Random(42)`) random multilingual/whitespace/punctuation/emoji strings passed `decode(encode(s)) == s` on both `BasicTokenizer` and `RegexTokenizer`.
- **Regex Parity (`TestRegexSpecialAndReference`):** Verified `GPT2_SPLIT_PATTERN == tiktoken.get_encoding("gpt2")._pat_str` and `GPT4_SPLIT_PATTERN == tiktoken.get_encoding("cl100k_base")._pat_str` (exact `cl100k_base` pre-tokenization pattern).

---

## 6. GPT-2 Compatibility Boundaries

- **Verified:** When loaded with GPT-2's `bytes_to_unicode` byte-shuffle and recovered merges (`GPT2CompatibleTokenizer` in [test_gpt2_compatibility.py](code/tests/test_gpt2_compatibility.py)), `RegexTokenizer` produces **identical token IDs and decoded text** to `tiktoken` `gpt2` on all tested inputs.
- **Boundary:** Training `RegexTokenizer` from scratch starts from natural byte order `0..255` and learns merges from your local corpus — it will **not** produce OpenAI's GPT-2 token IDs unless initialized with GPT-2's vocabulary and byte-shuffle. Compatibility is established for tested cases, not claimed as an exhaustive proof for every possible input.

---

## 7. Environment, Reproducibility & Benchmark Analysis

### Environment & Reproducibility
- **Python:** `3.12.3` · **OS:** `Linux 7.0.0-42-generic (x86_64)` · **CPUs:** `4`
- **Dependencies:** `regex==2026.12.6` (runtime), `tiktoken==0.14.0` (reference/dev tests only)
- **Random Seed:** `random.Random(42)` for randomized fuzz tests; BPE training is deterministic (`dict` insertion order tie-breaking).

> [!important] Measurement Methodology Note
> Do **not** compare timings directly across `experiment_report.py` and `benchmark.py`:
> - **`experiment_report.py`** measures raw `time.perf_counter()` wall-clock speed **without** memory profiling (`0.281s` train at `vocab=300`).
> - **`benchmark.py`** enables Python `tracemalloc` during `train()` to capture peak heap allocations (`0.929s` train at `vocab=300`), which adds significant Python allocation-tracking overhead.

### A. Vocabulary Size Experiment (`experiment_report.py` — no `tracemalloc`)
`the-verdict.txt` (`20,480` UTF-8 bytes); unseen `"The quick brown fox jumps over 123456 cafés 🙂!"` (`50` UTF-8 bytes):

| Vocab Size | Corpus Tokens | Corpus Ratio | Train Time | Encode Speed | Unseen Tokens (Ratio) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| `256` | `20,480` | `1.00x` | `0.004s` | `1,614,214 tok/s` | `50` (`1.00x`) |
| `300` | `14,012` | `1.46x` | `0.281s` | `508,773 tok/s` | `44` (`1.14x`) |
| `400` | `10,612` | `1.93x` | `0.815s` | `295,626 tok/s` | `40` (`1.25x`) |
| `512` | `9,174` | `2.23x` | `1.332s` | `246,562 tok/s` | `35` (`1.43x`) |
| `800` | `7,484` | `2.74x` | `2.728s` | `184,837 tok/s` | `32` (`1.56x`) |

### B. Scalability & Memory Benchmark (`benchmark.py` — with `tracemalloc`)
| Corpus / Scale | Vocab Size | Tokens | Compression | Train Time | Encode Time & Speed | Decode Time | Peak Memory |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `the-verdict` (20 KB) | `256` | `20,480` | `1.00x` | `0.017s` | `0.012s` (`1,681,952 tok/s`) | `0.0026s` | `0.68 MB` |
| `the-verdict` (20 KB) | `300` | `14,012` | `1.46x` | `0.929s` | `0.030s` (`474,791 tok/s`) | `0.0014s` | `1.25 MB` |
| `the-verdict` (20 KB) | `400` | `10,612` | `1.93x` | `2.699s` | `0.037s` (`286,579 tok/s`) | `0.0009s` | `1.24 MB` |
| `the-verdict` (20 KB) | `512` | `9,174` | `2.23x` | `4.864s` | `0.039s` (`234,185 tok/s`) | `0.0009s` | `1.27 MB` |
| `20 KB (1x)` | `320` | `12,873` | `1.59x` | `1.281s` | `0.034s` (`377,620 tok/s`) | `0.0013s` | `1.23 MB` |
| `60 KB (3x)` | `320` | `38,619` | `1.59x` | `4.046s` | `0.094s` (`412,228 tok/s`) | `0.0059s` | `3.64 MB` |
| `200 KB (10x)` | `320` | `128,730` | `1.59x` | `14.465s` | `0.320s` (`402,250 tok/s`) | `0.0178s` | `12.10 MB` |

**Bottleneck:** `train()` and `encode()` re-scan token lists on every merge step ($O(M \cdot N)$ in pure Python) rather than maintaining an incremental priority heap (`tiktoken` in Rust).

---

## 8. Integrating `minitokenizer` with NanoGPT

When moving from Lecture 8 into **NanoGPT**, `minitokenizer` serves as the data-preprocessing and generation-decoding layer:

1. **Train/Validation Split First:** Split your raw corpus (e.g., 90% train / 10% validation) *before* training the tokenizer or creating batches, so validation text never leaks into BPE merge statistics or training batches.
2. **Text → Integer Token IDs:** Encode each split with `ids = tokenizer.encode(text)` and save them as flat integer arrays (e.g., `train.bin` and `val.bin`).
3. **Sliding-Window Input & Target Sequences:** For a context length `T` (`block_size`), sample contiguous slices shifted by `1` token for next-token prediction:
   ```text
   x = ids[i     : i + T    ]   # input context
   y = ids[i + 1 : i + T + 1]   # next-token targets
   ```
4. **Token IDs → Embedding Lookup:** Feed `x` into `nn.Embedding(vocab_size, n_embd)` (plus positional embeddings) to turn each integer ID into a dense vector.
5. **Vocabulary Size & Model Compatibility:** The model's `vocab_size` (embedding table rows and output LM-head width) **must** match `len(tokenizer.vocab)` (including any special tokens). Changing merge rules or vocab size invalidates trained embedding rows.
6. **Save Tokenizer Alongside Checkpoints:** Always save `tokenizer.save("checkpoints/run_01/tokenizer")` (`.model` + `.vocab`) next to every NanoGPT `.pt` checkpoint so inference and evaluation use the exact same `token_id ↔ bytes` mapping.

---

## 9. Known Limitations

1. **Speed at scale:** Suitable for educational corpora (KB–few MB); use `tiktoken` or Rust/C++ for multi-GB pre-training corpora.
2. **Single-line regex serialization:** `.model` stores `self.pattern` on one line, so custom patterns cannot contain literal `\n`.
