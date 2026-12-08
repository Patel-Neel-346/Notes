"""Comprehensive test suite for minitokenizer (algorithm, fuzzing, reproducibility, security, tiktoken)."""

import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from minitokenizer import (
    BasicTokenizer,
    GPT2_SPLIT_PATTERN,
    GPT4_SPLIT_PATTERN,
    RegexTokenizer,
    get_stats,
    merge,
)


class TestHelpers(unittest.TestCase):
    def test_get_stats(self):
        self.assertEqual(get_stats([1, 2, 1, 2, 1, 3]), {(1, 2): 2, (2, 1): 2, (1, 3): 1})
        self.assertEqual(get_stats([]), {})
        self.assertEqual(get_stats([42]), {})

    def test_merge_overlapping_sequences(self):
        self.assertEqual(merge([1, 1, 1], (1, 1), 256), [256, 1])
        self.assertEqual(merge([1, 1, 1, 1], (1, 1), 256), [256, 256])
        self.assertEqual(merge([1, 2, 1, 2, 1, 3], (1, 2), 256), [256, 256, 1, 3])


class TestAlgorithmicInvariants(unittest.TestCase):
    def test_zero_merges_base_byte_tokenizer(self):
        tok = BasicTokenizer()
        tok.train("Hello world!", vocab_size=256)
        self.assertEqual(tok.merges, {})
        text = "Any text works with 0 merges! नमस्ते 🙂"
        ids = tok.encode(text)
        self.assertEqual(ids, list(text.encode("utf-8")))
        self.assertEqual(tok.decode(ids), text)

    def test_no_repeated_pairs_terminates_cleanly(self):
        tok = BasicTokenizer()
        # Every adjacent pair appears at most once; should still finish cleanly
        tok.train("abcdefgh", vocab_size=300)
        self.assertEqual(tok.decode(tok.encode("abcdefgh")), "abcdefgh")

    def test_merge_priority_follows_lowest_rank(self):
        # Craft merges manually: (97, 98)->256 ('ab') has LOWER rank than (98, 99)->257 ('bc')
        tok = BasicTokenizer()
        tok.merges = {(97, 98): 256, (98, 99): 257}
        tok.vocab = tok._build_vocab()
        # In "abc" ([97, 98, 99]), 'ab' (256) must merge before 'bc' (257)
        self.assertEqual(tok.encode("abc"), [256, 99])
        self.assertEqual(tok.decode([256, 99]), "abc")

    def test_training_reproducibility_and_serialization_determinism(self):
        corpus = "abracadabra alabaster banana band " * 15
        tok_a = RegexTokenizer()
        tok_b = RegexTokenizer()
        tok_a.train(corpus, vocab_size=300)
        tok_b.train(corpus, vocab_size=300)
        self.assertEqual(tok_a.merges, tok_b.merges)
        self.assertEqual(tok_a.vocab, tok_b.vocab)

        with tempfile.TemporaryDirectory() as tmpdir:
            p_a = os.path.join(tmpdir, "a")
            p_b = os.path.join(tmpdir, "b")
            tok_a.save(p_a)
            tok_b.save(p_b)
            with open(p_a + ".model", "rb") as fa, open(p_b + ".model", "rb") as fb:
                self.assertEqual(fa.read(), fb.read())

    def test_unknown_token_ids_raise_value_error(self):
        basic = BasicTokenizer()
        regex = RegexTokenizer()
        with self.assertRaises(ValueError):
            basic.decode([99999])
        with self.assertRaises(ValueError):
            regex.decode([99999])

    def test_corrupted_model_files_rejected(self):
        tok = RegexTokenizer()
        bad_payloads = [
            "wrong_header v99\n\n0\n",
            "minitokenizer v1\n",  # truncated
            "minitokenizer v1\n\\s+\nnot_an_int\n",
            "minitokenizer v1\n\\s+\n-1\n",
            "minitokenizer v1\n\\s+\n0\n97 98 99\n",  # 3 columns
            "minitokenizer v1\n\\s+\n0\n97 999\n",  # out-of-range ID
            "minitokenizer v1\n\\s+\n0\n97 98\n97 98\n",  # duplicate merge
            "minitokenizer v1\n\\s+\n1\n<|endoftext|> 256\n97 98\n",  # ID collision with merge rank
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            for i, payload in enumerate(bad_payloads):
                path = os.path.join(tmpdir, f"bad_{i}.model")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(payload)
                with self.subTest(case=i):
                    with self.assertRaises(ValueError):
                        tok.load(path)
            with self.assertRaises(ValueError):
                tok.load(os.path.join(tmpdir, "bad_ext.txt"))

    def test_empty_merge_list_save_and_load(self):
        tok = RegexTokenizer()
        tok.train("abc", vocab_size=256)
        with tempfile.TemporaryDirectory() as tmpdir:
            prefix = os.path.join(tmpdir, "empty_merges")
            tok.save(prefix)
            reloaded = RegexTokenizer()
            reloaded.load(prefix + ".model")
            self.assertEqual(reloaded.merges, {})
            self.assertEqual(reloaded.encode("abc 🙂"), tok.encode("abc 🙂"))

    def test_tie_breaking_determinism(self):
        # Every pair in "aabb" has count 1; repeated runs must break ties identically
        t1, t2 = BasicTokenizer(), BasicTokenizer()
        t1.train("aabb", vocab_size=258)
        t2.train("aabb", vocab_size=258)
        self.assertEqual(t1.merges, t2.merges)
        self.assertEqual(t1.encode("aabb"), t2.encode("aabb"))

    def test_special_token_collisions_and_prefix_matching(self):
        tok = RegexTokenizer()
        tok.train("hello world " * 5, vocab_size=260)
        with self.assertRaises(ValueError):
            tok.register_special_tokens({"<|a|>": 260, "<|b|>": 260})  # duplicate ID
        with self.assertRaises(ValueError):
            tok.register_special_tokens({"<|a|>": 100})  # collides with byte vocab
        with self.assertRaises(ValueError):
            tok.register_special_tokens({"": 260})  # empty string

        # Overlapping prefixes: <|endoftext|> must win over <|end|>
        tok.register_special_tokens({"<|end|>": 260, "<|endoftext|>": 261})
        ids = tok.encode("hi<|endoftext|>bye", allowed_special="all")
        self.assertIn(261, ids)
        self.assertNotIn(260, ids)
        self.assertEqual(tok.decode(ids), "hi<|endoftext|>bye")

    def test_long_input_roundtrip(self):
        tok = RegexTokenizer()
        base = "Long corpus stress test with numbers 123456 and emoji 🚀.\n"
        tok.train(base * 20, vocab_size=300)
        long_text = base * 1000  # >55,000 chars
        ids = tok.encode(long_text)
        self.assertEqual(tok.decode(ids), long_text)


class TestPropertyBasedFuzzing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.basic = BasicTokenizer()
        cls.regex = RegexTokenizer()
        corpus = (
            "Hello world! It's 2026: cafés, नमस्ते, 안녕하세요, 🚀🔥🙂.\n"
            "    def fn(x): return {'a': [1, 2, 3]} -- test!\n" * 10
        )
        cls.basic.train(corpus, vocab_size=300)
        cls.regex.train(corpus, vocab_size=300)

    def test_300_random_multilingual_strings_roundtrip(self):
        rng = random.Random(42)
        alphabets = (
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            " \t\n.,;:!?\"'()[]{}--_/\\@#$"
            "éèêàçüöß"
            "नमस्तेकखग"
            "안녕하세요가나다"
            "مرحبا"
            "こんにちは"
            "🙂🚀🔥🧩✨"
        )
        for _ in range(300):
            length = rng.randint(0, 120)
            s = "".join(rng.choice(alphabets) for _ in range(length))
            with self.subTest(length=length):
                self.assertEqual(self.basic.decode(self.basic.encode(s)), s)
                self.assertEqual(self.regex.decode(self.regex.encode(s)), s)


class TestRegexSpecialAndReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tok = RegexTokenizer()
        cls.tok.train("Hello world! It's 2026. " * 10, vocab_size=280)
        cls.tok.register_special_tokens({"<|endoftext|>": 280, "<|fim_prefix|>": 281})

    def test_special_token_policies(self):
        text = "Hello<|endoftext|>world"
        with self.assertRaises(ValueError):
            self.tok.encode(text)

        ordinary_ids = self.tok.encode(text, allowed_special="none")
        self.assertNotIn(280, ordinary_ids)
        self.assertEqual(self.tok.decode(ordinary_ids), text)

        special_ids = self.tok.encode(text, allowed_special={"<|endoftext|>"})
        self.assertIn(280, special_ids)
        self.assertEqual(self.tok.decode(special_ids), text)

    def test_tiktoken_regex_pattern_exact_match(self):
        try:
            import tiktoken
            gpt2_ref = tiktoken.get_encoding("gpt2")
            cl100k_ref = tiktoken.get_encoding("cl100k_base")
        except Exception as exc:
            self.skipTest(f"tiktoken encodings unavailable offline: {exc}")

        self.assertEqual(GPT2_SPLIT_PATTERN, gpt2_ref._pat_str)
        self.assertEqual(GPT4_SPLIT_PATTERN, cl100k_ref._pat_str)


if __name__ == "__main__":
    unittest.main()
