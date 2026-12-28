"""Example: Train BasicTokenizer & RegexTokenizer on the-verdict.txt and inspect merges."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from minitokenizer import BasicTokenizer, RegexTokenizer


def main() -> None:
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

    print(f"Loaded corpus: {len(corpus)} chars, {len(corpus.encode('utf-8'))} UTF-8 bytes\n")

    print("=== Training BasicTokenizer (vocab_size=266, 10 merges) ===")
    basic = BasicTokenizer()
    basic.train(corpus, vocab_size=266, verbose=True)

    sample = "Jack Gisburn painted, you know! 🙂"
    ids = basic.encode(sample)
    print(f"\nBasic encode({sample!r}) -> {ids}")
    print(f"Basic decode -> {basic.decode(ids)!r}\n")

    print("=== Training RegexTokenizer (vocab_size=300) + Special Token ===")
    regex_tok = RegexTokenizer()
    regex_tok.train(corpus, vocab_size=300, verbose=False)
    regex_tok.register_special_tokens({"<|endoftext|>": 300})

    doc = "Jack Gisburn painted.<|endoftext|>Hello नमस्ते!"
    reg_ids = regex_tok.encode(doc, allowed_special={"<|endoftext|>"})
    print(f"Regex encode({doc!r}) -> {reg_ids}")
    print(f"Regex decode -> {regex_tok.decode(reg_ids)!r}")


if __name__ == "__main__":
    main()

