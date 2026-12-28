"""Lecture 8 — Step-by-step trace of OpenAI's BPE algorithm via tiktoken._educational."""

import os
from tiktoken._educational import SimpleBytePairEncoding


def main():
    # 1. Load OpenAI's real GPT-2 merge rules into the educational Python BPE implementation
    enc = SimpleBytePairEncoding.from_tiktoken("gpt2")

    for sample in (" terraces", "someunknownPlace", "Akwirw ier"):
        print(f"\n=== Tracing GPT-2 BPE merges for {sample!r} ===")
        ids = enc.encode(sample, visualise="simple")
        print("Final Token IDs:", ids)
        print("Decoded Bytes:  ", enc.decode_tokens_bytes(ids))
        assert enc.decode(ids) == sample

    # 2. Train a tiny custom BPE tokenizer from scratch on 'the-verdict.txt'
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

        print("\n=== Training a mini BPE (vocab_size=300) on the-verdict.txt ===")
        mini_bpe = SimpleBytePairEncoding.train(
            training_data=raw_text[:3000],
            vocab_size=300,
            pat_str=enc.pat_str,
        )
        test_str = "Jack Gisburn painted."
        mini_ids = mini_bpe.encode(test_str, visualise="simple")
        print(f"Mini BPE encoded {test_str!r} -> {mini_ids}")
        print("Mini BPE pieces:", mini_bpe.decode_tokens_bytes(mini_ids))
        assert mini_bpe.decode(mini_ids) == test_str


if __name__ == "__main__":
    main()

