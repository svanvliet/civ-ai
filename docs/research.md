# Research

## Problem Framing

Build a local AI advisor for Civilization VI that can "see" the game screen and provide strategic guidance through a chat interface. The system must run entirely on-device (M3 Max MacBook Pro, 64GB RAM) with no cloud dependencies.

## Goals

- Provide real-time strategic advice for Civ VI gameplay
- Use a local multimodal (vision + text) LLM to interpret game state from screenshots
- Deliver a polished, immersive UX that feels native to the Civ VI aesthetic
- Automate the full startup flow (game launch, model loading, window layout)

## Non-Goals

- Automating gameplay (no mouse/keyboard control of the game)
- Multiplayer support or anti-cheat concerns
- Training or fine-tuning a model on Civ VI data (use general vision models)
- Building a Civ VI mod (ruled out — see below)

## Constraints

- **Hardware**: M3 Max, 64GB RAM. Civ VI + GPU rendering will consume ~15-25GB RAM and significant GPU. The LLM must fit in remaining headroom (~30-40GB).
- **Platform**: macOS only (Apple Silicon)
- **Privacy**: Fully local, no data leaves the machine
- **Game compatibility**: Civ VI installed via Steam on macOS

## Key Technical Findings

### 1. Civ VI Modding — Not Viable for LLM Integration

Civ VI's Lua scripting environment is **fully sandboxed**:
- ❌ No HTTP requests
- ❌ No file I/O (arbitrary)
- ❌ No external process communication
- ❌ No `os.execute`, `io.popen`, or socket access

The only way to interface with external tools would be DLL/SDK hooks outside the Lua layer, which is fragile, unsupported, and breaks with updates. **Conclusion: external companion app is the only practical approach.**

### 2. Local Multimodal LLM Options

| Model | Size (Q4) | RAM Needed | Vision Quality | Notes |
|-------|-----------|-----------|----------------|-------|
| **Qwen2.5-VL 32B** | ~20GB | ~22-24GB | Excellent | Best balance of quality and fit. Strong at reading UI text, maps, diagrams. |
| Llama 3.2 Vision 11B | ~7GB | ~9GB | Very Good | Lighter fallback. Good general vision. |
| Qwen2.5-VL 7B | ~5GB | ~7GB | Good | Ultra-light option for faster responses. |

**Recommended primary model: Qwen2.5-VL 32B (Q4 quantized)**
- Fits comfortably in ~22GB alongside Civ VI
- Excellent at reading game UI text, map layouts, and panel information
- Strong reasoning for strategic advice

**Runtime: Ollama**
- Best Mac-native experience for running local LLMs
- Simple CLI and HTTP API
- Handles model pulling, quantization, and Apple Silicon optimization
- Python client library available (`ollama` package)

### 3. Screen Capture on macOS

**Best approach: Quartz CoreGraphics APIs** (via `pyobjc`)

- Can capture a **specific window** by title (e.g., "Civilization VI") without needing full-screen capture
- `CGWindowListCreateImage` with `kCGWindowListOptionIncludingWindow` targets a single window
- Requires **Screen Recording permission** in macOS System Preferences
- Libraries: `pyobjc-framework-Quartz`, `pyobjc-framework-CoreGraphics`

`pyautogui` only supports full-screen or coordinate-based region capture — **not window-specific**.

### 4. Game Launch via Steam CLI

- Civ VI Steam AppID: **289070**
- Launch command: `open -a Steam --args -applaunch 289070 -windowed`
- Can pass resolution flags: `-w <width> -h <height>`
- Game can also be configured for windowed mode via Steam launch options

### 5. Window Management on macOS

- **AppleScript** via `osascript` / `subprocess` can resize and position windows
- **Quartz Window Services** can enumerate and position windows programmatically
- Target layout: Civ VI at ~70% screen width (left), Gradio browser at ~30% (right)

### 6. Chat UI — Gradio

- Supports custom CSS theming for full visual control
- `gr.ChatInterface` provides a ready-made chat component
- Can load Google Fonts (Cinzel) for Civ VI-style typography
- Runs as a local web server, opens in default browser
- Python-native, integrates cleanly with Ollama client

### 7. Civ VI Visual Design Language

| Element | Value |
|---------|-------|
| Primary background | Dark brown `#453c29` |
| Gold accent/borders | `#dfc373` |
| Dark gold | `#a98c36` |
| Parchment/text | `#f3ecd7` |
| Navy accent | `#0a2239` |
| Primary font | Cinzel (Google Fonts) — serif, classical |
| Style | ALL CAPS headings, wide letter-spacing, gold borders, panel-based layout |

## Alternatives Considered

| Approach | Verdict |
|----------|---------|
| Civ VI Lua mod with LLM bridge | ❌ Sandboxed, no IPC possible |
| Cloud-based LLM (GPT-4V, Claude) | ❌ Violates local-only constraint; adds latency and cost |
| Textual (terminal UI) | ✅ Viable but less polished than Gradio |
| MLX instead of Ollama | ✅ Viable but more setup work, less model ecosystem |
| pyautogui for screenshots | ❌ No window-specific capture on macOS |

## Risks

- **Model quality**: Vision models may struggle with Civ VI's dense UI. May need prompt engineering to guide the model on what to look at.
- **Response latency**: 32B model on shared GPU may take 10-30s per response. Acceptable for turn-based gameplay but may need lighter model option.
- **Screen Recording permissions**: macOS will prompt for permission; must be granted manually.
- **Game window detection**: Civ VI window title may vary; need robust matching.
- **Ollama availability**: User must have Ollama installed or we install it during setup.

## Open Questions

- Exact Civ VI window title string on macOS (need to verify at runtime)
- Whether Ollama supports streaming responses with vision models (for progressive display)
- Optimal image resolution to send to the model (full window vs. downscaled)
- Optimal RAG chunk size and top-K for retrieval quality vs. token budget
- Whether sentence-transformers embedding model needs to run on GPU or if CPU is fast enough at startup

## Knowledge Architecture Decision

### Problem
The full Civ VI knowledge base (50+ leaders, 67+ techs, 50+ civics, all wonders, units, districts, etc.) exceeds 50K tokens — too much to include in every prompt. But the model needs domain knowledge to give good advice.

### Options Considered

| Approach | Pros | Cons |
|----------|------|------|
| Everything in system prompt | Simple, no extra infra | Blows context budget, degrades quality with irrelevant info |
| Pure RAG | Context-efficient, relevant | Adds complexity, may miss important context if retrieval fails |
| **Tiered hybrid (chosen)** | Always-on fundamentals + targeted retrieval | Best balance of always-available knowledge and context efficiency |
| Fine-tuned model | Knowledge baked into weights | Requires training data, compute, and maintenance; not practical for local setup |

### Chosen: 3-Layer Tiered Prompt System

- **Layer 1** (always loaded, ~3-5K): Persona, visual interpretation guide, response format
- **Layer 2** (always loaded, ~5-10K): Game fundamentals, victory conditions, key mechanics
- **Layer 3** (RAG per query, ~5-15K): Specific knowledge retrieved based on user question

### RAG Stack
- **Vector store**: ChromaDB (local, serverless, Python-native)
- **Embedding model**: `all-MiniLM-L6-v2` via sentence-transformers (~80MB, fast on CPU)
- **Knowledge format**: Structured YAML files (human-readable, version-controlled, easy to update)
- **Indexing**: At application startup, load YAMLs → chunk by logical entry → embed → index
- **Retrieval**: Per query, embed question → retrieve top-K chunks → inject as Layer 3

## References

- Ollama: https://ollama.com
- Ollama Python client: https://github.com/ollama/ollama-python
- Qwen2.5-VL: https://github.com/QwenLM/Qwen-VL
- Gradio: https://gradio.app
- Cinzel font: https://fonts.google.com/specimen/Cinzel
- Civ VI Steam AppID: https://store.steampowered.com/app/289070
- pyobjc Quartz: https://pypi.org/project/pyobjc-framework-Quartz/
