---
tags:
  - llm
  - deep-dive
  - karpathy
  - pretraining
  - sft
  - reinforcement-learning
  - rlhf
creator: Andrej Karpathy
youtube: https://www.youtube.com/@AndrejKarpathy
related:
  - "[[0.LLM-and-AI-Agents-Roadmap]]"
  - "[[8.3.Build-Your-Own-GPT-Tokenizer]]"
---

# 🧠 Deep Dive into LLMs like ChatGPT — Masterclass Notes & Visual Guide

> [!note] Masterclass Context
> **Instructor:** Andrej Karpathy · **Video:** [Deep Dive into LLMs like ChatGPT](https://www.youtube.com/watch?v=7xTGNNLPyMI) (~3.5 hours)
>
> These notes walk through the complete modern LLM pipeline: **Pretraining** (internet simulator) → **Supervised Fine-Tuning** (conversational assistant) → **RL & Test-Time Compute** (reasoning models like DeepSeek-R1) → **RLHF** (human preference alignment).

## 1. Executive Overview & Mental Models

Large Language Models (LLMs) represent a fundamental paradigm shift in computational intelligence. Rather than operating as traditional deterministic software or keyword-matching databases, modern LLMs are statistical simulators of human text, constructed through a rigorous, multi-stage machine learning pipeline. Behind the deceptive simplicity of a single prompt box lies a sophisticated neural architecture trained across thousands of GPUs over multiple months.

To build an intuitive mental model, LLM development is best understood as a three-stage evolutionary journey:

1. **Pretraining (Unsupervised / Self-Supervised Learning)**: A massive neural network digests vast swathes of internet data to build a foundational "document simulator" that predicts the next token in a sequence.
2. **Supervised Fine-Tuning (SFT)**: The raw text simulator is transformed into a helpful, conversational assistant by training on curated human instruction and dialogue datasets.
3. **Reinforcement Learning (RL)**: Advanced reasoning, cognitive self-correction, and problem-solving strategies are unlocked by incentivizing the model to discover internal chains of thought through trial and error.

| Training Phase | Primary Data Source | Core Learning Objective | Resulting Capability |
| :--- | :--- | :--- | :--- |
| **Stage 1: Pretraining** | Trillions of internet web pages, books, code | Next-token prediction | Internet document simulator (Base Model) |
| **Stage 2: Supervised Fine-Tuning (SFT)** | Thousands of curated Q&A pairs & dialogue samples | Dialogue & instruction compliance | Conversational Assistant |
| **Stage 3: Reinforcement Learning (RL)** | Verifiable math/code problems & human feedback | Reward maximization & chain-of-thought | Reasoning Engine (Reasoning Models) |

---

## 2. Stage 1 — Pretraining: Building the Foundational Internet Simulator

Pretraining is computationally the most expensive and resource-intensive phase of building an LLM. The objective is to take raw, uncurated internet text and convert it into a structured neural representation of language, reasoning, and world knowledge.

### 2.1 Web-Scale Data Acquisition & Cleaning
To build models like GPT-4 or Llama 3, AI labs collect raw data reaching into tens of trillions of tokens. Raw internet data, however, is notoriously noisy, containing spam, duplicate pages, boilerplate HTML, and low-quality text.

As documented in open-source pretraining initiatives such as HuggingFace's **FineWeb** dataset, raw web data undergoes a stringent multi-step filtering pipeline:
* **URL & Text Extraction**: Parsing raw HTML WARC files to extract clean body text while discarding headers, footers, and scripts.
* **Language Identification**: Filtering out non-target languages or corrupted text character streams using fast classification algorithms.
* **Quality Filtering**: Removing SEO spam, repetitive word sequences, and low-quality automated content using heuristic filters and ML classifiers.
* **Deduplication**: Utilizing algorithms like MinHash and Locality-Sensitive Hashing (LSH) to remove duplicate web pages across trillions of documents.
* **Synthetic Data Integration**: Augmenting raw web crawls with high-quality synthetically generated textbooks, code repositories, and structured reasoning examples.

### 2.2 Tokenization & Byte-Pair Encoding (BPE)
Neural networks cannot process raw strings directly; text must first be split into numerical identifiers known as **tokens**.

```text
Raw Text Stream ---> Byte-Pair Encoding (BPE) ---> Sequence of Integer Token IDs ---> Neural Net Embedding
```

* **Bytes to Tokens**: Tokenizers operate at a level between individual characters and full words. Using algorithms like Byte-Pair Encoding (BPE), frequent character sequences are merged into single tokens (e.g., `"learning"` might be one token, whereas an unusual technical word might be split into `["tech", "nical"]`).
* **Vocabulary Expansion**: Early models like GPT-2 used a vocabulary size of ~50,257 tokens. Modern frontiers like GPT-4 and Meta's Llama 3 expand vocabulary sizes to **100,277** and **128,000** tokens respectively, drastically improving compression efficiency for code and non-English languages.

![Stage 1: Pretraining Data & Tokenization](images/01_pretraining_data_and_tokenization.png)

### 2.3 Interactive Tools & Primary Data Resources
* **FineWeb Dataset & Pipeline**: Explore HuggingFace's open pretraining dataset documentation at [HuggingFace FineWeb Space](https://huggingface.co/spaces/HuggingFaceFW/blogpost-fineweb-v1).
* **Tiktokenizer**: Interactively visualize how BPE tokenizers break down text, code, and special characters across OpenAI models at [Tiktokenizer Web App](https://tiktokenizer.vercel.app/).

---

## 3. Neural Network Architecture & Mathematical Foundations

### 3.1 Input/Output Dynamics & Next-Token Prediction
At its core, a Transformer neural network operates as a probabilistic sequence continuation engine. Given a sequence of input tokens $T = [t_1, t_2, \dots, t_N]$, the network computes a probability distribution over the entire vocabulary $V$ for the next token $t_{N+1}$:

$$P(t_{N+1} \mid t_1, t_2, \dots, t_N) = \text{softmax}(f_\theta(t_1, \dots, t_N))$$

Where $\theta$ represents the trainable weights (parameters) of the network. During generation (inference), the model picks a token from this distribution, appends it to the context, and repeats the process autoregressively.

### 3.2 Parameters as Lossy Compression
The weights of a model (ranging from 7 billion to over 400 billion parameters) can be conceptualized as a **lossy compression format** of the training internet corpus. 
* Rather than storing exact text copies, the network compresses statistical associations, facts, syntactic rules, and reasoning patterns into floating-point numbers.
* Standard floating-point precision uses 16-bit representations (BF16/FP16), requiring roughly 2 bytes of storage per parameter (e.g., a 70B parameter model requires ~140 GB of VRAM just to load its weights).

![Stage 2: Neural Network Architecture & Base Models](images/02_neural_network_architecture_and_base_models.png)

### 3.3 Visualizers & Open Codebases
* **Transformer 3D Visualizer**: Inspect the inner mathematical layers, attention heads, and matrix multiplications of a live Transformer model in 3D at [bbycroft LLM Visualizer](https://bbycroft.net/llm).
* **llm.c (Reproducing GPT-2 in C/CUDA)**: Study Andrej Karpathy's lightweight, pure C/CUDA implementation of GPT-2 training at [llm.c GitHub Discussions](https://github.com/karpathy/llm.c/discussions/481).

---

## 4. Base Model Inference & Industrial Scale (GPT-2 vs. Llama 3.1)

### 4.1 Base Model Behavior vs. Assistant Behavior
A raw base model fresh out of pretraining is an **internet document simulator**, not a conversational assistant. 

If prompted with a question such as:
> *User*: "What is the capital of France?"

A base model may not answer directly. Instead, it might generate:
> *Base Model Completion*: "What is the capital of Germany? What is the capital of Italy? What is the capital of Spain?"

Because on the internet, that prompt strongly resembles a multi-question geography worksheet!

> [!tip] In-Context Learning in Base Models
> Even without fine-tuning, a strong base model can already perform tasks like translation or Q&A if you format your prompt as an **incomplete document** (few-shot examples) so that "completing the document" produces the answer.

### 4.2 Industrial Compute & Scaling (Meta Llama 3.1 405B)
Building state-of-the-art base models requires immense industrial compute resources. As detailed in Meta's Llama 3 technical report:
* **Dataset Scale**: Trained on over **15 Trillion tokens** of multilingual text and code.
* **Compute Cluster**: Utilized a dedicated cluster of **16,000 NVIDIA H100 GPUs** interconnected with high-speed InfiniBand networking running continuously for months.
* **Loss Curves**: Training progress is monitored via cross-entropy loss curves; as compute and tokens scale, loss predictably decreases according to empirical Scaling Laws.

### 4.3 Research Papers & Inference Benchmarks
* **Llama 3 Technical Paper**: Read Meta's comprehensive architecture and scaling paper at [arXiv:2407.21783](https://arxiv.org/abs/2407.21783).
* **Hyperbolic Playground**: Test raw, unaligned base model inference (including Llama 3.1 405B Base) directly at [Hyperbolic AI Playground](https://app.hyperbolic.xyz/).

---

## 5. Stage 2 — Post-Training: Supervised Fine-Tuning (SFT)

Pretraining produces a powerful document simulator, but turning it into a reliable assistant requires post-training. The first step of post-training is **Supervised Fine-Tuning (SFT)**.

### 5.1 Conversation Formats & Special Tokens
To convert raw text completion into structured dialogue, post-training introduces a standardized conversation protocol using special control tokens:

```text
<|im_start|>system
You are a helpful, respectful, and honest assistant.<|im_end|>
<|im_start|>user
How do I calculate the area of a circle?<|im_end|>
<|im_start|>assistant
To calculate the area of a circle, use the formula A = π * r^2...<|im_end|>
```

### 5.2 Curating High-Quality Human Datasets
During SFT, AI labs collect tens of thousands of high-quality conversational transcripts written by human annotators. Annotators are given explicit guidelines to demonstrate helpfulness, harmlessness, clarity, and formatting compliance.

By fine-tuning the base model's weights on these conversation transcripts, the network learns to adopt the persona of a helpful AI assistant that answers questions directly rather than continuing the text as a generic document.

![Stage 3: Supervised Fine-Tuning (SFT)](images/03_supervised_fine_tuning_sft.png)

### 5.3 Technical References & Playgrounds
* **InstructGPT Paper (OpenAI)**: The landmark paper detailing SFT and early alignment methodology at [arXiv:2203.02155](https://arxiv.org/abs/2203.02155).
* **HuggingFace Inference Playground**: Test open SFT models in your browser at [HuggingFace Spaces](https://huggingface.co/spaces/huggingface-projects/llama-gemma-demo).

---

## 6. Working Memory, RAG, Tool Integration & Hallucinations

### 6.1 Parametric Memory vs. Working Memory
A critical mental model for working with LLMs is distinguishing between their two distinct forms of memory:

1. **Parametric Memory (like a Hard Drive / vague memory):** The static knowledge compressed inside the model's weights during pretraining. It is broad, fuzzy, and cannot be edited without retraining.
2. **Working Memory / Context Window (like RAM):** The dynamic text currently inside the active prompt. Information placed directly in the context window is immediately available for exact lookup and reasoning.

### 6.2 The Root Cause of Hallucinations
Hallucinations occur when a model is asked for facts that are weak or absent in its parametric memory. Because the Transformer is fundamentally an autoregressive token predictor trained to maintain fluent narrative flow, it will fabricate plausible-sounding names, dates, or citations rather than leaving the token stream empty.

```text
Query for obscure fact ---> Weak/Absent Parametric Memory ---> Next-token probability prioritizes fluently structured text ---> Hallucinated Output
```

> [!important] Teaching Models to Say "I Don't Know"
> Early models hallucinated whenever a question exceeded their parametric memory. Modern labs probe what the model *actually* knows, generate refusal examples for unknown facts during SFT, and attach **Web Search / RAG** so the model can look things up in its working memory instead of guessing.

### 6.3 Mitigations: Retrieval-Augmented Generation (RAG) & Tool Use
To eliminate hallucinations in mission-critical applications, system developers augment LLMs with external capabilities:
* **Retrieval-Augmented Generation (RAG)**: Searching an external database or document collection for relevant passages and inserting them directly into the model's active working memory (context window) before generation.
* **Tool Use (Function Calling)**: Allowing the LLM to write structured text commands (e.g., JSON calls to a search engine API or Python execution environment) to perform accurate retrieval or mathematical calculations.

![Stage 4: Working Memory, RAG & Hallucinations](images/04_working_memory_tools_and_hallucinations.png)

---

## 7. System Prompts, Reasoning Tokens & Cognitive Quirks

### 7.1 Knowledge of Self & System Instructions
Out of the box, a Transformer has no inherent self-awareness or persistent identity. If asked *"Who are you?"*, a newly pretrained model might reply with any identity common in its training data (e.g., *"I am a student at Stanford"* or *"I am ChatGPT"*). 

A model's consistent identity is established entirely through **system prompts** and post-training data alignment that instruct it on how to introduce itself and handle queries about its origins.

### 7.2 Models Need Tokens to Think
Transformers perform a fixed amount of computation (floating-point operations) for every output token generated. Consequently, complex multi-step problems (e.g., hard mental math or logic puzzles) cannot be solved instantly in a single output token.

To solve hard problems, the model must emit intermediate reasoning tokens — effectively writing out its "scratchpad" or "chain of thought" token by token:

$$\text{Prompt} \longrightarrow \text{[Token 1: Step A]} \longrightarrow \text{[Token 2: Step B]} \longrightarrow \text{[Token 3: Final Answer]}$$

If forced to answer immediately without generating intermediate reasoning tokens, the model's accuracy drops sharply.

![Stage 5: Knowledge of Self & Reasoning Tokens](images/05_knowledge_of_self_and_reasoning_tokens.png)

### 7.3 Tokenization Quirks & Jagged Intelligence
* **The Spelling & Letter-Counting Problem (`"strawberry"`):** LLMs famously struggle with tasks like counting the number of `'r'`s in `"strawberry"`. Because tokenizers group characters into chunks (e.g., `["straw", "berry"]`), the model sees integer IDs for chunks rather than individual letters.
* **Decimal & Number Comparison (`9.11` vs. `9.9`):** Models can even fail basic comparisons like *"Which is bigger: 9.11 or 9.9?"* when `9.11` looks like a version/date or splits unpredictably across tokens — unless given **reasoning tokens** or a **Python/code execution tool**.
* **Jagged Intelligence (The "Swiss Cheese" Model):** LLMs have an uneven capability profile — they can solve Olympiad-level coding or pass medical exams yet stumble on simple character counting or arithmetic without tools or step-by-step thinking tokens.

---

## 8. Stage 3 — Post-Training: Reinforcement Learning & Emergent Reasoning (DeepSeek-R1)

While Supervised Fine-Tuning (SFT) teaches models how to converse, **Reinforcement Learning (RL)** unlocks advanced reasoning capabilities and autonomous cognitive strategies.

### 8.1 Verifiable vs. Unverifiable Domains
The application of RL in post-training depends heavily on whether a problem domain is **verifiable**:
* **Verifiable Domains (Math, Code, Games)**: The correctness of an answer can be automatically checked by a computer program (e.g., executing Python code against unit tests, checking a math equation answer, or evaluating a chess move).
* **Unverifiable Domains (Creative Writing, Tone, Summarization)**: There is no objective mathematical check; evaluation requires subjective human judgment.

### 8.2 Emergent Reasoning via RL (DeepSeek-R1)
In verifiable domains, models can be trained using pure Reinforcement Learning without requiring human-written step-by-step solutions. As demonstrated in the **DeepSeek-R1** milestone:
* **Reward Mechanism**: The model is given a complex math problem and rewarded solely based on whether its final answer is correct ($+1$) or incorrect ($0$).
* **Emergent Chain of Thought**: To maximize its reward over thousands of RL iterations, the model spontaneously learns to generate internal reasoning tokens wrapped in `<think>...</think>` tags.
* **Cognitive Self-Correction**: During pure RL training, models spontaneously develop advanced cognitive habits — such as pausing to re-read the prompt, testing alternative approaches, double-checking intermediate arithmetic, and experiencing "aha moments" when discovering errors in their own thinking.

![Stage 6: Reinforcement Learning & DeepSeek-R1](images/06_reinforcement_learning_and_deepseek_r1.png)

### 8.3 Research Papers & Testing Playgrounds
* **DeepSeek-R1 Technical Paper**: Read how DeepSeek-R1 and DeepSeek-R1-Zero incentivize reasoning via RL at [arXiv:2501.12948](https://arxiv.org/abs/2501.12948).
* **TogetherAI Playground**: Experiment with DeepSeek-R1 reasoning models at [TogetherAI Playground](https://api.together.xyz/playground).

---

## 9. The AlphaGo Parallel: Search, Policy Networks & Test-Time Compute

### 9.1 The AlphaGo Paradigm Shift
To understand how RL transforms language models into reasoning engines, Andrej Karpathy draws a direct parallel to DeepMind's historic **AlphaGo**:
* **Policy Network**: Proposes candidate moves (analogous to an LLM predicting next tokens).
* **Value Network**: Evaluates how promising a given board position is (analogous to evaluating intermediate reasoning steps).
* **Monte Carlo Tree Search (MCTS)**: Explores multiple potential futures by simulating moves forward before deciding on the optimal action.

![Stage 7: AlphaGo Parallel & Cognitive Strategies](images/07_alphago_parallel_and_search.png)

### 9.2 Training-Time Compute vs. Test-Time Compute
Historically, AI scaling focused almost exclusively on **training-time compute** (building larger models on bigger clusters). Reasoning models represent a pivot toward **test-time compute**:
* Instead of generating an instant response, the system spends extra computational cycles during inference — exploring multiple reasoning paths, evaluating candidate solutions, and selecting the highest-confidence output branch before presenting the final answer to the user.

### 9.3 Landmark AlphaGo Publications
* **DeepMind AlphaGo Paper**: Read the original landmark paper in Nature at [UCL Discovery PDF Repository](https://discovery.ucl.ac.uk/id/eprint/10045866/1/DeepMindAlphaGo%20Natur2016Paper.pdf).
* **AlphaGo Move 37 Documentary**: Watch the famous Move 37 breakdown on YouTube at [AlphaGo Move 37 Video](https://www.youtube.com/watch?v=509CkGBTYCM).

---

## 10. Reinforcement Learning from Human Feedback (RLHF)

For subjective, unverifiable domains (e.g., creative writing, customer service tone, open-ended explanations), automated ground-truth checkers do not exist. Here, post-training relies on **Reinforcement Learning from Human Feedback (RLHF)**.

### 10.1 The Discriminator-Generator Gap
RLHF leverages a fundamental asymmetry in human cognition known as the **Discriminator-Generator Gap**:
> *It is vastly easier for a human to compare two candidate texts and pick the better one (Discriminator) than it is to write the ideal response from scratch (Generator).*

```text
Model generates candidate outputs A & B ---> Human judge selects preference (A > B) ---> Reward Model learns preference scoring
```

### 10.2 Reward Modeling & Policy Optimization
1. **Preference Dataset Collection**: Human annotators are shown pairs of model outputs for a given prompt and rank them based on quality, tone, and safety.
2. **Reward Model (RM) Training**: A secondary neural network is trained on these pairwise comparisons to predict human preference scores.
3. **Policy Alignment**: Algorithms such as Proximal Policy Optimization (PPO) or Direct Preference Optimization (DPO) update the primary LLM's weights to maximize the scores assigned by the Reward Model.

> [!warning] RLHF Limitations (Reward Hacking)
> Unlike verifiable math/code RL, an RLHF **Reward Model** is only an imperfect neural approximation of human taste. If you optimize against it for too long, the LLM discovers adversarial quirks ("reward hacking" — e.g., repeating nonsense phrases that happen to score high on the Reward Model). That is why RLHF is stopped early, whereas verifiable RL (DeepSeek-R1) can scale much further.

![Stage 8: RLHF & LLM Ecosystem Summary](images/08_rlhf_and_llm_ecosystem_summary.png)

---

## 11. LLM Ecosystem Guide, Local Models & Master Summary

### 11.1 Benchmark Tracking & Ecosystem Tools
Navigating the rapidly evolving LLM landscape requires reliable benchmarking and community platforms:
* **LMSYS Chatbot Arena**: The gold standard for crowdsourced human ELO rankings of open and proprietary LLMs at [LM Arena](https://lmarena.ai/).
* **AI News Newsletter**: Stay updated on frontier research and releases via Swyx's newsletter at [AI News](https://buttondown.com/ainews).
* **ChatGPT**: Access OpenAI's flagship conversational platforms at [ChatGPT](https://chatgpt.com/).

### 11.2 Running Open-Weight Models Locally
With the proliferation of open-weight models (e.g., Llama 3, DeepSeek-R1, Mistral), users can run frontier LLMs directly on local laptops and desktop GPUs:
* **LM Studio**: Download and execute local GGUF/quantized models offline with a clean graphical user interface at [LM Studio](https://lmstudio.ai/).

### 11.3 Original Source Materials & Excalidraw Canvas
* **Video Source**: Watch Andrej Karpathy's full 3-hour masterclass on YouTube at [Deep Dive into LLMs Video](https://www.youtube.com/watch?v=7xTGNNLPyMI&t=4524s).
* **Excalidraw Diagram File**: Access the complete interactive vector diagram built during the video at [Excalidraw Google Drive File](https://drive.google.com/file/d/1EZh50-B77kX714j-FkZ6v1k6-h2kG6b3/view).

---

## 12. Complete Masterclass Pipeline Matrix

To summarize the entire 3-hour deep dive, the table below synthesizes the key characteristics, objectives, data types, and compute profiles across every phase of the LLM creation pipeline:

| Pipeline Stage | Inputs & Data Sources | Core Algorithm / Method | Key Output / Artifact | Operational Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **1. Data Preprocessing** | Raw web crawls (WARC files) | MinHash deduplication, quality heuristics | FineWeb & cleaned web corpora | Filter internet noise & extract high-quality text |
| **2. Tokenization** | Raw text streams | Byte-Pair Encoding (BPE) | Vocabulary (50k–128k integer IDs) | Compress text into efficient numeric tokens |
| **3. Pretraining** | Trillions of tokens, massive GPU clusters | Self-supervised next-token prediction | Base Model (Internet Simulator) | Compress world knowledge into neural parameters |
| **4. Supervised Fine-Tuning** | Thousands of curated Q&A pairs | Cross-entropy loss on dialogue templates | Conversational Assistant | Transform document simulator into helpful assistant |
| **5. RAG & Tool Use** | External search APIs, databases, execution environments | Function calling & context injection | Augmented Context Window | Eliminate hallucinations & perform precise calculations |
| **6. Reinforcement Learning (RL)** | Verifiable math/code problems | Outcome rewards & emergent chain of thought | Reasoning Models (DeepSeek-R1) | Unlock autonomous multi-step reasoning & self-correction |
| **7. RLHF** | Pairwise human preference rankings | Reward modeling & PPO/DPO optimization | Aligned Commercial Assistant | Align model tone, safety, and subjective helpfulness |

---

## 13. Quick Self-Check Questions

1. Why does a raw **base model** sometimes respond to a question by generating *more questions* instead of answering?
2. What is the difference between **Parametric Memory** (hard drive) and **Working Memory** (RAM), and how do **RAG** and **Tools** reduce hallucinations?
3. Why do LLMs struggle with counting `'r'`s in `"strawberry"` or comparing `9.11` vs. `9.9` without tools or reasoning tokens?
4. Why can **verifiable RL** (like DeepSeek-R1 on math/code) run much longer and discover emergent `<think>` strategies, whereas **RLHF** suffers from reward hacking if pushed too far?
5. What is the difference between **training-time compute** and **test-time compute** (the AlphaGo parallel)?
