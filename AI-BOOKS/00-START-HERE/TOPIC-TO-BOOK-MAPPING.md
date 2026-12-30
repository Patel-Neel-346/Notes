# Topic to book mapping

Primary and secondary picks come from counting each term in the books' text and from their chapter titles, plus my judgement. I have not read the books, so treat the coverage column as an estimate. Chapter lists are on each book's card.

## Transformer architectures
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Multi-Head Attention | [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md) | [Transformers for Natural Language Processing and Computer Vision](Book-Catalogue/Transformers%20for%20Natural%20Language%20Processing%20and%20Computer%20Vision.md), [Natural Language Processing with Transformers](Book-Catalogue/Natural%20Language%20Processing%20with%20Transformers.md) | Good | RAS ch. on attention |
| Multi-Query Attention | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md), [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | Brief | Shazeer 2019 paper |
| Grouped-Query Attention | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Brief | GQA paper |
| Multi-Head Latent Attention | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md) | Mentions only | DeepSeek-V2 paper |
| Mixture of Experts | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md), [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | Partial | Switch and Mixtral papers |
| Rotary Positional Embeddings | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [Transformers for Natural Language Processing and Computer Vision](Book-Catalogue/Transformers%20for%20Natural%20Language%20Processing%20and%20Computer%20Vision.md), [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Partial | RoFormer paper |
| Sliding Window Attention | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Mentions only | No paper listed; check model reports |
| FlashAttention | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md), [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | Good | - |
| Normalization | [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md) | [Transformers for Natural Language Processing and Computer Vision](Book-Catalogue/Transformers%20for%20Natural%20Language%20Processing%20and%20Computer%20Vision.md), [Natural Language Processing with Transformers](Book-Catalogue/Natural%20Language%20Processing%20with%20Transformers.md) | Good | - |
| Modern transformer architectures | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | Partial | Recent model technical reports |

## Pretraining
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Scaling laws | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [Natural Language Processing with Transformers](Book-Catalogue/Natural%20Language%20Processing%20with%20Transformers.md), [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | Partial | Kaplan and Chinchilla papers |
| Dataset curation | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | Partial | AIE ch. 8 |
| Data deduplication | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | Partial | AIE ch. 8 |
| Tokenization | [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [Natural Language Processing with Transformers](Book-Catalogue/Natural%20Language%20Processing%20with%20Transformers.md), [Transformers for Natural Language Processing and Computer Vision](Book-Catalogue/Transformers%20for%20Natural%20Language%20Processing%20and%20Computer%20Vision.md) | Good | - |
| Distributed training | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Distributed Machine Learning Patterns](Book-Catalogue/Distributed%20Machine%20Learning%20Patterns.md), [Deep Learning with PyTorch](Book-Catalogue/Deep%20Learning%20with%20PyTorch.md) | Good | - |
| Data, tensor and pipeline parallelism | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Deep Learning with PyTorch](Book-Catalogue/Deep%20Learning%20with%20PyTorch.md), [Designing Machine Learning Systems](Book-Catalogue/Designing%20Machine%20Learning%20Systems.md) | Good | - |
| Training stability | [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md) | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | Thin | Model training reports |
| Checkpointing | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Natural Language Processing with Transformers](Book-Catalogue/Natural%20Language%20Processing%20with%20Transformers.md), [Deep Learning with PyTorch](Book-Catalogue/Deep%20Learning%20with%20PyTorch.md) | Good | - |

## Post-training
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Supervised fine-tuning | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md), [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | Good | - |
| RLHF | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| PPO | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | PPO paper |
| DPO | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | DPO paper |
| GRPO | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | - | Good | DeepSeekMath paper |
| Reward modeling | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| Preference optimization | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | Good | - |
| Synthetic data generation | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | Good | - |

## Reasoning models
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Chain of Thought | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | Good | - |
| Test-time compute | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Partial | DeepSeek-R1 paper |
| Process reward models | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | - | Brief | Let's Verify Step by Step |
| Outcome reward models | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | - | Brief | Let's Verify Step by Step |
| Verifiers | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md), [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | Partial | Research papers |
| Search-based reasoning | [Natural Language Processing with Transformers](Book-Catalogue/Natural%20Language%20Processing%20with%20Transformers.md) | - | Gap: books mostly cover beam search for decoding | Tree of Thoughts paper |

## Fine-tuning
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| LoRA | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md), [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | Good | - |
| QLoRA | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | QLoRA paper |
| PEFT | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md) | Good | - |
| Full fine-tuning | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | Good | - |
| Continued pretraining | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Brief | Research papers |
| Instruction tuning | [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md) | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |

## Inference
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| KV cache | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md), [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Good | - |
| Continuous batching | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md), [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Good | - |
| Speculative decoding | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | Leviathan paper |
| Quantization | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md), [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md) | Good | - |
| Prefill and decode | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md), [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Good | - |
| Memory optimization | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | Good | PagedAttention paper |
| GPU utilization | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md) | Good | - |
| Inference scheduling | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md) | Partial | vLLM documentation |

## Retrieval
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Embeddings | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [Build a Large Language Model (From Scratch)](Book-Catalogue/Build%20a%20Large%20Language%20Model%20%28From%20Scratch%29.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| Vector databases | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Partial | Vendor documentation |
| Hybrid search | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Essential GraphRAG](Book-Catalogue/Essential%20GraphRAG.md) | Good | - |
| BM25 | [Information Retrieval - Implementing and Evaluating Search Engines](Book-Catalogue/Information%20Retrieval%20-%20Implementing%20and%20Evaluating%20Search%20Engines.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | Good | - |
| Reranking | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| RAG | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md), [Essential GraphRAG](Book-Catalogue/Essential%20GraphRAG.md) | Good | - |
| GraphRAG | [Essential GraphRAG](Book-Catalogue/Essential%20GraphRAG.md) | - | Good | - |
| Query rewriting | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [Information Retrieval - Implementing and Evaluating Search Engines](Book-Catalogue/Information%20Retrieval%20-%20Implementing%20and%20Evaluating%20Search%20Engines.md), [Essential GraphRAG](Book-Catalogue/Essential%20GraphRAG.md) | Partial | - |

## Agents
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Tool calling | [Build an AI Agent (From Scratch)](Book-Catalogue/Build%20an%20AI%20Agent%20%28From%20Scratch%29.md) | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| Function calling | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [Building Applications with AI Agents](Book-Catalogue/Building%20Applications%20with%20AI%20Agents.md), [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | Partial | Provider API documentation |
| Planning | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Build an AI Agent (From Scratch)](Book-Catalogue/Build%20an%20AI%20Agent%20%28From%20Scratch%29.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| Agent memory | [Build an AI Agent (From Scratch)](Book-Catalogue/Build%20an%20AI%20Agent%20%28From%20Scratch%29.md) | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| ReAct | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md), [Build an AI Agent (From Scratch)](Book-Catalogue/Build%20an%20AI%20Agent%20%28From%20Scratch%29.md) | Good | - |
| Multi-agent systems | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Building Applications with AI Agents](Book-Catalogue/Building%20Applications%20with%20AI%20Agents.md) | Good | - |
| MCP | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Build an AI Agent (From Scratch)](Book-Catalogue/Build%20an%20AI%20Agent%20%28From%20Scratch%29.md) | Good | MCP specification |
| Agent orchestration | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Building Applications with AI Agents](Book-Catalogue/Building%20Applications%20with%20AI%20Agents.md) | Good | - |

## Evaluation
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Benchmarking | [The LLM Evaluation Guidebook](Book-Catalogue/The%20LLM%20Evaluation%20Guidebook.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| LLM-as-a-judge | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [The LLM Evaluation Guidebook](Book-Catalogue/The%20LLM%20Evaluation%20Guidebook.md), [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md) | Good | - |
| Hallucination evaluation | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [Transformers for Natural Language Processing and Computer Vision](Book-Catalogue/Transformers%20for%20Natural%20Language%20Processing%20and%20Computer%20Vision.md), [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | Partial | - |
| RAG evaluation | [Hands-On Large Language Models](Book-Catalogue/Hands-On%20Large%20Language%20Models.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md), [Essential GraphRAG](Book-Catalogue/Essential%20GraphRAG.md) | Partial | Ragas documentation |
| Agent evaluation | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [Building Applications with AI Agents](Book-Catalogue/Building%20Applications%20with%20AI%20Agents.md), [Build an AI Agent (From Scratch)](Book-Catalogue/Build%20an%20AI%20Agent%20%28From%20Scratch%29.md) | Partial | - |
| Safety evaluation | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | [The RLHF Book (Reinforcement Learning from Human Feedback)](Book-Catalogue/The%20RLHF%20Book%20%28Reinforcement%20Learning%20from%20Human%20Feedback%29.md), [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | Partial | Research papers |
| Red teaming | [AI Agents in Action](Book-Catalogue/AI%20Agents%20in%20Action.md) | [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Gap: mentions only | Research papers |

## Infrastructure
| Topic | Primary | Secondary | Coverage | Fill the gap with |
|---|---|---|---|---|
| Distributed systems | [Distributed Machine Learning Patterns](Book-Catalogue/Distributed%20Machine%20Learning%20Patterns.md) | [Deep Learning with PyTorch](Book-Catalogue/Deep%20Learning%20with%20PyTorch.md) | Gap for general theory | Designing Data-Intensive Applications is not here |
| GPU architecture | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Good | - |
| CUDA | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Good | - |
| Model serving | [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md) | [Distributed Machine Learning Patterns](Book-Catalogue/Distributed%20Machine%20Learning%20Patterns.md), [Inference Engineering](Book-Catalogue/Inference%20Engineering.md) | Good | - |
| Monitoring | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Designing Machine Learning Systems](Book-Catalogue/Designing%20Machine%20Learning%20Systems.md), [AI Engineering](Book-Catalogue/AI%20Engineering.md) | Good | - |
| Model deployment | [Designing Machine Learning Systems](Book-Catalogue/Designing%20Machine%20Learning%20Systems.md) | [Inference Engineering](Book-Catalogue/Inference%20Engineering.md), [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | Good | - |
| Scalability | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Building Applications with AI Agents](Book-Catalogue/Building%20Applications%20with%20AI%20Agents.md), [Hands-On LLM Serving and Optimization](Book-Catalogue/Hands-On%20LLM%20Serving%20and%20Optimization.md) | Good | - |
| Fault tolerance | [AI Systems Performance Engineering](Book-Catalogue/AI%20Systems%20Performance%20Engineering.md) | [Information Retrieval - Implementing and Evaluating Search Engines](Book-Catalogue/Information%20Retrieval%20-%20Implementing%20and%20Evaluating%20Search%20Engines.md), [Building Applications with AI Agents](Book-Catalogue/Building%20Applications%20with%20AI%20Agents.md) | Thin | Distributed systems texts |
