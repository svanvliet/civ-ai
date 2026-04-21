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

**✅ Checkpoint 1**: `pip install -r requirements.txt` succeeds. `python -c "from src import config; print(config.DEFAULT_MODEL)"` prints the model name. Project structure exists.

---

### Phase 2: Screen Capture Module
**Objective**: Reliably capture the Civ VI window as an image.

- Implement window discovery (find Civ VI by title using Quartz)
- Implement window screenshot capture via `CGWindowListCreateImage`
- Return image as PIL Image for downstream use
- Handle window-not-found gracefully
- Test with any window first, then verify with Civ VI

**✅ Checkpoint 2**: Run a standalone test script that:
1. Lists all visible windows (verify Quartz enumeration works)
2. Captures a known window (e.g., Terminal or Finder) by title and saves it as a PNG
3. Opens the PNG and confirms it matches the window content
4. Verifies window-not-found returns a clear error, not a crash

---

### Phase 3: LLM Integration
**Objective**: Send screenshots + text to a local vision model and get responses.

- Implement Ollama health check and model availability check
- Build the chat engine: system prompt + conversation history + current screenshot + user message
- Craft the Civ VI advisor system prompt (persona, knowledge, response style, question suggestions)
- Implement streaming response support
- Support model switching (primary/fallback)
- Test with a sample screenshot

**✅ Checkpoint 3**: Run a standalone test script that:
1. Confirms Ollama is reachable (health check passes)
2. Sends a text-only query and gets a streamed response
3. Sends a screenshot (from Checkpoint 2) + "Describe what you see" and gets a vision-based response
4. Verifies conversation history works (second message references first)
5. Verifies error handling when Ollama is not running

---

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

**✅ Checkpoint 4**: Launch the Gradio app and manually verify:
1. Chat UI loads in browser with Civ VI theme (gold/brown/parchment colors, Cinzel font)
2. Sending a message triggers a screenshot capture (visible as thumbnail in chat)
3. LLM responds with vision-aware content
4. Conversation history persists across messages
5. Styled elements (input box, send button, chat bubbles) match the Civ VI aesthetic

---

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

**✅ Checkpoint 5**: Run `python src/main.py` from a cold start and verify:
1. Ollama starts (or confirms already running) — status logged
2. Model is verified/pulled — progress shown if downloading
3. Civ VI launches in windowed mode via Steam
4. App waits for game window, then positions it left (~70%)
5. Browser opens with chat UI positioned right (~30%)
6. User can immediately type a question and get a vision-informed response
7. Test error paths: run without Steam installed, run without Ollama, run with wrong model name — each produces a clear error message

---

### Phase 6: Polish & Documentation
**Objective**: Production-quality experience.

- Error handling and edge cases
- README with setup instructions, screenshots, usage guide
- Configuration documentation
- Performance tuning (image resolution, model parameters)
- Graceful shutdown (close Gradio, optionally close game)

**✅ Checkpoint 6**: End-to-end playtest:
1. Fresh clone → follow README → `python src/main.py` → game + chat launch successfully
2. Play 10+ turns of Civ VI, asking the advisor at least 5 different types of questions (strategy, diplomacy, what to build, what's on the map, suggested questions)
3. Responses are contextually relevant to the visible game state
4. No crashes or unhandled errors during the session
5. Ctrl+C or quit command shuts down cleanly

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
