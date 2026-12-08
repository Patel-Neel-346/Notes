"""Experiment: Compare vocabulary sizes on compression, speed, and unseen text."""

import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from minitokenizer import RegexTokenizer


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

    unseen = "The quick brown fox jumps over 123456 cafés 🙂!"
    raw_bytes = len(corpus.encode("utf-8"))
    unseen_bytes = len(unseen.encode("utf-8"))

    print(f"Corpus: the-verdict.txt ({raw_bytes} UTF-8 bytes)")
    print(f"Unseen: {unseen!r} ({unseen_bytes} UTF-8 bytes)\n")

    for vs in (256, 300, 400, 512, 800):
        tok = RegexTokenizer()
        t0 = time.perf_counter()
        tok.train(corpus, vocab_size=vs)
        train_s = time.perf_counter() - t0

        t1 = time.perf_counter()
        ids = tok.encode(corpus)
        enc_s = time.perf_counter() - t1

        unseen_ids = tok.encode(unseen)
        assert tok.decode(unseen_ids) == unseen
        ratio = raw_bytes / len(ids)
        tps = len(ids) / enc_s if enc_s > 0 else 0
        print(
            f"vocab={vs:<4} | corpus_tokens={len(ids):<6} | ratio={ratio:.2f}x | "
            f"train={train_s:.3f}s | enc_speed={tps:>9,.0f} tok/s | "
            f"unseen_tokens={len(unseen_ids):<2} (ratio={unseen_bytes/len(unseen_ids):.2f}x)"
        )


if __name__ == "__main__":
    main()

