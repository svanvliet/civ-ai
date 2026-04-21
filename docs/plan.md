# Implementation Plan

## Strategy

Build the system bottom-up in phases, validating each layer before adding the next. Start with the core LLM + screen capture loop, then add the UI, then the orchestration layer.

## Phases

### Phase 1: Project Scaffolding
**Objective**: Set up the Python project structure, dependencies, and basic configuration.

- Initialize Python project with `pyproject.toml` or `requirements.txt`
- Set up project structure:
  ```
  civ-ai/
  ├── src/
  │   ├── __init__.py
  │   ├── main.py              # Entry point + startup orchestrator
  │   ├── capture.py           # Screen capture module
  │   ├── llm.py               # Ollama/LLM integration
  │   ├── ui.py                # Gradio chat UI
  │   ├── window_manager.py    # Window positioning
  │   ├── config.py            # Configuration
  │   └── prompts.py           # System prompts and templates
  ├── docs/
  ├── README.md
  └── requirements.txt
  ```
- Define dependencies: `ollama`, `gradio`, `pyobjc-framework-Quartz`, `Pillow`
- Create basic config with model selection, layout ratios, Steam path

### Phase 2: Screen Capture Module
**Objective**: Reliably capture the Civ VI window as an image.

- Implement window discovery (find Civ VI by title using Quartz)
- Implement window screenshot capture via `CGWindowListCreateImage`
- Return image as PIL Image for downstream use
- Handle window-not-found gracefully
- Test with any window first, then verify with Civ VI

### Phase 3: LLM Integration
**Objective**: Send screenshots + text to a local vision model and get responses.

- Implement Ollama health check and model availability check
- Build the chat engine: system prompt + conversation history + current screenshot + user message
- Craft the Civ VI advisor system prompt (persona, knowledge, response style, question suggestions)
- Implement streaming response support
- Support model switching (primary/fallback)
- Test with a sample screenshot

### Phase 4: Gradio Chat UI
**Objective**: Build the Civ VI-themed chat interface.

- Create Gradio ChatInterface with custom CSS
- Implement Civ VI theme:
  - Dark brown background, gold accents, parchment text
  - Cinzel font via Google Fonts import
  - Panel-based layout with gold borders
  - Styled input box, send button, chat bubbles
- Wire up: user message → capture screenshot → query LLM → display response
- Show screenshot thumbnail in chat for context
- Display suggested follow-up questions

### Phase 5: Startup Orchestrator
**Objective**: Single-command launch of the full experience.

- Check/start Ollama daemon
- Verify/pull the required model
- Launch Civ VI via Steam (`open -a Steam --args -applaunch 289070 -windowed`)
- Poll for Civ VI window appearance (with timeout)
- Launch Gradio server
- Open browser to Gradio URL
- Position windows: Civ VI ~70% left, browser ~30% right
- Handle errors at each step with clear user feedback

### Phase 6: Polish & Documentation
**Objective**: Production-quality experience.

- Error handling and edge cases
- README with setup instructions, screenshots, usage guide
- Configuration documentation
- Performance tuning (image resolution, model parameters)
- Graceful shutdown (close Gradio, optionally close game)

## Dependencies Between Phases

```
Phase 1 (Scaffolding)
  ├── Phase 2 (Screen Capture) ─┐
  └── Phase 3 (LLM Integration) ┼── Phase 4 (Chat UI) ── Phase 5 (Orchestrator) ── Phase 6 (Polish)
                                 │
                                 └── (can develop in parallel)
```

Phases 2 and 3 can be developed in parallel. Phase 4 requires both. Phase 5 ties everything together. Phase 6 is final polish.

## Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| LLM runtime | Ollama | Best Mac-native experience, simple API, handles quantization |
| Primary model | Qwen2.5-VL 32B Q4 | Best vision quality that fits in RAM alongside game |
| Screen capture | Quartz/CoreGraphics | Only method for window-specific capture on macOS |
| Chat UI | Gradio | Custom CSS support, Python-native, minimal code |
| Window management | AppleScript via subprocess | Simplest cross-app window positioning on macOS |

## Next Steps

Begin with Phase 1 (scaffolding), then Phase 2 + 3 in parallel.
