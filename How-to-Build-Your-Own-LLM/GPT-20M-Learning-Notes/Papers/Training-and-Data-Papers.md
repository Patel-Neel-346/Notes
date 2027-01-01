---
tags: [llm, papers]
---

# Training, Data and Generation Papers

### Decoupled Weight Decay Regularization (Loshchilov, Hutter, 2017)
[arXiv 1711.05101](https://arxiv.org/abs/1711.05101)
**AdamW**: apply weight decay separately from the gradient step. We use it.

### SGDR: Warm Restarts (Loshchilov, Hutter, 2016)
[arXiv 1608.03983](https://arxiv.org/abs/1608.03983)
The cosine learning-rate curve.

### Mixed Precision Training (Micikevicius et al., 2017)
[arXiv 1710.03740](https://arxiv.org/abs/1710.03740)
Train in 16-bit with loss scaling. We use it on GPU.

### Using the Output Embedding (Press, Wolf, 2016)
[arXiv 1608.05859](https://arxiv.org/abs/1608.05859)
Weight tying: fewer parameters, as good or better.

### On Layer Normalization in the Transformer (Xiong et al., 2020)
[arXiv 2002.04745](https://arxiv.org/abs/2002.04745)
Why pre-norm trains more steadily.

### The Curious Case of Neural Text Degeneration (Holtzman et al., 2019)
[arXiv 1904.09751](https://arxiv.org/abs/1904.09751)
Why greedy text repeats, and **top-p** sampling.

### TinyStories (Eldan, Li, 2023)
[arXiv 2305.07759](https://arxiv.org/abs/2305.07759)
Models under 10 million parameters can write fluent, consistent simple stories.
Our planned data.

### InstructGPT (Ouyang et al., 2022)
[arXiv 2203.02155](https://arxiv.org/abs/2203.02155)
Fine-tuning with human examples and feedback so models follow instructions. Our
next stage after pretraining.
