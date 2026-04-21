# Requirements

## Objective

Build a local, screen-aware AI advisor for Civilization VI that captures the game window, interprets the visual state via a multimodal LLM, and provides strategic guidance through an immersive chat interface themed to match the game's aesthetic.

## Use Cases

1. **Ask for strategic advice**: Player types "What should I build next?" → app captures the Civ VI window, sends screenshot + question to the LLM, displays strategic advice.
2. **Get contextual analysis**: Player types "What's happening on my borders?" → LLM interprets the visible map and provides situational awareness.
3. **Receive suggested questions**: The advisor proactively suggests relevant questions the player should consider asking based on what it sees.
4. **One-click startup**: Player runs a single command to launch the game, model, and chat UI — everything positions itself automatically.

## Functional Requirements

### FR-1: Startup Orchestration
- Check if Ollama is installed and running; start it if needed
- Verify the required vision model is pulled; pull it if missing
- Launch Civilization VI via Steam in windowed mode
- Wait for the Civ VI window to appear (with timeout and retry)
- Launch the Gradio chat UI server
- Open the chat UI in the default browser
- Position the game window (~70% left) and browser window (~30% right) side by side

### FR-2: Screen Capture
- Capture the Civilization VI window specifically (not full screen)
- Use macOS Quartz/CoreGraphics APIs for window-targeted capture
- Trigger capture on each user message (not continuous)
- Handle cases where the game window is not found (error message to user)

### FR-3: Chat Interface
- Gradio-based web chat UI
- Conversation history maintained across messages within a session
- Each user message triggers: screenshot capture → LLM query (with image + text + history) → response display
- Support streaming responses for progressive display (if supported by model)
- Display the captured screenshot in the chat as context (thumbnail)

### FR-4: LLM Integration
- Use Ollama as the local LLM runtime
- Primary model: Qwen2.5-VL 32B (Q4)
- Fallback models: Llama 3.2 Vision 11B, Qwen2.5-VL 7B
- System prompt with Civ VI domain knowledge and advisor persona
- Send conversation history + current screenshot + user message per request
- Model should suggest follow-up questions the player should consider

### FR-5: Civ VI-Themed UI
- Dark brown background (`#453c29`)
- Gold accents and borders (`#dfc373`, `#a98c36`)
- Parchment/ivory text (`#f3ecd7`)
- Cinzel font (Google Fonts) for headings and UI chrome
- ALL CAPS section headers with wide letter-spacing
- Panel-based layout with gold borders and subtle shadows
- Overall feel: like a Civ VI advisor panel

### FR-6: Configuration
- Configurable model selection (switch between primary and fallback models)
- Configurable screen layout ratio
- Configurable Steam game path (if non-standard install)

## Non-Functional Requirements

### NFR-1: Performance
- Screenshot capture should complete in < 1 second
- LLM response should begin streaming within 5 seconds
- Full response within 30 seconds for typical queries
- App startup (excluding game load time) should complete within 30 seconds

### NFR-2: Privacy
- All processing happens locally — no network calls except localhost
- No screenshots or conversation data leave the machine
- No telemetry or analytics

### NFR-3: Usability
- Single command to start everything (`python main.py` or similar)
- Clear error messages if dependencies are missing
- Graceful handling of game window not found / game not running

### NFR-4: Compatibility
- macOS with Apple Silicon (M1/M2/M3/M4)
- Python 3.11+
- Civilization VI (Steam edition, macOS)

## Constraints

- Must run on M3 Max with 64GB RAM alongside Civ VI
- LLM must be fully local (Ollama-based)
- No game modification or injection — purely observational
- Requires macOS Screen Recording permission

## Success Criteria

- [ ] Single command launches game + chat UI side by side
- [ ] User can type a question and receive vision-informed strategic advice
- [ ] Chat UI visually matches Civ VI aesthetic
- [ ] Works with Civ VI running in windowed mode
- [ ] Response quality is useful for intermediate players seeking strategic guidance

## Out of Scope

- Game automation (mouse/keyboard control)
- Multiplayer awareness
- Model fine-tuning or training
- Windows/Linux support
- Mobile companion app
- OCR-specific extraction (relying on model's native vision)
