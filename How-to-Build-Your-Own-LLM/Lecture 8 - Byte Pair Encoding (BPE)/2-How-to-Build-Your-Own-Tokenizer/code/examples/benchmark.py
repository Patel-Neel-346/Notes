"""Reproducible performance & scalability benchmark for minitokenizer."""

import os
import platform
import sys
import time
import tracemalloc

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from minitokenizer import RegexTokenizer


def benchmark_run(label: str, corpus: str, vocab_size: int) -> None:
    raw_bytes = len(corpus.encode("utf-8"))
    tok = RegexTokenizer()

    tracemalloc.start()
    t0 = time.perf_counter()
    tok.train(corpus, vocab_size=vocab_size)
    train_s = time.perf_counter() - t0
    _, peak_train = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    t1 = time.perf_counter()
    ids = tok.encode(corpus)
    enc_s = time.perf_counter() - t1

    t2 = time.perf_counter()
    decoded = tok.decode(ids)
    dec_s = time.perf_counter() - t2
    assert decoded == corpus

    ratio = raw_bytes / len(ids)
    enc_tps = len(ids) / enc_s if enc_s > 0 else float("inf")
    print(
        f"{label:<16} | vocab={vocab_size:<4} | tokens={len(ids):<7} | ratio={ratio:.2f}x | "
        f"train={train_s:.3f}s | enc={enc_s:.3f}s ({enc_tps:,.0f} tok/s) | "
        f"dec={dec_s:.4f}s | peak_mem={peak_train / (1024 * 1024):.2f} MB"
    )


def main() -> None:
    print(
        f"Environment: Python {platform.python_version()} | "
        f"OS: {platform.system()} {platform.release()} ({platform.machine()}) | "
        f"CPUs: {os.cpu_count()}"
    )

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
        verdict = f.read()

    print("\n1) Varying vocab_size on the-verdict.txt (20 KB):")
    for vs in (256, 300, 400, 512):
        benchmark_run("the-verdict", verdict, vs)

    print("\n2) Scaling synthetic corpus size (vocab_size=320):")
    for mult, label in ((1, "20 KB (1x)"), (3, "60 KB (3x)"), (10, "200 KB (10x)")):
        benchmark_run(label, verdict * mult, 320)


if __name__ == "__main__":
    main()
