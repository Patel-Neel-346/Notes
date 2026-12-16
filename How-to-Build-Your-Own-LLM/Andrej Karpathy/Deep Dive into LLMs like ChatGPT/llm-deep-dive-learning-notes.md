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

## 1. Executive Overview & Mental Models *(00:00–01:07)*

Large Language Models (LLMs) represent a fundamental paradigm shift in computational intelligence. Rather than operating as traditional deterministic software or keyword-matching databases, modern LLMs are statistical simulators of human text, constructed through a rigorous, multi-stage machine learning pipeline. Behind the deceptive simplicity of a single prompt box lies a sophisticated neural architecture trained across thousands of GPUs over multiple months.

To build an intuitive mental model, the lecture simplifies LLM development into a **three-stage teaching journey** *(real production pipelines often include multiple post-training stages, and RLHF is one preference-based option rather than a mandatory final step for every LLM)*:

1. **Pretraining (Unsupervised / Self-Supervised Learning)**: A massive neural network digests vast swathes of internet data to build a foundational "document simulator" that predicts the next token in a sequence.
2. **Supervised Fine-Tuning (SFT)**: The raw text simulator is transformed into a helpful, conversational assistant by training on curated human instruction and dialogue datasets.
3. **Reinforcement Learning (RL)**: Advanced reasoning, cognitive self-correction, and problem-solving strategies are unlocked by incentivizing the model to discover internal chains of thought through trial and error.

| Training Phase | Primary Data Source | Core Learning Objective | Resulting Capability |
| :--- | :--- | :--- | :--- |
| **Stage 1: Pretraining** | Trillions of internet web pages, books, code | Next-token prediction | Internet document simulator (Base Model) |
| **Stage 2: Supervised Fine-Tuning (SFT)** | Thousands of curated Q&A pairs & dialogue samples | Dialogue & instruction compliance | Conversational Assistant |
| **Stage 3: Reinforcement Learning (RL)** | Verifiable math/code problems & human feedback | Reward maximization & chain-of-thought | Reasoning Engine (Reasoning Models) |

---

## 2. Stage 1 — Pretraining: Building the Foundational Internet Simulator *(01:07–14:28)*

Pretraining is computationally the most expensive and resource-intensive phase of building an LLM. The objective is to take raw, uncurated internet text and convert it into a structured neural representation of language, reasoning, and world knowledge.

### 2.1 Web-Scale Data Acquisition & Cleaning
To build models like GPT-4 or Llama 3, AI labs collect raw data reaching into tens of trillions of tokens. Raw internet data, however, is notoriously noisy, containing spam, duplicate pages, boilerplate HTML, and low-quality text.

As documented in open-source pretraining initiatives such as HuggingFace's **FineWeb v1** dataset *(~2024 historical snapshot: ~**44 TB** of storage, ~**15 trillion** tokens from sources like **Common Crawl** with ~**2.7 billion** indexed web pages)*, raw web data undergoes a stringent multi-step filtering pipeline:
* **URL Filtering**: Blocking malware, spam, marketing, and adult domains before ingestion.
* **URL & Text Extraction**: Parsing raw HTML WARC files to extract clean body text while discarding headers, footers, navigation, ads, and scripts.
* **Language Identification**: Filtering out non-target languages or corrupted text character streams (e.g., FineWeb's `> 65%` English threshold — a trade-off that affects multilingual strength).
* **Quality Filtering**: Removing SEO spam, repetitive word sequences, and low-quality automated content using heuristic filters and ML classifiers.
* **Deduplication**: Utilizing algorithms like MinHash and Locality-Sensitive Hashing (LSH) to remove duplicate web pages across trillions of documents.
* **PII Removal**: Detecting and stripping Personally Identifiable Information (addresses, Social Security numbers, etc.).
* **Synthetic Data Integration**: Augmenting raw web crawls with high-quality synthetically generated textbooks, code repositories, and structured reasoning examples.

> [!note] Storage vs. Token Count
> `44 TB` measures disk storage size; `15 trillion` measures token count after tokenization. They measure different things.

### 2.2 Tokenization & Byte-Pair Encoding (BPE)
Neural networks cannot process raw strings directly; text must first be split into numerical identifiers known as **tokens**.

```text
Raw Text Stream ---> Byte-Pair Encoding (BPE) ---> Sequence of Integer Token IDs ---> Neural Net Embedding
```

* **Bits to Bytes to Tokens:** Computers store data as bits (`0`/`1`) grouped into bytes (`8` bits → `2^8 = 256` values, `0–255`). Tokenizers operate between raw bytes and full words using algorithms like Byte-Pair Encoding (BPE), merging frequent sequences into single tokens (e.g., `"learning"` = 1 token; `"technical"` → `["tech", "nical"]`).
* **Case & Space Sensitivity:** Tokenization is sensitive to capitalization and leading spaces (`"Hello world"` vs. `"hello world"` vs. `"HelloWorld"` produce different IDs). Token IDs (e.g., `[15339, 1917]`) are arbitrary identifiers, not ordered numbers.
* **Vocabulary & Tokenizer Approaches:** Byte-level BPE (`tiktoken` / GPT-2 `50,257` / `cl100k_base` `100,256` BPE + special = `100,277`) is not the only tokenization strategy — models like Llama 2 and Mistral use **SentencePiece** (BPE or **Unigram**), and Llama 3 uses a `128,000`-token vocabulary. *(Exact vocabulary sizes and algorithms vary by model.)*

![Stage 1: Pretraining Data & Tokenization](images/01_pretraining_data_and_tokenization.png)

### 2.3 Interactive Tools & Primary Data Resources
* **FineWeb Dataset & Pipeline**: Explore HuggingFace's open pretraining dataset documentation at [HuggingFace FineWeb Space](https://huggingface.co/spaces/HuggingFaceFW/blogpost-fineweb-v1).
* **Tiktokenizer**: Interactively visualize how BPE tokenizers break down text, code, and special characters across OpenAI models at [Tiktokenizer Web App](https://tiktokenizer.vercel.app/).

---

## 3. Neural Network Architecture, Training & Inference *(14:28–31:10)*

### 3.1 Input/Output Dynamics & Next-Token Prediction
At its core, a Transformer neural network operates as a probabilistic sequence continuation engine. Given a sequence of input tokens $T = [t_1, t_2, \dots, t_N]$, the network computes a probability distribution over the entire vocabulary $V$ for the next token $t_{N+1}$:

$$P(t_{N+1} \mid t_1, t_2, \dots, t_N) = \text{softmax}(f_\theta(t_1, \dots, t_N))$$

Where $\theta$ represents the trainable weights (parameters) of the network.

### 3.2 Inside the Transformer (Tensor Shapes, Attention, MLP, Logits & Softmax)
During inference, a Transformer is a **fixed mathematical function**, not a biological brain with persistent internal memory. Suppose we run a batch `B = 2`, sequence length `T = 10`, embedding width `d_model = 768`, `12` attention heads (`d_k = 64`), and vocab `V = 50,257`:

```text
Token IDs       (B, T)         = (2, 10)
   │  Embedding lookup
   ▼
Embeddings      (B, T, 768)    = (2, 10, 768)
   │  Project to Q, K, V & split into 12 heads (d_k = 64)
   ▼
Q, K, V         (B, 12, T, 64) = (2, 12, 10, 64)
   │  Causal Masked Attention: softmax(Q K^T / sqrt(64)) @ V   [scores: (2, 12, 10, 10)]
   ▼
Attn Output     (B, T, 768)    ──▶ LayerNorm + Residual
   │  MLP: Linear(768 -> 3072) -> Activation -> Linear(3072 -> 768)
   ▼
Hidden States   (B, T, 768)    ──▶ LayerNorm + Residual (repeated N layers)
   │  LM Head: Linear(768 -> 50,257)
   ▼
Logits          (B, T, 50,257) ──▶ Softmax ──▶ Next-Token Probabilities
```

- **Intermediate Activations:** The `(B, T, 768)` tensors flowing between layers are temporary working values computed on the fly for the current context window (bounded by max **Context Length**, e.g., `1,024` or `8,000` tokens).

### 3.3 Parameters as Lossy Statistical Compression (Not a Database)
The weights of a model (from 7B to 400B+ parameters) can be conceptualized as a **DJ mixing board** of adjustable knobs and a **lossy statistical compression** of the training corpus — **not** a conventional searchable database of stored facts.
* Training adjusts the weights (not the original documents).
* Weights encode learned statistical associations and syntactic/reasoning patterns in floating-point numbers (`BF16/FP16` = 2 bytes/param → a 70B model needs ~140 GB VRAM just for weights).

### 3.4 Training, Loss Calculation & Backpropagation (With Numerical Example)
Training teaches the model to assign higher probability to the **target token** (the actual next token in the training corpus):

```text
Training text -> Input token sequence -> Model predicts next-token probabilities
-> Compare with target token (Cross-Entropy Loss) -> Backpropagation (gradients) -> Optimizer step -> Repeat over batches
```

**Concrete Numerical Example:**
Suppose our tiny vocabulary is `[cat, sat, mat]`, the input is `"The cat"`, and the **target token** is `sat` (index `1`):
1. **Prediction:** After Softmax, the model outputs $P = [0.20, 0.50, 0.30]$.
2. **Cross-Entropy Loss:** $\text{Loss} = -\ln(P(\text{target})) = -\ln(0.50) \approx \mathbf{0.693}$.
3. **Backpropagation:** Using the chain rule, PyTorch computes gradients $\nabla_\theta \text{Loss} = \frac{\partial \text{Loss}}{\partial \theta}$ backward from the output logits through the MLP, Attention, and Embedding layers.
4. **Optimization Step:** An optimizer (e.g., AdamW) updates every weight: $\theta_{\text{new}} = \theta_{\text{old}} - \eta \nabla_\theta \text{Loss}$. On the next pass, $P(\text{sat})$ rises (e.g., to `0.80`), dropping the loss to $-\ln(0.80) \approx \mathbf{0.223}$.

In Karpathy's GPT-2 demonstration, each **batch** update processes `~1M` tokens in `~7 seconds`, steadily driving loss down.

### 3.5 Inference, KV Cache & Sampling (`temperature`, `top-k`, `top-p`)
Unlike training (which updates weights), **inference** keeps weights **fixed** and generates text one token at a time (ChatGPT does *not* train itself when you chat):
1. **Prefill & KV Cache:** The prompt runs through the model, caching each layer's **Key (`K`)** and **Value (`V`)** tensors (`(B, h, t, d_k)`). For token `t+1`, the model only computes `Q` for the newest token and reuses cached `K, V` instead of recomputing the entire prefix.
2. **Logits → Softmax → Sampling:**
   - **Temperature ($T$):** Divides logits before Softmax (`logits / T`). Low `T` (e.g. `0.0–0.2`) makes output deterministic/focused; high `T` (e.g. `0.8–1.0+`) flattens probabilities for more variety (`"The sky is"` → `"blue"`, `"clear"`, `"beautiful"`).
   - **Top-$k$:** Keeps only the $k$ highest-probability tokens before sampling.
   - **Top-$p$ (Nucleus Sampling):** Keeps the smallest set of top tokens whose cumulative probability reaches $p$ (e.g. `0.9`), cutting off the noisy tail.
3. **Autoregressive Loop:** Append the sampled token and repeat until a stop token or max length.

![Stage 2: Neural Network Architecture & Base Models](images/02_neural_network_architecture_and_base_models.png)

### 3.6 Visualizers & Open Codebases
* **Transformer 3D Visualizer**: Inspect the inner mathematical layers, attention heads, and matrix multiplications of a live Transformer model in 3D at [bbycroft LLM Visualizer](https://bbycroft.net/llm).
* **llm.c (Reproducing GPT-2 in C/CUDA)**: Study Andrej Karpathy's lightweight, pure C/CUDA implementation of GPT-2 training at [llm.c GitHub Discussions](https://github.com/karpathy/llm.c/discussions/481).

---

## 4. Base Model Inference & Industrial Scale (GPT-2 vs. Llama 3.1) *(31:10–59:26)*

### 4.1 Base Model Behavior vs. Assistant Behavior
A raw base model fresh out of pretraining is an **internet document simulator**, not a conversational assistant. 

If prompted with a question such as:
> *User*: "What is the capital of France?"

A base model may not answer directly. Instead, it might generate:
> *Base Model Completion*: "What is the capital of Germany? What is the capital of Italy? What is the capital of Spain?"

Because on the internet, that prompt strongly resembles a multi-question geography worksheet!

> [!tip] In-Context Learning in Base Models
> Even without fine-tuning, a strong base model can already perform tasks like translation or Q&A if you format your prompt as an **incomplete document** (few-shot examples) so that "completing the document" produces the answer.

### 4.2 Industrial Compute & Scaling (GPT-2 vs. Meta Llama 3.1 405B)
To release or run an open-weight model, you need two things: **(1) architecture code** (the forward pass) and **(2) model weights** (the learned numbers).

- **GPT-2 (2019 — Generative Pre-trained Transformer):** Chosen by Karpathy as a recognizably modern LLM training stack (`1.5–1.6B` parameters, `~100B` training tokens, `1,024` max context length — note that total training tokens processed is distinct from the model's `1,024`-token context window). Karpathy demonstrates visualizing loss updates (`~1M` tokens/update, `~7s`/update, `32,000` steps) on an **8× NVIDIA H100** Lambda node, plus running periodic inference during training to watch generated text evolve from random gibberish into coherent prose.
- **Llama 3.1 405B:** Trained on **15 Trillion tokens** across **16,000 NVIDIA H100 GPUs** connected with InfiniBand for months; cross-entropy loss drops predictably with scale (**Scaling Laws**).
- **Memorization, Regurgitation & Cutoff:** Because high-quality sources like **Wikipedia** may be sampled repeatedly, a base model can sometimes regurgitate passages almost verbatim (e.g., reproducing a Wikipedia article on **zebras** when prompted with its opening sentence) — which is memorization rather than true reasoning. Models also cannot know events after their training-data cutoff unless provided in context. Structured prompts like *"Here is my top 10 list of landmarks to see in Paris: 1."* steer base models into list completions.

### 4.3 Research Papers & Inference Benchmarks
* **Llama 3 Technical Paper**: Read Meta's comprehensive architecture and scaling paper at [arXiv:2407.21783](https://arxiv.org/abs/2407.21783).
* **Hyperbolic Playground**: Test raw, unaligned base model inference (including Llama 3.1 405B Base) directly at [Hyperbolic AI Playground](https://app.hyperbolic.xyz/).

---

## 5. Stage 2 — Post-Training: Supervised Fine-Tuning (SFT) *(59:26–1:20:30)*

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
During SFT, AI labs provide **human data labelers** with detailed written instructions on how an ideal assistant should respond (helpful, harmless, honest, clear, and formatted). Labelers write ideal Q&A and multi-turn dialogue transcripts (modern pipelines also use synthetic/LLM-assisted generation alongside human curation).

> [!note] Karpathy's Mental Model for SFT
> *"The assistant is a neural-network simulation of a human data labeler following instructions."*

By fine-tuning the base model's weights on these conversation transcripts, the network learns to adopt the persona of a helpful AI assistant rather than continuing text as a generic internet document.

![Stage 3: Supervised Fine-Tuning (SFT)](images/03_supervised_fine_tuning_sft.png)

### 5.3 Technical References & Playgrounds
* **InstructGPT Paper (OpenAI)**: The landmark paper detailing SFT and early alignment methodology at [arXiv:2203.02155](https://arxiv.org/abs/2203.02155).
* **HuggingFace Inference Playground**: Test open SFT models in your browser at [HuggingFace Spaces](https://huggingface.co/spaces/huggingface-projects/llama-gemma-demo).

---

## 6. Working Memory, RAG, Tool Integration & Hallucinations *(1:20:30–1:41:47)*

### 6.1 Parametric Memory vs. Working Memory
A critical mental model for working with LLMs is distinguishing between their two distinct forms of memory:

1. **Parametric Memory (like a Hard Drive / vague memory):** The static knowledge compressed inside the model's weights during pretraining. It is broad, fuzzy, and cannot be edited without retraining.
2. **Working Memory / Context Window (like RAM):** The dynamic text currently inside the active prompt. Information placed directly in the context window is immediately available for exact lookup and reasoning.

### 6.2 Why Hallucinations Happen
Hallucinations commonly occur when a model is asked for facts that are weak or absent in its parametric memory (though not the only cause). Because the Transformer is an autoregressive token predictor trained for fluent continuation, it can fabricate plausible-sounding names, dates, or citations instead of leaving the answer blank.

```text
Query for obscure fact ---> Weak/Absent Parametric Memory ---> Next-token probability prioritizes fluently structured text ---> Hallucinated Output
```

> [!important] Teaching Models to Say "I Don't Know"
> Early models hallucinated whenever a question exceeded their parametric memory. Modern labs probe what the model *actually* knows, generate refusal examples for unknown facts during SFT, and attach **Web Search / RAG** so the model can look things up in its working memory instead of guessing.

### 6.3 Mitigations: Search, Tools & Additional Engineering Context (RAG)
To **reduce the risk of hallucinations** (note: tools and RAG reduce risk, they do not eliminate hallucinations completely):
* **Web Search & Context Grounding (Lecture):** Supplying retrieved web pages or reference text directly in the context window gives the model exact facts to work from.
* **Tool Use / Code Execution (Lecture):** Letting the LLM invoke a Python interpreter or calculator for deterministic math and counting.
* **RAG Systems *(Additional Engineering Context)*:** Automates placing relevant company documents into working memory:
```text
User Query -> Query Embedding -> Hybrid Search (Vector + BM25, filtered by tenantId & allowedRoles in SQL)
-> Top-k Chunks (3–6) -> Context Window Construction -> Grounded LLM Answer + Citations
```

![Stage 4: Working Memory, RAG & Hallucinations](images/04_working_memory_tools_and_hallucinations.png)

---

## 7. System Prompts, Reasoning Tokens & Cognitive Quirks *(1:41:47–2:07:32)*

### 7.1 Knowledge of Self, System Instructions & Backend Security
Out of the box, a Transformer has no inherent self-awareness or persistent identity. If asked *"Who are you?"*, a newly pretrained model might reply with any identity common in its training data (e.g., *"I am a student at Stanford"* or *"I am ChatGPT"*).

System prompts and post-training establish the model's **instructed role and behavior within the current interaction** (e.g., *"You are Aries, an AI assistant for AIPOS..."*), not an actual persistent personal identity between requests.

> [!warning] System Prompts Are NOT Backend Security
> Telling an assistant *"Never reveal another business's data"* in the system prompt is **not** sufficient security. In multi-tenant backends (like Aries / AIPOS), your Node.js backend must enforce user authentication, role checks, and business/tenant scope **in code** before returning any database records.

### 7.2 Models Need Tokens to Think (and Tools to Compute)
Transformers perform a fixed amount of computation (FLOPs) for every output token generated. Consider Karpathy's example: *"Emily buys 3 apples and 2 oranges. Each orange costs \$2. Total is \$13. Cost of each apple?"*
- **Direct one-token answer:** Forces the model to jump straight to `$3` without intermediate compute.
- **Step-by-step reasoning tokens (`Chain of Thought`):** Writing `3x + 2(2) = 13 → 3x = 9 → x = 3` gives the model intermediate tokens to build on.
- **Use External Tools (Python / Code):** For exact arithmetic (`apple_price = (13 - 2*2) / 3`) or counting dots/characters (`"strawberry".count("r")`), let **Python/SQL/APIs** do the deterministic work rather than relying on next-token prediction.

| Task | Better Approach |
| :--- | :--- |
| Explain a concept / summarize supplied docs | **LLM** (with source context) |
| Exact math, character counting, dot counting | **Calculator / Python interpreter** |
| Query business records / check permissions | **SQL + Backend Authorization** |
| Live / recent information | **Web search / API / RAG** |

![Stage 5: Knowledge of Self & Reasoning Tokens](images/05_knowledge_of_self_and_reasoning_tokens.png)

### 7.3 Tokenization Quirks & Jagged Intelligence
* **The Spelling & Letter-Counting Problem (`"strawberry"`):** LLMs famously struggle with tasks like counting the number of `'r'`s in `"strawberry"`. Because tokenizers group characters into chunks (e.g., `["straw", "berry"]`), the model sees integer IDs for chunks rather than individual letters.
* **Decimal & Number Comparison (`9.11` vs. `9.9`):** Models can even fail basic comparisons like *"Which is bigger: 9.11 or 9.9?"* when `9.11` looks like a version/date or splits unpredictably across tokens — unless given **reasoning tokens** or a **Python/code execution tool**.
* **Jagged Intelligence (The "Swiss Cheese" Model):** LLMs have an uneven capability profile — they can solve Olympiad-level coding or pass medical exams yet stumble on simple character counting or arithmetic without tools or step-by-step thinking tokens.

---

## 8. Stage 3 — Post-Training: Reinforcement Learning & Emergent Reasoning (DeepSeek-R1) *(2:07:32–2:42:10)*

While Supervised Fine-Tuning (SFT) teaches models how to converse, **Reinforcement Learning (RL)** unlocks advanced reasoning capabilities and autonomous cognitive strategies.

### 8.1 Verifiable vs. Unverifiable Domains
The application of RL in post-training depends heavily on whether a problem domain is **verifiable**:
* **Verifiable Domains (Math, Code, Games)**: The correctness of an answer can be automatically checked by a computer program (e.g., executing Python code against unit tests, checking a math equation answer, or evaluating a chess move).
* **Unverifiable Domains (Creative Writing, Tone, Summarization)**: There is no objective mathematical check; evaluation requires subjective human judgment.

### 8.2 Emergent Reasoning via RL (DeepSeek-R1 & The Textbook Analogy)
Karpathy compares the full LLM training journey to how students learn from a textbook:
- **Pre-training:** Reading explanations and background knowledge.
- **Supervised Fine-Tuning (SFT):** Studying worked examples (imitating experts; SFT gives RL a strong starting format).
- **Reinforcement Learning (RL):** Solving practice problems independently (generating multiple candidate solutions A/B/C/D, rewarding the ones that pass verification, and improving through trial and error).
- **RLHF:** Receiving subjective feedback on writing quality and tone.

In verifiable domains, RL can encourage longer reasoning behavior and intermediate reasoning tokens without requiring a human to write every step-by-step solution. As demonstrated in **DeepSeek-R1**:
* **Candidate Generation & Verification:**
```text
Math / Code Problem
        │
        ▼
Model generates multiple candidate solutions (A, B, C)
        │
        ├──▶ Solution A ──▶ Verifier ──▶ Wrong
        ├──▶ Solution B ──▶ Verifier ──▶ Correct ──▶ Reward & update weights
        └──▶ Solution C ──▶ Verifier ──▶ Wrong
        │
        ▼
Repeat with new problems
```
* **Reward Mechanism:** The model is rewarded based on whether its final answer passes verification (`+1` vs. `0`).
* **Emergent Reasoning Tokens:** Over thousands of RL iterations, models can spontaneously generate extended internal reasoning (wrapped in `<think>...</think>` tags in some model formats — note that whether internal reasoning tokens are exposed or hidden is **implementation-dependent** per model/provider). *(RL encourages longer reasoning behavior; it is not guaranteed to produce reliable reasoning on every problem.)*

![Stage 6: Reinforcement Learning & DeepSeek-R1](images/06_reinforcement_learning_and_deepseek_r1.png)

### 8.3 Research Papers & Testing Playgrounds
* **DeepSeek-R1 Technical Paper**: Read how DeepSeek-R1 and DeepSeek-R1-Zero incentivize reasoning via RL at [arXiv:2501.12948](https://arxiv.org/abs/2501.12948).
* **TogetherAI Playground**: Experiment with DeepSeek-R1 reasoning models at [TogetherAI Playground](https://api.together.xyz/playground).

---

## 9. The AlphaGo Parallel: Search, Policy Networks & Test-Time Compute *(2:42:10–2:48:26)*

### 9.1 Supervised Imitation vs. Reinforcement Learning
To explain why RL goes beyond SFT, Karpathy compares AlphaGo's two training phases:
- **Supervised Learning (Imitation):** Learning by imitating expert human Go players hits a **ceiling** — the model can only be as good as the human examples it imitates.
- **Reinforcement Learning (Self-Play):** Playing games against itself and optimizing for wins allows the system to **discover strategies beyond human examples** (like Move 37).

AlphaGo pairs a **Policy Network** (proposes candidate moves), a **Value Network** (evaluates board promise), and **Monte Carlo Tree Search (MCTS)** (explores multiple futures before acting).

![Stage 7: AlphaGo Parallel & Cognitive Strategies](images/07_alphago_parallel_and_search.png)

### 9.2 Training-Time Compute vs. Test-Time Compute
Historically, AI scaling focused almost exclusively on **training-time compute** (building larger models on bigger clusters). Reasoning models represent a pivot toward **test-time compute**:
* Instead of generating an instant response, the system spends extra computational cycles during inference — exploring multiple reasoning paths, evaluating candidate solutions, and selecting the highest-confidence output branch before presenting the final answer to the user.

### 9.3 Landmark AlphaGo Publications
* **DeepMind AlphaGo Paper**: Read the original landmark paper in Nature at [UCL Discovery PDF Repository](https://discovery.ucl.ac.uk/id/eprint/10045866/1/DeepMindAlphaGo%20Natur2016Paper.pdf).
* **AlphaGo Move 37 Documentary**: Watch the famous Move 37 breakdown on YouTube at [AlphaGo Move 37 Video](https://www.youtube.com/watch?v=509CkGBTYCM).

---

## 10. Reinforcement Learning from Human Feedback (RLHF) *(2:48:26–3:07:01)*

For subjective, unverifiable domains (e.g., creative writing, customer service tone, open-ended explanations), automated ground-truth checkers do not exist. Here, post-training often uses **Reinforcement Learning from Human Feedback (RLHF)**:

| Aspect | Verifiable RL | RLHF |
| :--- | :--- | :--- |
| **Feedback** | Programmatic correctness | Human preference |
| **Examples** | Math, code, logic games | Writing quality, tone, helpfulness |
| **Evaluation** | Rules, unit tests, answer checking | Human comparisons & reward models |
| **Main Challenge** | Designing useful practice tasks | Modeling subjective human preferences |
| **Risk** | Reward exploitation | Reward hacking |

### 10.1 The Discriminator-Generator Gap
RLHF leverages a fundamental asymmetry in human cognition known as the **Discriminator-Generator Gap**:
> *It is vastly easier for a human to compare two candidate texts and pick the better one (Discriminator) than it is to write the ideal response from scratch (Generator).*

```text
Model generates candidate outputs A & B ---> Human judge selects preference (A > B) ---> Reward Model learns preference scoring
```

### 10.2 Separating RL, RLHF, Reward Models, PPO, and DPO
Do not blur these five concepts — each plays a distinct role:
1. **Verifiable RL:** Optimizes directly against a programmatic checker (math/code unit tests); no human preference model needed.
2. **RLHF:** Post-training for subjective domains using human preference comparisons. *(Note: RLHF is **not** mandatory for every assistant model — modern labs combine SFT, DPO, RLHF, and verifiable RL differently.)*
3. **Reward Model (RM):** A separate neural network trained on pairwise human rankings `(A > B)` to output a scalar preference score.
4. **PPO (Proximal Policy Optimization):** An RL algorithm that updates the LLM using scores from the separate **Reward Model** (while constraining how far the policy drifts from SFT).
5. **DPO (Direct Preference Optimization):** A simpler alternative that optimizes the LLM **directly** on preference pairs without training a separate Reward Model or running PPO.

> [!warning] Reward-Model Limitations (Reward Hacking)
> Because an RLHF Reward Model is only an imperfect neural approximation of human taste, optimizing against it too aggressively can lead to **reward hacking** (e.g., adversarial nonsense phrases or bloated answers that score high on the RM). In the lecture's discussion, this is why RLHF is typically bounded carefully rather than scaled indefinitely like verifiable math/code RL.

![Stage 8: RLHF & LLM Ecosystem Summary](images/08_rlhf_and_llm_ecosystem_summary.png)

---

## 11. LLM Ecosystem Guide, Future Capabilities & Local Models *(3:09:40–3:21:47)*

### 11.1 Keeping Track of LLM Development *(Chapter 22)*
* **LMSYS Chatbot Arena ([LM Arena](https://lmarena.ai/)):** Crowdsourced blind human preference ELO rankings across open and proprietary models.
* **Papers, Summaries & Community:** Following arXiv papers, research summaries (e.g., [AI News](https://buttondown.com/ainews)), and AI researchers on X/Twitter to track rapid releases beyond marketing hype.

### 11.2 Where to Find & Run LLMs *(Chapter 23)*
- **Hosted Proprietary Models:** Accessed via web apps/APIs (e.g., [ChatGPT](https://chatgpt.com/), Google Gemini).
- **Hosted Open-Weight Models:** Run open models without owning GPUs via providers like **Together AI** and **Hyperbolic**.
- **Running Locally ([LM Studio](https://lmstudio.ai/)):** Download and run models offline on your own hardware (avoiding sending prompts to external providers), powered by:
  - **Quantization:** Reducing weight precision (e.g., 16-bit → 4-bit) so large models fit in laptop RAM/VRAM.
  - **Distillation:** Training smaller, faster student models from larger teacher models.

### 11.3 Original Source Materials & Excalidraw Canvas
* **Video Source**: Watch Andrej Karpathy's full 3-hour masterclass on YouTube at [Deep Dive into LLMs Video](https://www.youtube.com/watch?v=7xTGNNLPyMI&t=4524s).
* **Excalidraw Diagram File**: Access the complete interactive vector diagram built during the video at [Excalidraw Google Drive File](https://drive.google.com/file/d/1EZh50-B77kX714j-FkZ6v1k6-h2kG6b3/view).

### 11.4 Future Capabilities Previewed *(Chapter 21)*
- **Native Multimodal Models:** Moving beyond text-only tokens to hear and speak (**Audio**), understand and generate (**Images** & **Video**), and connect to **Physical-world / Robotics** actions.
- **Long-Running Tasks:** Larger context windows alone aren't enough; future agents need persistent state and memory across extended horizons.

---

## 12. Complete Masterclass Pipeline Matrix, ChatGPT Flow & Backend Mapping *(3:21:47+)*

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

### 12.1 Grand Summary: What Happens When You Send a Message to ChatGPT?
```text
1. User Message -> 2. Tokenization (IDs) -> 3. Context Prep (System + History + Query)
-> 4. Transformer Inference (fixed weights) -> 5. Next-Token Probabilities -> 6. Sampling
-> 7. Repeat Autoregressively -> 8. Detokenization (IDs -> Text) -> 9. Display Response
```
- **Pretraining** gives broad knowledge; **SFT** teaches imitation of an ideal assistant; **RL** improves problem-solving through feedback.
- Every generated token requires a **finite amount of computation**, and the model is **simulating** aspects of human responses rather than thinking like a biological human brain.

### 12.2 Backend Engineering Mapping & Agent Execution Flow *(Additional Engineering Context — Aries / AIPOS)*

In production backend systems (like Aries / AIPOS), the LLM never queries the database directly. Tool calling runs through a strict, permission-checked loop:

```text
User Request -> NestJS Auth Guard (JWT -> userId, tenantId, role)
-> Send Prompt + Role-Allowed Tool Schemas to LLM
-> Model returns tool_call(name, args)
-> Backend validates Zod args + re-checks Role & injects tenantId
-> Execute Business Service / SQL -> Return compact tool_result to LLM
-> LLM narrates grounded final answer (with server-rendered tables/charts)
```
| Lecture Concept | Backend Engineering Application |
| :--- | :--- |
| **Tokenization & Context Window** | Token counting, context budgeting, conversation history trimming |
| **Inference & SFT** | OpenAI / Gemini API calls, assistant persona & formatting |
| **System Messages** | App-level instructions *(never a replacement for RBAC/tenant auth!)* |
| **Hallucinations & Working Memory** | RAG grounding, source citations, live DB context |
| **Tool Use & Jagged Intelligence** | Function calling (SQL/APIs), deterministic math/code, strict evals |

---

## 13. Quick Self-Check Questions (`10` Questions)

1. Why can't neural networks directly process ordinary human-readable text?
2. Why do we use **Byte-Pair Encoding (BPE)** instead of raw characters or whole-word dictionaries?
3. What is the purpose of **next-token prediction** during pretraining?
4. What is the difference between **weights** (parameters) and **embeddings**?
5. Why does a raw **base model** sometimes respond to a question by generating *more questions* instead of answering?
6. What is the difference between **Parametric Memory** (hard drive) and **Working Memory** (RAM), and why do LLMs **hallucinate**?
7. Why do LLMs struggle with counting `'r'`s in `"strawberry"` or comparing `9.11` vs. `9.9` without tools or reasoning tokens?
8. Why are **intermediate reasoning tokens** (`<think>...</think>`) useful, and why should Python/SQL handle exact calculations?
9. What is the difference between **SFT** (imitation) and **RL** (practice + rewards), and what is **test-time compute** (AlphaGo parallel)?
10. Why is **RLHF** harder to optimize long-term (reward hacking) than verifiable mathematical/code RL?
