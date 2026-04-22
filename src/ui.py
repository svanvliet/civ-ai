"""Gradio chat UI with Civilization VI theme."""

import base64
import io
import logging
from pathlib import Path
from typing import Generator

import gradio as gr
from PIL import Image

from src.capture import capture_window, WindowNotFoundError
from src.config import Config, DEFAULT_CONFIG, ExpertiseLevel
from src.knowledge.rag import CivKnowledgeRAG
from src.llm import ChatEngine

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Civ VI Theme CSS
# ---------------------------------------------------------------------------

CIV6_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700&family=EB+Garamond:ital,wght@0,400;0,600;1,400&display=swap');

:root {
    --civ6-gold: #dfc373;
    --civ6-dark-gold: #a98c36;
    --civ6-parchment: #e8dcc8;
    --civ6-brown: #3a3225;
    --civ6-dark-brown: #1e1a14;
    --civ6-panel: #2e2820;
    --civ6-navy: #0f2d4a;
    --civ6-text: #e8dcc8;
    --civ6-text-muted: #9e927e;
}

/* ---- Override Gradio's CSS variables to match our theme ---- */
body, .gradio-container, .dark {
    --background-fill-primary: #1e1a14 !important;
    --background-fill-secondary: #2e2820 !important;
    --background-fill-tertiary: #3a3225 !important;
    --color-accent-soft: #0f2d4a !important;
    --color-accent: #a98c36 !important;
    --border-color-primary: transparent !important;
    --border-color-accent: transparent !important;
    --color-text-body: #e8dcc8 !important;
    --color-text-label: #dfc373 !important;
    --color-text-subdued: #9e927e !important;
    --body-background-fill: #1e1a14 !important;
    --block-background-fill: #2e2820 !important;
    --panel-background-fill: #2e2820 !important;
    --input-background-fill: #3a3225 !important;
    --button-secondary-background-fill: #3a3225 !important;
    --button-secondary-text-color: #dfc373 !important;
    --button-secondary-border-color: #a98c36 !important;
    --neutral-50: #2e2820 !important;
    --neutral-100: #3a3225 !important;
    --neutral-200: #4a4235 !important;
    --neutral-800: #e8dcc8 !important;
    --neutral-900: #f3ecd7 !important;
    --spacing-xxl: 8px !important;
}

/* ---- Global ---- */
body, .gradio-container {
    background: var(--civ6-dark-brown) !important;
    color: var(--civ6-text) !important;
}

.gradio-container {
    max-width: 100% !important;
    height: 100vh !important;
    font-family: 'EB Garamond', 'Georgia', serif !important;
    font-size: 16px !important;
}

/* ---- Header ---- */
.app-title {
    text-align: center;
    color: var(--civ6-gold);
    font-family: 'Cinzel', serif;
    font-weight: 700;
    font-size: 1.4em;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    padding: 10px 0 6px 0;
    border-bottom: 2px solid var(--civ6-dark-gold);
    text-shadow: 1px 1px 3px rgba(0,0,0,0.5);
    margin: 0 20px 4px 20px;
}

.subtitle {
    text-align: center;
    color: var(--civ6-text-muted);
    font-family: 'EB Garamond', serif;
    font-style: italic;
    font-size: 0.95em;
    margin-bottom: 8px;
}

/* ---- Chatbot container ---- */
.chatbot, .chatbot > div, .chatbot .wrapper {
    background: var(--civ6-brown) !important;
    border: 1px solid var(--civ6-dark-gold) !important;
    border-radius: 8px !important;
}

/* ---- Kill white backgrounds on Gradio internals ---- */
.bubble-wrap, .message-wrap, .panel-wrap {
    background: transparent !important;
    padding-top: 4px !important;
}

.panel {
    background: transparent !important;
}

.panel.bot-row {
    background: var(--civ6-panel) !important;
}

.panel.user-row {
    background: var(--civ6-navy) !important;
}

/* Message bubbles */
.bubble {
    background: transparent !important;
    border: none !important;
}

.message-bubble-border {
    border: none !important;
    border-color: transparent !important;
    background: transparent !important;
    padding: 0 !important;
    margin: 0 !important;
}

/* Reduce padding inside messages */
.message-content {
    padding: 4px 8px !important;
}

.message-row {
    padding: 2px 0 !important;
}

.message-row:first-child {
    padding-top: 4px !important;
}

/* Bot messages */
.bot, .bot-row {
    background: var(--civ6-panel) !important;
    color: var(--civ6-text) !important;
    border-radius: 8px !important;
}

.bot p, .bot li, .bot span, .bot div, .bot td, .bot th {
    color: var(--civ6-text) !important;
    font-family: 'EB Garamond', 'Georgia', serif !important;
    font-size: 1.05em !important;
    line-height: 1.6 !important;
    text-transform: none !important;
}

/* User messages */
.user, .user-row {
    background: var(--civ6-navy) !important;
    color: var(--civ6-parchment) !important;
    border-radius: 8px !important;
}

.user p, .user li, .user span, .user div {
    color: var(--civ6-parchment) !important;
    font-family: 'EB Garamond', 'Georgia', serif !important;
    text-transform: none !important;
}

/* Gold accents for bold/headings in messages */
.chatbot strong, .chatbot b {
    color: var(--civ6-gold) !important;
}

.chatbot h1, .chatbot h2, .chatbot h3, .chatbot h4 {
    color: var(--civ6-gold) !important;
    font-family: 'Cinzel', serif !important;
    text-transform: none !important;
}

.chatbot ol, .chatbot ul {
    margin-left: 1.2em;
}

.chatbot a {
    color: var(--civ6-gold) !important;
}

/* ---- Message action buttons (share, copy, delete) ---- */
.message-buttons, .message-buttons button, .icon-button-wrapper {
    background: transparent !important;
    color: var(--civ6-text-muted) !important;
    border: none !important;
}

/* ---- Input textbox ---- */
textarea, input[type="text"] {
    background: var(--civ6-brown) !important;
    color: var(--civ6-parchment) !important;
    border: 2px solid var(--civ6-dark-gold) !important;
    border-radius: 6px !important;
    font-family: 'EB Garamond', 'Georgia', serif !important;
    font-size: 1.05em !important;
    text-transform: none !important;
}

textarea:focus, input[type="text"]:focus {
    border-color: var(--civ6-gold) !important;
    box-shadow: 0 0 8px rgba(223, 195, 115, 0.25) !important;
}

textarea::placeholder, input::placeholder {
    color: var(--civ6-text-muted) !important;
    font-style: italic !important;
    text-transform: none !important;
}

/* ---- Buttons ---- */
button.primary {
    background: linear-gradient(135deg, var(--civ6-dark-gold), var(--civ6-gold)) !important;
    color: var(--civ6-dark-brown) !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'Cinzel', serif !important;
    font-weight: 600 !important;
    letter-spacing: 0.05em !important;
}

button.primary:hover {
    background: linear-gradient(135deg, var(--civ6-gold), #edd99a) !important;
}

button.secondary {
    background: var(--civ6-brown) !important;
    color: var(--civ6-gold) !important;
    border: 1px solid var(--civ6-dark-gold) !important;
    border-radius: 6px !important;
    font-family: 'Cinzel', serif !important;
}

button.secondary:hover {
    background: var(--civ6-dark-brown) !important;
}

/* ---- Sidebar ---- */
.sidebar-title {
    color: var(--civ6-gold);
    font-family: 'Cinzel', serif;
    font-weight: 600;
    font-size: 0.95em;
    letter-spacing: 0.08em;
    border-bottom: 1px solid var(--civ6-dark-gold);
    padding-bottom: 6px;
    margin-bottom: 10px;
}

/* Labels — Cinzel but not uppercase */
label, .label-text, span.text-lg {
    color: var(--civ6-gold) !important;
    font-family: 'Cinzel', serif !important;
    font-size: 0.85em !important;
    text-transform: none !important;
}

/* Radio option labels */
.gradio-radio label span {
    text-transform: none !important;
    font-family: 'EB Garamond', serif !important;
    color: var(--civ6-text) !important;
    font-size: 1em !important;
}

/* ---- Scrollbar ---- */
::-webkit-scrollbar { width: 8px; }
::-webkit-scrollbar-track { background: var(--civ6-dark-brown); }
::-webkit-scrollbar-thumb { background: var(--civ6-dark-gold); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--civ6-gold); }

/* ---- Footer ---- */
footer { opacity: 0.3; }

/* ---- Reset leaky styles ---- */
* { font-variant: normal !important; }

/* ---- LAYOUT: full-viewport flex with pinned input ---- */
.gradio-container > .main,
.gradio-container > div:first-child {
    height: 100vh !important;
    display: flex !important;
    flex-direction: column !important;
    overflow: hidden !important;
}

.main-row {
    flex: 1 1 0 !important;
    min-height: 0 !important;
    overflow: hidden !important;
}

.chat-column {
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
    overflow: hidden !important;
}

.chat-column > div:first-child {
    flex: 1 1 0 !important;
    min-height: 0 !important;
    overflow: hidden !important;
}

.chat-column .chatbot {
    height: 100% !important;
    max-height: 100% !important;
    overflow-y: auto !important;
}

.chat-input {
    flex-shrink: 0 !important;
    padding: 8px 0 4px 0 !important;
}

.sidebar-column {
    overflow-y: auto !important;
    height: 100% !important;
}
"""

# ---------------------------------------------------------------------------
# UI Builder
# ---------------------------------------------------------------------------


def create_ui(
    config: Config = DEFAULT_CONFIG,
    engine: ChatEngine | None = None,
    rag: CivKnowledgeRAG | None = None,
) -> gr.Blocks:
    """Build and return the Gradio Blocks app (does not launch it)."""

    if engine is None:
        engine = ChatEngine(config=config, rag=rag)

    def respond(
        message: str,
        chat_history: list,
        expertise_choice: str,
    ) -> Generator:
        """Handle a user message: capture screen, query LLM, stream response."""
        expertise = {
            "Beginner": ExpertiseLevel.BEGINNER,
            "Intermediate": ExpertiseLevel.INTERMEDIATE,
            "Advanced": ExpertiseLevel.ADVANCED,
        }.get(expertise_choice, ExpertiseLevel.INTERMEDIATE)

        # Capture screenshot
        screenshot = None
        screenshot_b64 = None
        try:
            screenshot = capture_window(
                title_search=config.capture.window_title_search,
                fallback_titles=config.capture.fallback_titles,
                max_width=config.capture.max_image_width,
                max_height=config.capture.max_image_height,
            )
            # Create base64 thumbnail for display
            thumb = screenshot.copy()
            thumb.thumbnail((400, 225))
            buf = io.BytesIO()
            thumb.save(buf, format="PNG")
            screenshot_b64 = base64.b64encode(buf.getvalue()).decode()
            logger.info("Screenshot captured successfully")
        except WindowNotFoundError:
            logger.info("Game window not found — proceeding without screenshot")
        except Exception as e:
            logger.warning(f"Screenshot capture failed: {e}")

        # Build display message with screenshot thumbnail
        display_parts = []
        if screenshot_b64:
            display_parts.append(
                f"📸 *Screenshot captured*\n\n"
                f"![Game Screenshot](data:image/png;base64,{screenshot_b64})"
            )
        else:
            display_parts.append("📸 *No game window found — answering from text only*")
        display_parts.append(f"\n\n**You:** {message}")

        # Add user message to history
        chat_history = chat_history + [
            {"role": "user", "content": message},
        ]
        # Yield with empty assistant to show "thinking"
        chat_history = chat_history + [
            {"role": "assistant", "content": ""},
        ]
        yield chat_history

        # Stream LLM response
        partial = ""
        for chunk in engine.chat(message, screenshot=screenshot, expertise=expertise):
            partial += chunk
            chat_history[-1] = {"role": "assistant", "content": partial}
            yield chat_history

    # --- Build the Gradio app ---
    with gr.Blocks(title="Civ AI — Grand Strategist", fill_height=True) as app:
        gr.HTML('<div class="app-title">⚔️ The Grand Strategist ⚔️</div>')
        gr.HTML('<div class="subtitle">Your Civilization VI AI Advisor</div>')

        with gr.Row(elem_classes="main-row"):
            with gr.Column(scale=4, elem_classes="chat-column"):
                chatbot = gr.Chatbot(
                    show_label=False,
                )
                msg = gr.Textbox(
                    placeholder="Ask your advisor… What should I build? Where should I settle?",
                    show_label=False,
                    container=False,
                    elem_classes="chat-input",
                )

            with gr.Column(scale=1, elem_classes="sidebar-column"):
                gr.HTML('<div class="sidebar-title">⚙ Advisor Settings</div>')

                expertise = gr.Radio(
                    choices=["Beginner", "Intermediate", "Advanced"],
                    value="Intermediate",
                    label="Expertise Level",
                )

                clear_btn = gr.Button("🗑 Clear History", variant="secondary", size="sm")

                gr.HTML(
                    '<div style="margin-top: 20px; padding: 10px; border: 1px solid '
                    'rgba(169,140,54,0.3); border-radius: 6px; font-size: 0.8em; '
                    'color: rgba(243,236,215,0.6); line-height: 1.5;">'
                    "<strong style='color: #dfc373;'>💡 TIP</strong><br>"
                    "The advisor captures your game screen each time you send a message. "
                    "Make sure Civ VI is visible before asking a question."
                    "</div>"
                )

        # Wire events
        msg.submit(
            fn=respond,
            inputs=[msg, chatbot, expertise],
            outputs=[chatbot],
        ).then(lambda: "", outputs=[msg])

        clear_btn.click(
            fn=lambda: (engine.clear_history(), [])[1],
            outputs=[chatbot],
        )

    return app


def launch_ui(
    config: Config = DEFAULT_CONFIG,
    engine: ChatEngine | None = None,
    rag: CivKnowledgeRAG | None = None,
    share: bool = False,
) -> None:
    """Build and launch the Gradio app."""
    app = create_ui(config=config, engine=engine, rag=rag)
    app.launch(
        server_port=config.gradio_port,
        share=share,
        inbrowser=False,  # Orchestrator handles opening the browser
        css=CIV6_CSS,
        theme=gr.themes.Base(),
    )
