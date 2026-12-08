"""Verify exact token-ID compatibility against OpenAI's official tiktoken GPT-2 encoding."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from minitokenizer import GPT2_SPLIT_PATTERN, RegexTokenizer


def _bpe_split(mergeable_ranks: dict[bytes, int], token: bytes, max_rank: int) -> list[bytes]:
    parts = [bytes([b]) for b in token]
    while True:
        min_idx = None
        min_rank = None
        for i, pair in enumerate(zip(parts[:-1], parts[1:])):
            rank = mergeable_ranks.get(pair[0] + pair[1])
            if rank is not None and (min_rank is None or rank < min_rank):
                min_idx = i
                min_rank = rank
        if min_rank is None or (max_rank is not None and min_rank >= max_rank):
            break
        assert min_idx is not None
        parts = parts[:min_idx] + [parts[min_idx] + parts[min_idx + 1]] + parts[min_idx + 2 :]
    return parts


def _recover_merges(mergeable_ranks: dict[bytes, int]) -> dict[tuple[int, int], int]:
    merges: dict[tuple[int, int], int] = {}
    for token, rank in mergeable_ranks.items():
        if len(token) == 1:
            continue
        pair = tuple(_bpe_split(mergeable_ranks, token, max_rank=rank))
        assert len(pair) == 2
        merges[(mergeable_ranks[pair[0]], mergeable_ranks[pair[1]])] = rank
    return merges


class GPT2CompatibleTokenizer(RegexTokenizer):
    """Wraps RegexTokenizer with GPT-2's official byte-shuffle and recovered merges."""

    def __init__(self, reference) -> None:
        super().__init__(pattern=GPT2_SPLIT_PATTERN)
        ranks = reference._mergeable_ranks
        self.byte_shuffle = {i: ranks[bytes([i])] for i in range(256)}
        self.inverse_byte_shuffle = {v: k for k, v in self.byte_shuffle.items()}
        self.merges = _recover_merges(ranks)
        # Reconstruct vocab using GPT-2's shuffled base byte ranks, then add special tokens
        self.register_special_tokens(dict(reference._special_tokens))
        vocab = {self.byte_shuffle[i]: bytes([i]) for i in range(256)}
        for (p0, p1), idx in self.merges.items():
            vocab[idx] = vocab[p0] + vocab[p1]
        for special, idx in self.special_tokens.items():
            vocab[idx] = special.encode("utf-8")
        self.vocab = vocab

    def _encode_chunk(self, text_bytes: bytes) -> list[int]:
        shuffled = bytes(self.byte_shuffle[b] for b in text_bytes)
        return super()._encode_chunk(shuffled)


class TestGPT2ReferenceCompatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import tiktoken
            cls.ref = tiktoken.get_encoding("gpt2")
        except Exception as exc:
            raise unittest.SkipTest(f"tiktoken gpt2 unavailable offline: {exc}")
        cls.tok = GPT2CompatibleTokenizer(cls.ref)

    def test_exact_gpt2_token_ids_across_diverse_inputs(self):
        samples = [
            "",
            "Hello, world!",
            "It's 2026, and they'll say we've built 123456 tokens.",
            "    def hello():\n        return 'terraces'\n",
            "Hello world! नमस्ते 🙂",
            "café 안녕하세요 こんにちは مرحبا 🚀🔥",
            "Akwirw ier -- someunknownPlace!",
            "   trailing spaces   ",
        ]
        for text in samples:
            with self.subTest(text=text):
                expected = self.ref.encode(text)
                actual = self.tok.encode(text)
                self.assertEqual(actual, expected)
                self.assertEqual(self.tok.decode(actual), text)

    def test_gpt2_special_token_compatibility(self):
        text = "Doc 1<|endoftext|>Doc 2"
        self.assertEqual(
            self.tok.encode(text, allowed_special={"<|endoftext|>"}),
            self.ref.encode(text, allowed_special={"<|endoftext|>"}),
        )
        # Literal <|endoftext|> treated as ordinary text when allowed_special="none"
        self.assertEqual(
            self.tok.encode(text, allowed_special="none"),
            self.ref.encode(text, disallowed_special=()),
        )


if __name__ == "__main__":
    unittest.main()

