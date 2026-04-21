# Civ AI

A local AI advisor for Civilization VI that sees your screen and provides strategic guidance through an immersive, Civ VI-themed chat interface.

## Features

- **Screen-aware**: Captures the Civ VI game window and interprets the visual game state
- **Local & private**: Runs entirely on your Mac using Ollama — no data leaves your machine
- **Knowledge-enriched**: Comprehensive RAG-powered knowledge base with 476+ chunks covering all aspects of Civilization VI gameplay
- **Immersive UI**: Civ VI-themed chat interface with gold accents, parchment text, and Cinzel font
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

# Run the advisor
python -m src.main
```

## Configuration

Edit `src/config.py` to customize:
- **Model**: Switch between Qwen2.5-VL 32B (default), Llama 3.2 Vision 11B, or Qwen2.5-VL 7B
- **Expertise level**: Beginner, Intermediate, or Advanced
- **Layout**: Game/chat window split ratio

## Documentation

- [Research](docs/research.md) — Technical findings and decisions
- [Requirements](docs/requirements.md) — Functional and non-functional requirements
- [Plan](docs/plan.md) — Implementation plan and status
