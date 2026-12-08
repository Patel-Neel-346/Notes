"""CLI tool to inspect token boundaries and visualize BPE merges step by step."""

import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from minitokenizer import BasicTokenizer, RegexTokenizer, get_stats, merge


def inspect_tokens(tok, text: str) -> None:
    ids = tok.encode(text)
    print(f"Input: {text}\n")
    for idx_pos, tid in enumerate(ids, start=1):
        raw = tok.vocab[tid] if hasattr(tok, "vocab") else tok.decode_single_token_bytes(tid)
        rendered = raw.decode("utf-8", errors="replace")
        print(f"Token {idx_pos}:")
        print(f"  ID: {tid}")
        print(f"  Bytes: {raw!r}")
        print(f"  Text: {rendered}")
        print()


def visualize_merges(corpus: str, sample_word: str, vocab_size: int = 320) -> None:
    tok = BasicTokenizer()
    tok.train(corpus, vocab_size=vocab_size, verbose=False)

    print(f"=== Learned Merges on '{sample_word}' (trained vocab_size={vocab_size}) ===")
    ids = list(sample_word.encode("utf-8"))
    step = 0
    print(f"Initial:\n  {' '.join(tok.vocab[i].decode('utf-8', errors='replace') for i in ids)}\n")

    while len(ids) >= 2:
        stats = get_stats(ids)
        pair = min(stats, key=lambda p: tok.merges.get(p, float("inf")))
        if pair not in tok.merges:
            break
        new_id = tok.merges[pair]
        ids = merge(ids, pair, new_id)
        step += 1
        rendered_parts = " ".join(tok.vocab[i].decode("utf-8", errors="replace") for i in ids)
        print(f"Merge {step} ({tok.vocab[pair[0]]!r} + {tok.vocab[pair[1]]!r} -> {tok.vocab[new_id]!r}, id={new_id}):")
        print(f"  {rendered_parts}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect tokens and visualize BPE merges.")
    parser.add_argument("text", nargs="?", default="Hello world!", help="Input text to inspect")
    parser.add_argument("--gpt2", action="store_true", help="Use tiktoken gpt2 reference encoding")
    parser.add_argument("--merge-word", default="painted", help="Word to visualize BPE merges on")
    args = parser.parse_args()

    verdict_path = os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..", "..", "..", "..",
            "Lecture 7 - Code an LLM Tokenizer from Scratch in Python",
            "code",
            "the-verdict.txt",
        )
    )
    with open(verdict_path, "r", encoding="utf-8") as f:
        corpus = f.read()

    if args.gpt2:
        import tiktoken
        ref = tiktoken.get_encoding("gpt2")
        inspect_tokens(ref, args.text)
    else:
        tok = RegexTokenizer()
        tok.train(corpus, vocab_size=320)
        inspect_tokens(tok, args.text)

    visualize_merges(corpus, args.merge_word, vocab_size=320)


if __name__ == "__main__":
    main()

