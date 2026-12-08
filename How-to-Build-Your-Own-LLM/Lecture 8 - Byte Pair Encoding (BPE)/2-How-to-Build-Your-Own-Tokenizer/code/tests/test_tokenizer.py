"""Comprehensive test suite for minitokenizer (BasicTokenizer & RegexTokenizer)."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from minitokenizer import BasicTokenizer, RegexTokenizer, get_stats, merge


class TestHelpers(unittest.TestCase):
    def test_get_stats(self):
        self.assertEqual(get_stats([1, 2, 1, 2, 1, 3]), {(1, 2): 2, (2, 1): 2, (1, 3): 1})
        self.assertEqual(get_stats([]), {})
        self.assertEqual(get_stats([42]), {})

    def test_merge_non_overlapping(self):
        # Overlapping triple [1, 1, 1] -> [256, 1], not [256, 256]
        self.assertEqual(merge([1, 1, 1], (1, 1), 256), [256, 1])
        self.assertEqual(merge([1, 2, 1, 2, 1, 3], (1, 2), 256), [256, 256, 1, 3])


class TestBasicTokenizer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tok = BasicTokenizer()
        cls.sample_text = (
            "The quick brown fox jumps over the lazy dog. "
            "Tokenization converts text into token IDs! " * 8
        )
        cls.tok.train(cls.sample_text, vocab_size=280)

    def test_roundtrip_edge_cases(self):
        cases = [
            "",
            "A",
            "aaaaaa",
            "Hello, world! -- (123)?",
            "Line 1\n\tIndented   spaces",
            "café नमस्ते 안녕하세요 🙂",
            "Unseen gibberish: Akwirw ier & xyzzy!",
        ]
        for text in cases:
            with self.subTest(text=text):
                ids = self.tok.encode(text)
                self.assertEqual(self.tok.decode(ids), text)

    def test_compression_and_invariants(self):
        raw_len = len(self.sample_text.encode("utf-8"))
        enc_len = len(self.tok.encode(self.sample_text))
        self.assertLess(enc_len, raw_len)
        self.assertEqual(len(self.tok.merges), 24)

    def test_invalid_utf8_replacement(self):
        # Standalone continuation byte 0x80 (128) must not crash decode()
        self.assertEqual(self.tok.decode([128]), "\ufffd")


class TestRegexTokenizer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tok = RegexTokenizer()
        corpus = (
            "Hello, world! It's 2026 and GPT-4 tokenizes 123456 cleanly.\n"
            "    def hello():\n        return 'world'\n" * 6
        )
        cls.tok.train(corpus, vocab_size=290)
        cls.tok.register_special_tokens({"<|endoftext|>": 290, "<|fim_prefix|>": 291})

    def test_special_token_policies(self):
        text = "Hello<|endoftext|>world"
        # Default none_raise blocks unallowed special tokens
        with self.assertRaises(ValueError):
            self.tok.encode(text)

        # allowed_special="none" encodes <|endoftext|> as ordinary text tokens
        ordinary_ids = self.tok.encode(text, allowed_special="none")
        self.assertNotIn(290, ordinary_ids)
        self.assertEqual(self.tok.decode(ordinary_ids), text)

        # Explicit allow emits special ID 290
        special_ids = self.tok.encode(text, allowed_special={"<|endoftext|>"})
        self.assertIn(290, special_ids)
        self.assertEqual(self.tok.decode(special_ids), text)

    def test_save_and_load_roundtrip(self):
        text = "It's 2026! <|endoftext|>    def hello(): return 'नमस्ते 🙂'"
        expected_ids = self.tok.encode(text, allowed_special="all")

        with tempfile.TemporaryDirectory() as tmpdir:
            prefix = os.path.join(tmpdir, "custom_bpe")
            self.tok.save(prefix)
            self.assertTrue(os.path.isfile(prefix + ".model"))
            self.assertTrue(os.path.isfile(prefix + ".vocab"))

            reloaded = RegexTokenizer()
            reloaded.load(prefix + ".model")
            self.assertEqual(reloaded.encode(text, allowed_special="all"), expected_ids)
            self.assertEqual(reloaded.decode(expected_ids), text)


if __name__ == "__main__":
    unittest.main()

