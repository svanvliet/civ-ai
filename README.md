# Civ AI — The Grand Strategist

A local AI advisor for Civilization VI that sees your screen and provides strategic guidance through an immersive, Civ VI-themed chat interface.

## Features

- **Screen-aware**: Captures the Civ VI game window and interprets the visual game state
- **Local & private**: Runs entirely on your Mac using Ollama — no data leaves your machine
- **Knowledge-enriched**: RAG-powered knowledge base with 476 chunks covering leaders, techs, civics, wonders, and more
- **Immersive UI**: Civ VI-themed chat interface — dark brown panels, gold accents, Cinzel font
- **Smart advisor**: 3-layer prompt system with configurable expertise levels (beginner → advanced)
- **One-click startup**: Single command launches the game, model, and chat UI side by side

## Requirements

- macOS with Apple Silicon (M1/M2/M3/M4)
- Python 3.11+
- [Ollama](https://ollama.com) installed
- Civilization VI (Steam edition)
- At least 32GB RAM (64GB recommended)

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Pull the vision model (7B for quick start, 32B for best quality)
ollama pull qwen2.5vl:7b
# ollama pull qwen2.5vl:32b  # Recommended if you have 64GB+ RAM

# Launch everything (game + advisor)
python -m src.main

# Or skip game launch for development/testing
python -m src.main --skip-game
```

The app will:
1. Start Ollama (if needed)
2. Verify the model
3. Build the knowledge index (476 chunks)
4. Launch Civ VI via Steam in windowed mode
5. Open the chat UI in your browser
6. Arrange windows side by side (70% game / 30% chat)

## Usage

1. Play Civ VI normally in the left window
2. Type questions in the chat on the right — each message captures a screenshot
3. The advisor sees your game state and gives contextual strategic advice
4. Adjust expertise level (Beginner/Intermediate/Advanced) in the sidebar

**Example questions:**
- "What should I build next?"
- "Where should I settle my next city?"
- "How do I win a science victory from here?"
- "What are my neighbors doing?"
- "Should I go to war with Egypt?"

## Configuration

Edit `src/config.py` to customize:
- **Model**: `qwen2.5vl:7b` (default), `qwen2.5vl:32b` (recommended), or `llama3.2-vision:11b`
- **Expertise level**: Beginner, Intermediate (default), or Advanced
- **Layout**: Game/chat window split ratio (default 70/30)
- **RAG**: Top-K retrieval count, embedding model

## Architecture

```
User Message → Screenshot Capture → RAG Retrieval → Prompt Assembly → Ollama → Streamed Response
                (Quartz API)      (ChromaDB)     (3-layer system)   (Local LLM)
```

**Prompt Layers:**
1. **Persona + Visual Guide** (~3-5K tokens) — always loaded
2. **Game Fundamentals** (~5-10K tokens) — always loaded
3. **Contextual Knowledge** (RAG, ~5-15K tokens) — retrieved per query

## Documentation

- [Research](docs/research.md) — Technical findings and decisions
- [Requirements](docs/requirements.md) — Functional and non-functional requirements
- [Plan](docs/plan.md) — Implementation plan with validation checkpoints
