"""Lecture 8 — Testing OpenAI's tiktoken BPE Tokenizer."""

import importlib.metadata
import os
import tiktoken


def main():
    print("tiktoken version:", importlib.metadata.version("tiktoken"))

    # 1. Compare OpenAI encodings on the same text
    sample = "Hello, do you like tea? <|endoftext|> In the sunlit terraces of someunknownPlace."
    for name in ("gpt2", "cl100k_base", "o200k_base"):
        enc = tiktoken.get_encoding(name)
        ids = enc.encode(sample, allowed_special={"<|endoftext|>"})
        pieces = [enc.decode_single_token_bytes(i) for i in ids]
        print(f"\n[{name}] vocab_size={enc.n_vocab}, num_tokens={len(ids)}")
        print("  IDs:   ", ids)
        print("  Pieces:", pieces)
        assert enc.decode(ids) == sample

    # 2. Unknown / gibberish word test (zero <|unk|> tokens needed)
    gpt2 = tiktoken.get_encoding("gpt2")
    weird = "Akwirw ier"
    weird_ids = gpt2.encode(weird)
    weird_pieces = [gpt2.decode_single_token_bytes(i) for i in weird_ids]
    print(f"\nUnknown word test '{weird}':")
    print("  IDs:   ", weird_ids)
    print("  Pieces:", weird_pieces)
    print("  Decoded:", gpt2.decode(weird_ids))
    assert gpt2.decode(weird_ids) == weird

    # 3. Tokenize 'the-verdict.txt' from Lecture 7 if present
    verdict_path = os.path.join(
        os.path.dirname(__file__),
        "..", "..",
        "Lecture 7 - Code an LLM Tokenizer from Scratch in Python",
        "code",
        "the-verdict.txt",
    )
    if os.path.isfile(verdict_path):
        with open(verdict_path, "r", encoding="utf-8") as f:
            raw_text = f.read()
        verdict_ids = gpt2.encode(raw_text)
        print(f"\n'the-verdict.txt' -> {len(raw_text)} chars -> {len(verdict_ids)} GPT-2 BPE tokens")

    print("\nAll tiktoken tests passed!")


if __name__ == "__main__":
    main()

