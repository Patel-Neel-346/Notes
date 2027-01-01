---
tags: [llm, papers]
---

# Core Papers Behind Our Model

Read in this order.

### 1. Attention Is All You Need (Vaswani et al., 2017)
[arXiv 1706.03762](https://arxiv.org/abs/1706.03762)
The Transformer: attention replaces RNNs. Scaled dot-product and multi-head
attention, sine positions, encoder and decoder, made for translation.
**We use:** attention, heads, feed-forward, shortcuts.

### 2. Language Models are Unsupervised Multitask Learners (Radford et al., 2019)
[GPT-2 report](https://cdn.openai.com/better-language-models/language_models_are_unsupervised_multitask_learners.pdf)
A large decoder-only model trained just to predict the next token can do some
tasks without being taught them. **We use:** the design and tokenizer.

### 3. Neural Machine Translation of Rare Words with Subword Units (Sennrich et al., 2015)
[arXiv 1508.07909](https://arxiv.org/abs/1508.07909)
Brought BPE to language models. **See** [[Tokenizer-and-BPE]].

### 4. Deep Residual Learning (He et al., 2015)
[arXiv 1512.03385](https://arxiv.org/abs/1512.03385)
Shortcut connections make very deep networks trainable.

### 5. Layer Normalization (Ba et al., 2016)
[arXiv 1607.06450](https://arxiv.org/abs/1607.06450)
Normalise across each item's features, not across the batch.

### 6. Gaussian Error Linear Units (Hendrycks, Gimpel, 2016)
[arXiv 1606.08415](https://arxiv.org/abs/1606.08415)
The GELU activation.

### 7. Dropout (Srivastava et al., 2014)
[JMLR](https://jmlr.org/papers/v15/srivastava14a.html)
Randomly switching units off reduces overfitting.

See also [[Training-and-Data-Papers]].
