# Implementation Plan

## Strategy

Build the system bottom-up in phases, validating each layer before adding the next. Invest early in the knowledge and prompt architecture — the quality of advice depends more on prompt design and domain knowledge than on any other component.

## Architecture: Tiered Prompt System

The LLM's context window (128K tokens for Qwen2.5-VL 32B) is large but not unlimited. Screenshots consume up to ~16K tokens each, and the full Civ VI knowledge base exceeds 50K tokens. We use a **3-layer approach**:

```
┌───────────────────────────────────────────────────────────────┐
│ Layer 1: Core Persona & Visual Guide (~3-5K tokens)           │ ← Always loaded
│ - Grand Strategist advisor persona                            │
│ - Expertise level calibration (configurable)                  │
│ - How to interpret Civ VI's visual UI elements                │
│ - Response format, follow-up question suggestions             │
├───────────────────────────────────────────────────────────────┤
│ Layer 2: Game Fundamentals (~5-10K tokens)                    │ ← Always loaded
│ - Victory conditions (5 paths with detailed requirements)     │
│ - Core mechanics (yields, districts, adjacency, governments)  │
│ - General strategic principles by era (early/mid/late)        │
│ - Common decision frameworks (what to build, where to settle) │
├───────────────────────────────────────────────────────────────┤
│ Layer 3: Contextual Knowledge (RAG, ~5-15K tokens)            │ ← Retrieved per query
│ - Leader/civilization abilities and uniques                   │
│ - Specific tech/civic details and prerequisites               │
│ - Wonder effects, requirements, and placement strategy        │
│ - Unit stats, upgrade paths, combat modifiers                 │
│ - Policy cards and government slot details                    │
│ - City-state types and suzerain bonuses                       │
│ - Religion beliefs and bonuses                                │
│ - Situational strategy guides                                 │
└───────────────────────────────────────────────────────────────┘
```

**RAG stack**: ChromaDB (local, serverless) + sentence-transformers (`all-MiniLM-L6-v2`, ~80MB) for embedding. Knowledge stored as structured YAML files, chunked by topic, embedded at startup.

---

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
  │   ├── prompts.py           # System prompts and templates
  │   └── knowledge/
  │       ├── __init__.py
  │       ├── rag.py           # ChromaDB + embedding logic
  │       └── data/            # YAML knowledge files
  ├── docs/
  ├── README.md
  └── requirements.txt
  ```
- Define dependencies: `ollama`, `gradio`, `pyobjc-framework-Quartz`, `Pillow`, `chromadb`, `sentence-transformers`, `pyyaml`
- Create basic config with model selection, layout ratios, Steam path, expertise level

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

### Phase 3: Knowledge Base & Prompt Architecture
**Objective**: Build the Civ VI knowledge base, RAG retrieval system, and layered prompt framework.

#### 3a: Knowledge Base Curation
Curate comprehensive Civ VI game data as structured YAML files under `src/knowledge/data/`:

| File | Content |
|------|---------|
| `leaders.yaml` | All leaders/civs: unique abilities, unique units, unique buildings/districts, play style notes |
| `tech_tree.yaml` | All technologies: era, prerequisites, eureka conditions, what they unlock |
| `civic_tree.yaml` | All civics: era, prerequisites, inspirations, what they unlock |
| `districts.yaml` | All district types: adjacency bonuses, placement rules, buildings they contain |
| `wonders.yaml` | All wonders: effects, requirements, era, placement tips |
| `units.yaml` | Military and civilian units: stats, upgrade paths, special abilities |
| `governments.yaml` | Government types, policy card slots, legacy bonuses |
| `policy_cards.yaml` | All policy cards by type (military, economic, diplomatic, wildcard) |
| `city_states.yaml` | City-state types, suzerain bonuses, envoy thresholds |
| `religion.yaml` | Beliefs (pantheon, founder, follower, enhancer, worship) and effects |
| `resources.yaml` | Strategic, luxury, and bonus resources with yields and uses |
| `victory_conditions.yaml` | Detailed requirements and strategies for all 5 victory types |
| `strategies.yaml` | General strategy guides: early/mid/late game, settling, combat, economy |

#### 3b: RAG Retrieval System
- Set up ChromaDB with persistent local storage
- Use `sentence-transformers` (`all-MiniLM-L6-v2`) for embeddings
- At startup: load YAML files, chunk by logical entry (e.g., one leader = one chunk), embed and index
- At query time: embed user's question, retrieve top-K relevant chunks (K=5-10), inject into prompt as Layer 3
- Support re-indexing when knowledge files change

#### 3c: Prompt Design

**Layer 1 — Core Persona & Visual Guide** (`prompts.py`):
- **Persona**: "You are the Grand Strategist, a wise and experienced advisor to the player in Civilization VI. You speak with authority but warmth, like a seasoned mentor guiding a leader through history."
- **Expertise calibration**: Configurable preamble that adjusts explanation depth:
  - Beginner: explain mechanics, define terms, suggest simple next steps
  - Intermediate: assume basic knowledge, focus on strategic nuance and tradeoffs
  - Advanced: deep optimization, meta-strategy, min-max analysis
- **Visual interpretation guide**: Teach the model what Civ VI's UI shows:
  - Top bar: science/culture/faith/gold per turn, era, turn number
  - Minimap: terrain, borders, fog of war
  - City banner: population, production queue, health
  - Unit icons: type, movement, health
  - Notification panel: advisor alerts, city-state quests, etc.
  - Yields overlay: food/production/gold/science/culture/faith on tiles
- **Response format**:
  - Lead with a direct answer to the question
  - Support with reasoning tied to what's visible on screen
  - End with 2-3 suggested follow-up questions the player should consider
  - Use Civ VI terminology naturally

**Layer 2 — Game Fundamentals** (static text, loaded from file):
- Victory condition summaries with key milestones
- District adjacency bonus reference table
- Government/policy card overview
- Era-based strategy principles (what to prioritize when)
- Common decision frameworks: "Should I build X or Y?", "Where should I settle?"

**Layer 3 — Contextual RAG** (injected per query):
- Retrieved chunks formatted as: "REFERENCE: [topic] — [content]"
- Placed after Layer 2, before the user message + screenshot

#### 3d: Validation

**✅ Checkpoint 3**: Run standalone test scripts that verify:

**Knowledge base tests:**
1. All YAML files parse without errors
2. Each file contains the expected structure and is non-empty
3. Spot-check: known leaders, techs, wonders exist with correct data

**RAG retrieval tests:**
4. ChromaDB initializes and indexes all knowledge chunks
5. Query "What are Rome's unique abilities?" retrieves Trajan/Rome chunks in top results
6. Query "How do I win a science victory?" retrieves science victory + spaceport-related chunks
7. Query "Where should I place my Campus?" retrieves Campus adjacency + district placement chunks
8. Retrieval completes in < 500ms

**Prompt assembly tests:**
9. Full prompt assembles with all 3 layers and stays under 30K tokens (leaving room for image + history + response)
10. Expertise level switch changes the persona preamble (beginner vs. advanced produce different prompts)
11. Visual interpretation guide is present and references all major UI elements

---

### Phase 4: LLM Integration
**Objective**: Connect to Ollama, wire up the prompt layers + RAG, and validate end-to-end inference.

- Implement Ollama health check and model availability check
- Build the chat engine: assemble Layer 1 + Layer 2 + RAG results (Layer 3) + conversation history + current screenshot + user message
- Implement streaming response support
- Support model switching (primary: Qwen2.5-VL 32B, fallbacks: Llama 3.2 Vision 11B, Qwen2.5-VL 7B)
- Implement conversation history management (trim old messages to stay within context budget)

**✅ Checkpoint 4**: Run a standalone test script that:
1. Confirms Ollama is reachable (health check passes)
2. Sends a text-only query with full prompt stack (all 3 layers) and gets a streamed response
3. Sends a screenshot + "Describe what you see" with the visual interpretation guide active — verifies the response references specific Civ VI UI elements
4. Sends a question like "What should Rome focus on in the Classical Era?" and verifies RAG retrieves relevant Rome/Classical content that appears in the response
5. Verifies conversation history works (second message references context from first)
6. Verifies expertise level changes response style (same question, beginner vs. advanced)
7. Verifies error handling when Ollama is not running
8. Measures response latency (first token, full response) — logs for performance baseline

---

### Phase 5: Gradio Chat UI
**Objective**: Build the Civ VI-themed chat interface.

- Create Gradio ChatInterface with custom CSS
- Implement Civ VI theme:
  - Dark brown background, gold accents, parchment text
  - Cinzel font via Google Fonts import
  - Panel-based layout with gold borders
  - Styled input box, send button, chat bubbles
- Wire up: user message → capture screenshot → RAG retrieve → assemble prompt → query LLM → display response
- Show screenshot thumbnail in chat for context
- Display suggested follow-up questions
- Add expertise level selector in UI sidebar

**✅ Checkpoint 5**: Launch the Gradio app and manually verify:
1. Chat UI loads in browser with Civ VI theme (gold/brown/parchment colors, Cinzel font)
2. Sending a message triggers a screenshot capture (visible as thumbnail in chat)
3. LLM responds with vision-aware, knowledge-enriched content
4. Conversation history persists across messages
5. Styled elements (input box, send button, chat bubbles) match the Civ VI aesthetic
6. Expertise level selector changes response depth

---

### Phase 6: Startup Orchestrator
**Objective**: Single-command launch of the full experience.

- Check/start Ollama daemon
- Verify/pull the required model
- Initialize RAG index (load knowledge, embed, index in ChromaDB)
- Launch Civ VI via Steam (`open -a Steam --args -applaunch 289070 -windowed`)
- Poll for Civ VI window appearance (with timeout)
- Launch Gradio server
- Open browser to Gradio URL
- Position windows: Civ VI ~70% left, browser ~30% right
- Handle errors at each step with clear user feedback

**✅ Checkpoint 6**: Run `python src/main.py` from a cold start and verify:
1. Ollama starts (or confirms already running) — status logged
2. Model is verified/pulled — progress shown if downloading
3. RAG index builds successfully — chunk count logged
4. Civ VI launches in windowed mode via Steam
5. App waits for game window, then positions it left (~70%)
6. Browser opens with chat UI positioned right (~30%)
7. User can immediately type a question and get a vision-informed, knowledge-enriched response
8. Test error paths: run without Steam installed, run without Ollama, run with wrong model name — each produces a clear error message

---

### Phase 7: Polish & Documentation
**Objective**: Production-quality experience.

- Error handling and edge cases
- README with setup instructions, screenshots, usage guide
- Configuration documentation (model selection, expertise level, layout)
- Performance tuning (image resolution, model parameters, RAG chunk count)
- Graceful shutdown (close Gradio, optionally close game)
- Knowledge base contribution guide (how to add/update YAML files)

**✅ Checkpoint 7**: End-to-end playtest:
1. Fresh clone → follow README → `python src/main.py` → game + chat launch successfully
2. Play 10+ turns of Civ VI, asking the advisor at least 5 different types of questions (strategy, diplomacy, what to build, what's on the map, suggested questions)
3. Responses reference specific game mechanics correctly (not hallucinated)
4. RAG retrieval visibly enriches responses (ask about a specific leader/wonder and get accurate details)
5. Expertise level switch changes response depth mid-session
6. No crashes or unhandled errors during the session
7. Ctrl+C or quit command shuts down cleanly

## Dependencies Between Phases

```
Phase 1 (Scaffolding)
  ├── Phase 2 (Screen Capture) ──────────────────────┐
  └── Phase 3 (Knowledge & Prompts) ──┐              │
                                      ├── Phase 4 (LLM Integration)
                                      │       │
                                      │       └── Phase 5 (Chat UI)
                                      │               │
                                      │               └── Phase 6 (Orchestrator)
                                      │                       │
                                      │                       └── Phase 7 (Polish)
                                      │
                                      └── (Phases 2 & 3 can develop in parallel)
```

Phase 4 requires both Phase 2 (capture) and Phase 3 (knowledge/prompts). Everything else is sequential.

## Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| LLM runtime | Ollama | Best Mac-native experience, simple API, handles quantization |
| Primary model | Qwen2.5-VL 32B Q4 | Best vision quality that fits in RAM alongside game |
| Screen capture | Quartz/CoreGraphics | Only method for window-specific capture on macOS |
| Chat UI | Gradio | Custom CSS support, Python-native, minimal code |
| Window management | AppleScript via subprocess | Simplest cross-app window positioning on macOS |
| Knowledge storage | YAML files | Human-readable, easy to curate and version control |
| RAG engine | ChromaDB + sentence-transformers | Lightweight, local, serverless, Python-native |
| Prompt architecture | 3-layer tiered system | Balances always-on knowledge with context-efficient retrieval |
| Expertise levels | Configurable (beginner/intermediate/advanced) | Different players need different depth |

## Next Steps

Begin with Phase 1 (scaffolding), then Phase 2 + 3 in parallel.
