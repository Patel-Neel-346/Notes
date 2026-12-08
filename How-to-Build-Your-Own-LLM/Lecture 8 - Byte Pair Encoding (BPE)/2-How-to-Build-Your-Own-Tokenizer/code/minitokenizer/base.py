"""Base Tokenizer interface, pair-counting helpers, and save/load utilities."""

from __future__ import annotations

import os
import unicodedata


def get_stats(
    ids: list[int], counts: dict[tuple[int, int], int] | None = None
) -> dict[tuple[int, int], int]:
    """Count frequency of every adjacent pair (ids[i], ids[i+1])."""
    counts = {} if counts is None else counts
    for pair in zip(ids, ids[1:]):
        counts[pair] = counts.get(pair, 0) + 1
    return counts


def merge(ids: list[int], pair: tuple[int, int], idx: int) -> list[int]:
    """Replace all non-overlapping occurrences of `pair` in `ids` with `idx`."""
    new_ids: list[int] = []
    i = 0
    while i < len(ids):
        # Check right boundary before reading ids[i + 1]; skip both items on match
        if i < len(ids) - 1 and ids[i] == pair[0] and ids[i + 1] == pair[1]:
            new_ids.append(idx)
            i += 2
        else:
            new_ids.append(ids[i])
            i += 1
    return new_ids


def _replace_control_characters(s: str) -> str:
    """Escape control characters (e.g. \\n) so .vocab files remain human-readable."""
    chars = []
    for ch in s:
        if unicodedata.category(ch)[0] != "C":
            chars.append(ch)
        else:
            chars.append(f"\\u{ord(ch):04x}")
    return "".join(chars)


def _render_token(t: bytes) -> str:
    s = t.decode("utf-8", errors="replace")
    return _replace_control_characters(s)


class Tokenizer:
    """Base class for Byte-Level BPE tokenizers."""

    def __init__(self) -> None:
        self.merges: dict[tuple[int, int], int] = {}
        self.pattern: str = ""
        self.special_tokens: dict[str, int] = {}
        self.vocab: dict[int, bytes] = self._build_vocab()

    def train(self, text: str, vocab_size: int, verbose: bool = False) -> None:
        raise NotImplementedError

    def encode(self, text: str) -> list[int]:
        raise NotImplementedError

    def decode(self, ids: list[int]) -> str:
        raise NotImplementedError

    def _build_vocab(self) -> dict[int, bytes]:
        """Reconstruct token_id -> bytes in exact merge insertion order."""
        vocab = {idx: bytes([idx]) for idx in range(256)}
        for (p0, p1), idx in self.merges.items():
            vocab[idx] = vocab[p0] + vocab[p1]
        for special, idx in self.special_tokens.items():
            vocab[idx] = special.encode("utf-8")
        return vocab

    def save(self, file_prefix: str) -> None:
        """Save `<prefix>.model` (merges/pattern/specials) and `<prefix>.vocab` (readable)."""
        os.makedirs(os.path.dirname(file_prefix) or ".", exist_ok=True)
        model_file = file_prefix + ".model"
        with open(model_file, "w", encoding="utf-8") as f:
            f.write("minitokenizer v1\n")
            f.write(f"{self.pattern}\n")
            f.write(f"{len(self.special_tokens)}\n")
            for special, idx in self.special_tokens.items():
                f.write(f"{special} {idx}\n")
            for idx1, idx2 in self.merges:
                f.write(f"{idx1} {idx2}\n")

        vocab_file = file_prefix + ".vocab"
        inverted_merges = {idx: pair for pair, idx in self.merges.items()}
        with open(vocab_file, "w", encoding="utf-8") as f:
            for idx, token in self.vocab.items():
                s = _render_token(token)
                if idx in inverted_merges:
                    idx0, idx1 = inverted_merges[idx]
                    s0 = _render_token(self.vocab[idx0])
                    s1 = _render_token(self.vocab[idx1])
                    f.write(f"[{s0}][{s1}] -> [{s}] {idx}\n")
                else:
                    f.write(f"[{s}] {idx}\n")

    def load(self, model_file: str) -> None:
        """Reload merges, regex pattern, and special tokens from a `.model` file."""
        if not model_file.endswith(".model"):
            raise ValueError(f"Expected a .model file, got: {model_file!r}")
        merges: dict[tuple[int, int], int] = {}
        special_tokens: dict[str, int] = {}
        idx = 256
        with open(model_file, "r", encoding="utf-8") as f:
            version = f.readline().strip()
            if version != "minitokenizer v1":
                raise ValueError(f"Unsupported or corrupted model header: {version!r}")
            pattern_line = f.readline()
            if not pattern_line:
                raise ValueError("Corrupted model file: missing pattern line")
            self.pattern = pattern_line.rstrip("\n")
            num_special_line = f.readline().strip()
            if not num_special_line:
                raise ValueError("Corrupted model file: missing special token count")
            try:
                num_special = int(num_special_line)
            except ValueError as exc:
                raise ValueError(f"Invalid special token count: {num_special_line!r}") from exc
            if num_special < 0:
                raise ValueError(f"Negative special token count: {num_special}")

            seen_special_ids: set[int] = set()
            for _ in range(num_special):
                parts = f.readline().strip().split()
                if len(parts) != 2:
                    raise ValueError(f"Malformed special token entry: {parts!r}")
                special, special_idx = parts[0], int(parts[1])
                if special in special_tokens:
                    raise ValueError(f"Duplicate special token: {special!r}")
                if special_idx in seen_special_ids or special_idx < 256:
                    raise ValueError(f"Invalid or colliding special token ID: {special_idx}")
                seen_special_ids.add(special_idx)
                special_tokens[special] = special_idx

            for line in f:
                stripped = line.strip()
                if not stripped:
                    continue
                parts = stripped.split()
                if len(parts) != 2:
                    raise ValueError(f"Malformed merge rule: {stripped!r}")
                idx1, idx2 = int(parts[0]), int(parts[1])
                if idx1 < 0 or idx2 < 0 or idx1 >= idx or idx2 >= idx:
                    raise ValueError(f"Invalid merge token IDs ({idx1}, {idx2}) at rank {idx}")
                if (idx1, idx2) in merges:
                    raise ValueError(f"Duplicate merge rule: {(idx1, idx2)}")
                if idx in seen_special_ids:
                    raise ValueError(f"Merge rank {idx} collides with special token ID")
                merges[(idx1, idx2)] = idx
                idx += 1
        self.merges = merges
        self.special_tokens = special_tokens
        self.vocab = self._build_vocab()

