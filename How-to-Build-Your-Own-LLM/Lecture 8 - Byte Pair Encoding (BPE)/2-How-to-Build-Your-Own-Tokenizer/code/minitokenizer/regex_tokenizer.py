"""Regex-split Byte-Level BPE Tokenizer with special-token security controls."""

from __future__ import annotations

from typing import Collection, Literal

import regex as re

from .base import Tokenizer, get_stats, merge

# Patterns matching OpenAI's tiktoken_ext/openai_public.py
GPT2_SPLIT_PATTERN = (
    r"""'(?:[sdmt]|ll|ve|re)| ?\p{L}++| ?\p{N}++| ?[^\s\p{L}\p{N}]++|\s++$|\s+(?!\S)|\s"""
)
GPT4_SPLIT_PATTERN = (
    r"""'(?i:[sdmt]|ll|ve|re)|[^\r\n\p{L}\p{N}]?+\p{L}++|\p{N}{1,3}+| ?[^\s\p{L}\p{N}]++[\r\n]*+|\s++$|\s*[\r\n]|\s+(?!\S)|\s"""
)


class RegexTokenizer(Tokenizer):
    """GPT-2 / GPT-4 style BPE with regex pre-tokenization and special tokens."""

    def __init__(self, pattern: str | None = None) -> None:
        super().__init__()
        self.pattern = GPT4_SPLIT_PATTERN if pattern is None else pattern
        self.compiled_pattern = re.compile(self.pattern)
        self.inverse_special_tokens: dict[int, str] = {}

    def register_special_tokens(self, special_tokens: dict[str, int]) -> None:
        """Register reserved strings like {'<|endoftext|>': 100257} with collision checks."""
        base_vocab_limit = 256 + len(self.merges)
        seen_ids: set[int] = set()
        for tok, idx in special_tokens.items():
            if not isinstance(tok, str) or not tok:
                raise ValueError(f"Special token must be a non-empty string, got: {tok!r}")
            if not isinstance(idx, int) or idx < base_vocab_limit:
                raise ValueError(
                    f"Special token {tok!r} ID {idx} collides with base/merged vocab (< {base_vocab_limit})"
                )
            if idx in seen_ids:
                raise ValueError(f"Duplicate special token ID: {idx}")
            seen_ids.add(idx)

        self.special_tokens = dict(special_tokens)
        self.inverse_special_tokens = {v: k for k, v in special_tokens.items()}
        self.vocab = self._build_vocab()

    def load(self, model_file: str) -> None:
        super().load(model_file)
        self.compiled_pattern = re.compile(self.pattern)
        self.inverse_special_tokens = {v: k for k, v in self.special_tokens.items()}

    def train(self, text: str, vocab_size: int, verbose: bool = False) -> None:
        assert vocab_size >= 256, "vocab_size must be at least 256"
        num_merges = vocab_size - 256

        text_chunks = re.findall(self.compiled_pattern, text)
        ids = [list(ch.encode("utf-8")) for ch in text_chunks]

        merges: dict[tuple[int, int], int] = {}
        vocab = {idx: bytes([idx]) for idx in range(256)}

        for i in range(num_merges):
            stats: dict[tuple[int, int], int] = {}
            for chunk_ids in ids:
                get_stats(chunk_ids, stats)
            if not stats:
                break
            pair = max(stats, key=stats.get)
            idx = 256 + i
            ids = [merge(chunk_ids, pair, idx) for chunk_ids in ids]
            merges[pair] = idx
            vocab[idx] = vocab[pair[0]] + vocab[pair[1]]
            if verbose:
                print(
                    f"merge {i + 1}/{num_merges}: {pair} -> {idx} "
                    f"({vocab[idx]!r}) had {stats[pair]} occurrences"
                )

        self.merges = merges
        self.vocab = vocab

    def _encode_chunk(self, text_bytes: bytes) -> list[int]:
        ids = list(text_bytes)
        while len(ids) >= 2:
            stats = get_stats(ids)
            pair = min(stats, key=lambda p: self.merges.get(p, float("inf")))
            if pair not in self.merges:
                break
            ids = merge(ids, pair, self.merges[pair])
        return ids

    def encode_ordinary(self, text: str) -> list[int]:
        """Encode `text` ignoring any special tokens."""
        chunks = re.findall(self.compiled_pattern, text)
        ids: list[int] = []
        for chunk in chunks:
            ids.extend(self._encode_chunk(chunk.encode("utf-8")))
        return ids

    def encode(
        self,
        text: str,
        allowed_special: Literal["all", "none", "none_raise"] | Collection[str] = "none_raise",
    ) -> list[int]:
        """Encode `text`, matching tiktoken's special-token safety policy."""
        if allowed_special == "all":
            special = self.special_tokens
        elif allowed_special == "none":
            special = {}
        elif allowed_special == "none_raise":
            special = {}
            for tok in self.special_tokens:
                if tok in text:
                    raise ValueError(
                        f"Encountered special token {tok!r} in text, "
                        "but allowed_special='none_raise'."
                    )
        elif isinstance(allowed_special, (set, frozenset, list, tuple)):
            special = {k: v for k, v in self.special_tokens.items() if k in allowed_special}
        else:
            raise ValueError(f"allowed_special={allowed_special!r} not understood")

        if not special:
            return self.encode_ordinary(text)

        ordered_specials = sorted(special, key=len, reverse=True)
        special_pattern = "(" + "|".join(re.escape(k) for k in ordered_specials) + ")"
        special_chunks = re.split(special_pattern, text)
        ids: list[int] = []
        for part in special_chunks:
            if part in special:
                ids.append(special[part])
            elif part:
                ids.extend(self.encode_ordinary(part))
        return ids

    def decode(self, ids: list[int]) -> str:
        part_bytes: list[bytes] = []
        for idx in ids:
            if idx in self.vocab:
                part_bytes.append(self.vocab[idx])
            elif idx in self.inverse_special_tokens:
                part_bytes.append(self.inverse_special_tokens[idx].encode("utf-8"))
            else:
                raise ValueError(f"Invalid token id: {idx}")
        return b"".join(part_bytes).decode("utf-8", errors="replace")

