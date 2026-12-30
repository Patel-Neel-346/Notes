# Reading roadmap

Go phase by phase and do the exercise before moving on. You do not need to finish every book in a phase; use the card for each to pick chapters.

## Phase 1: Deep learning and transformer foundations
**Read in this order**
1. [Deep Learning with PyTorch](Book-Catalogue/Deep%20Learning%20with%20PyTorch.md)
2. [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md)
3. [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md)
4. [Natural Language Processing with Transformers](Book-Catalogue/Natural%20Language%20Processing%20with%20Transformers.md)

- **Prerequisites:** Python, linear algebra, probability
- **Objective:** Explain and code a transformer block
- **Master:** backpropagation, attention, tokenization, embeddings
- **Exercise:** Train a character-level GPT following RAS
- **Papers:** [Attention Is All You Need](https://arxiv.org/abs/1706.03762)

## Phase 2: Modern LLM architectures and pretraining
**Read in this order**
1. [AI Engineering](Book-Catalogue/AI%20Engineering.md)
2. [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md)

- **Prerequisites:** Phase 1
- **Objective:** Know what changes between a 2018 and a current model
- **Master:** scaling laws, RoPE, GQA, MoE, data quality
- **Exercise:** Add RoPE and grouped-query attention to your GPT
- **Papers:** [Scaling Laws for Neural Language Models](https://arxiv.org/abs/2001.08361); [Training Compute-Optimal Large Language Models](https://arxiv.org/abs/2203.15556); [RoFormer: Enhanced Transformer with Rotary Position Embedding](https://arxiv.org/abs/2104.09864); [GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints](https://arxiv.org/abs/2305.13245); [Mixtral of Experts](https://arxiv.org/abs/2401.04088); [DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model](https://arxiv.org/abs/2405.04434)

## Phase 3: Fine-tuning and post-training
**Read in this order**
1. [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md)
2. [AI Engineering](Book-Catalogue/AI%20Engineering.md)
3. [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md)

- **Prerequisites:** Phases 1 and 2
- **Objective:** Pick between prompting, RAG and fine-tuning, then fine-tune
- **Master:** LoRA, QLoRA, instruction tuning, reward models, DPO
- **Exercise:** LoRA fine-tune a small open model and compare before and after
- **Papers:** [LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685); [QLoRA: Efficient Finetuning of Quantized LLMs](https://arxiv.org/abs/2305.14314); [Training language models to follow instructions with human feedback](https://arxiv.org/abs/2203.02155); [Direct Preference Optimization: Your Language Model is Secretly a Reward Model](https://arxiv.org/abs/2305.18290)

## Phase 4: Reasoning and reinforcement learning
**Read in this order**
1. [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md)

- **Prerequisites:** Phase 3, basic reinforcement learning
- **Objective:** Understand how reasoning models are trained
- **Master:** PPO, GRPO, verifiers, test-time compute
- **Exercise:** Implement a small GRPO loop with a rule-based reward on arithmetic
- **Papers:** [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347); [DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models](https://arxiv.org/abs/2402.03300); [DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning](https://arxiv.org/abs/2501.12948); [Let's Verify Step by Step](https://arxiv.org/abs/2305.20050); [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903)

## Phase 5: Inference and GPU optimization
**Read in this order**
1. [Inference Engineering](Book-Catalogue/Inference%20Engineering.md)
2. [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md)
3. [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md)

- **Prerequisites:** Phase 1, some systems knowledge
- **Objective:** Measure and improve latency and throughput
- **Master:** KV cache, batching, quantization, prefill and decode
- **Exercise:** Serve a model with vLLM and benchmark batch sizes and quantization
- **Papers:** [FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness](https://arxiv.org/abs/2205.14135); [Efficient Memory Management for Large Language Model Serving with PagedAttention](https://arxiv.org/abs/2309.06180); [Fast Inference from Transformers via Speculative Decoding](https://arxiv.org/abs/2211.17192)

## Phase 6: RAG and information retrieval
**Read in this order**
1. [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md)
2. [Information Retrieval - Implementing and Evaluating Search Engines](Book-Catalogue/Information%20Retrieval%20-%20Implementing%20and%20Evaluating%20Search%20Engines.md)
3. [Essential GraphRAG](Book-Catalogue/Essential%20GraphRAG.md)
4. [AI Engineering](Book-Catalogue/AI%20Engineering.md)

- **Prerequisites:** Phase 1
- **Objective:** Build retrieval that you can measure
- **Master:** BM25, dense retrieval, hybrid search, reranking, GraphRAG
- **Exercise:** Build RAG over your own notes and compare BM25, vector and hybrid
- **Papers:** [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401); [From Local to Global: A Graph RAG Approach to Query-Focused Summarization](https://arxiv.org/abs/2404.16130)

## Phase 7: AI agents and agentic architecture
**Read in this order**
1. [Build an AI Agent (From Scratch)](Book-Catalogue/Build%20an%20AI%20Agent%20%28From%20Scratch%29.md)
2. [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md)
3. [Building Applications with AI Agents](Book-Catalogue/Building%20Applications%20with%20AI%20Agents.md)

- **Prerequisites:** Phase 6, LLM APIs
- **Objective:** Build an agent without a framework, then with one
- **Master:** tool calling, ReAct, planning, memory, MCP, orchestration
- **Exercise:** Write a ReAct agent with two tools, then add an MCP server
- **Papers:** [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629); [Toolformer: Language Models Can Teach Themselves to Use Tools](https://arxiv.org/abs/2302.04761); [Tree of Thoughts: Deliberate Problem Solving with Large Language Models](https://arxiv.org/abs/2305.10601); [Generative Agents: Interactive Simulacra of Human Behavior](https://arxiv.org/abs/2304.03442)

## Phase 8: Evaluation, reliability and alignment
**Read in this order**
1. [The LLM Evaluation Guidebook](Book-Catalogue/The%20LLM%20Evaluation%20Guidebook.md)
2. [AI Engineering](Book-Catalogue/AI%20Engineering.md)
3. [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md)

- **Prerequisites:** Any one of phases 3, 6 or 7
- **Objective:** Design an evaluation you trust
- **Master:** benchmarks, judges, hallucination, safety
- **Exercise:** Write an evaluation set for your RAG or agent and track it
- **Papers:** [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685); [Holistic Evaluation of Language Models](https://arxiv.org/abs/2211.09110)

## Phase 9: Distributed systems and production infrastructure
**Read in this order**
1. [Distributed Machine Learning Patterns](Book-Catalogue/Distributed%20Machine%20Learning%20Patterns.md)
2. [Designing Machine Learning Systems](Book-Catalogue/Designing%20Machine%20Learning%20Systems.md)
3. [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md)

- **Prerequisites:** Linux, containers, Kubernetes basics
- **Objective:** Run training and serving reliably
- **Master:** parallelism, checkpointing, monitoring, fault tolerance
- **Exercise:** Run a two-process distributed training job and resume it from a checkpoint
- **Papers:** none listed; see Designing Data-Intensive Applications if you get it

## Optional
- [Deep Learning with Python](Book-Catalogue/Deep%20Learning%20with%20Python.md)
- [Transformers for Natural Language Processing and Computer Vision](Book-Catalogue/Transformers%20for%20Natural%20Language%20Processing%20and%20Computer%20Vision.md)
- [Understanding Deep Learning - Application in Rare Event Prediction](Book-Catalogue/Understanding%20Deep%20Learning%20-%20Application%20in%20Rare%20Event%20Prediction.md)
