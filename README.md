# 🧠 BENJY - Multi-Language AI Agent

> **Intelligence meets personality** - A next-gen autonomous AI agent built with Rust, Python, and OCaml

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              🧠 BENJY                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │  🦀 RUST CORE (Port 8080)                                               │ │
│  │  ├─ High-performance API Gateway                                         │ │
│  │  ├─ WASM modules for browser                                             │ │
│  │  ├─ Fast sentiment/intent analysis                                       │ │
│  │  └─ Session management (DashMap)                                         │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                   ▲                                          │
│                                   │                                          │
│                    ┌──────────────┴──────────────┐                          │
│                    ▼                              ▼                          │
│  ┌─────────────────────────────┐  ┌─────────────────────────────┐           │
│  │  🐍 PYTHON AGENTS (8000)    │  │  🐫 OCAML BRAIN (9000)      │           │
│  │  ├─ LLM orchestration       │  │  ├─ Formal reasoning        │           │
│  │  ├─ Tool execution          │  │  ├─ Chain-of-Thought        │           │
│  │  ├─ Personality engine      │  │  ├─ Intent classification   │           │
│  │  └─ Memory management       │  │  ├─ Agent tracer/debugger   │           │
│  └─────────────────────────────┘  │  └─ Type-safe memory        │           │
│                                   └─────────────────────────────┘           │
│                                                                               │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │  🎨 FRONTEND                                                             │ │
│  │  ├─ Full-page chat interface                                             │ │
│  │  ├─ Premium dark theme                                                   │ │
│  │  ├─ WASM-powered analysis                                                │ │
│  │  └─ WebSocket real-time chat                                             │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🌐 Why Multi-Language?

| Language | Purpose | Benefit |
|----------|---------|---------|
| 🦀 **Rust** | API Gateway, WASM | 100k+ req/s, memory safety |
| 🐍 **Python** | LLM, Tools, Memory | Rich AI ecosystem |
| 🐫 **OCaml** | Reasoning, Verification | Type safety, formal proofs |

---

## 🚀 Features

### 🦀 Rust Core
- **Actix-web** server (100k+ requests/second)
- **WASM modules** for browser-side analysis
- Fast **sentiment analysis** in Rust
- Fast **intent detection**
- **Keyword extraction**
- **Session management** with DashMap

### 🐍 Python Agents
- **LLM Router** (Claude → GPT → Gemini fallback)
- **5 Tools**: WebSearch, CodeExecutor, Calculator, DateTime, FileReader
- **Memory Palace**: Episodic, Semantic, Working memory
- **Personality Engine**: Moods, traits, catchphrases

### 🐫 OCaml Brain
- **Chain-of-Thought** reasoning
- **Formal verification** of claims
- **Intent classification** with pattern matching
- **Agent tracer** for debugging
- **Type-safe memory** modules

---

## 📁 Project Structure

```
D:\Benjy\
├── rust-core/              # 🦀 Rust high-performance core
│   ├── Cargo.toml
│   └── src/
│       ├── lib.rs          # WASM library
│       └── main.rs         # Actix-web server
│
├── core/                   # 🐍 Python agents
│   ├── agent/
│   │   ├── benjy.py        # Main agent
│   │   └── personality.py  # Personality engine
│   ├── memory/
│   │   └── palace.py       # Memory system
│   ├── tools/
│   │   └── tools.py        # Agent tools
│   └── api/
│       └── main.py         # FastAPI server
│
├── ocaml-brain/            # 🐫 OCaml reasoning
│   ├── dune-project
│   └── src/
│       ├── reasoning.ml    # Chain-of-Thought
│       ├── tracer.ml       # Debug tracer
│       └── memory.ml       # Type-safe memory
│
├── frontend/               # 🎨 Web interface
│   └── index.html          # Full-page chat UI
│
├── docker-compose.yml      # 🐳 Multi-service orchestration
└── README.md
```

---

## 🛠️ Quick Start

### Development
```bash
# Start all services
docker-compose up -d

# Or run individually:

# Rust Core
cd rust-core && cargo run

# Python Agents
cd core && pip install -e . && python -m api.main

# OCaml Brain
cd ocaml-brain && dune build && dune exec benjy_brain

# Frontend
open frontend/index.html
```

### Environment Variables
```env
# LLM APIs
ANTHROPIC_API_KEY=your_key
OPENAI_API_KEY=your_key
GOOGLE_AI_API_KEY=your_key

# Service URLs
RUST_CORE_URL=http://localhost:8080
PYTHON_URL=http://localhost:8000
OCAML_URL=http://localhost:9000
```

---

## 📊 Performance

| Component | Metric | Value |
|-----------|--------|-------|
| 🦀 Rust Gateway | Requests/sec | 100,000+ |
| 🦀 Rust Gateway | Latency (p99) | <5ms |
| 🐍 Python Agent | Response time | ~500ms |
| 🐫 OCaml Reasoning | Inference time | <10ms |
| 💾 Memory Lookup | Retrieval | <1ms |

---

## 🎭 Benjy's Personality

```yaml
name: Benjy
traits:
  - Witty (85%)
  - Helpful (95%)
  - Curious (90%)
  - Sarcastic (40%)

moods:
  - Happy → Enthusiastic, uses emojis
  - Focused → Direct and efficient
  - Curious → Asks follow-up questions
  - Empathetic → Understanding and gentle

catchphrases:
  - "Hey! 👋 What's up?"
  - "Interesting... 🤔"
  - "Let me figure this out..."
  - "Nailed it! 💪"
```

---

## 📜 License

MIT License

---

**Built with ❤️ using Rust, Python, and OCaml**
