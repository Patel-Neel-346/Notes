---
tags: [llm, gpt-20m, tokenization, bpe]
---

# Tokenizer and BPE

A model only understands numbers. The **tokenizer** turns text into numbers
(**encode**) and numbers back into text (**decode**).

```text
"The cat sat on the mat."
 "The"  " cat"  " sat"  " on"  " the"  " mat"  "."
   464   3797    3332    319    262    2603    13
```

- **Token**: one piece of text (a word, part of a word, or a symbol)
- **Token ID**: its number
- **Vocabulary**: the list of all tokens. GPT-2 has **50,257**

## Why not whole words or single letters?

| Split by | Problem |
| --- | --- |
| Words | Huge list, and new words are unknown |
| Letters | Very long sequences |
| **Pieces (BPE)** | Common words stay whole, rare words are split |

## BPE (Byte Pair Encoding)

**Idea:** start with small pieces, then keep joining the pair that appears most.

Training text: `low low lower lowest`

```text
start    l o w | l o w | l o w e r | l o w e s t
merge 1  "l"+"o"  -> lo w | lo w | lo w e r | lo w e s t
merge 2  "lo"+"w" -> low  | low  | low e r  | low e s t
```

Now `low` is one token. Each merge adds one new token to the vocabulary.

- **Byte**: GPT-2 starts from the 256 possible bytes, not letters. So **any**
  text can be encoded, and there are no unknown words.
- 256 bytes + 50,000 merges + 1 special token = **50,257**

## Real GPT-2 examples

| Text | Pieces |
| --- | --- |
| `cat` | `cat` (9246) |
| ` cat` | ` cat` (3797) |
| `Cat` | `Cat` (21979) |
| `tokenization` | `token` `ization` |
| `ChatGPT` | `Chat` `G` `PT` |
| `12345` | `123` `45` |
| `🚀` | 3 tokens, each holding some of its bytes |

Notice: **spaces and capital letters change the token.**

## Special token

`<|endoftext|>` (ID **50256**) means "this document ends here", so the model
does not mix two stories together.

## In our code

Repo: [Patel-Neel-346/GPT](https://github.com/Patel-Neel-346/GPT), branch `feat/final-model`

- [`src/gpt20m/tokenizer/gpt2_tokenizer.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/src/gpt20m/tokenizer/gpt2_tokenizer.py): `GPT2Tokenizer`
- [`tests/unit/test_tokenizer.py`](https://github.com/Patel-Neel-346/GPT/blob/feat/final-model/GPT-20M/tests/unit/test_tokenizer.py): its tests
