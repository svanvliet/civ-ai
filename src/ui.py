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
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;600;700;900&family=Cinzel+Decorative:wght@400;700&display=swap');

:root {
    --civ6-gold: #dfc373;
    --civ6-dark-gold: #a98c36;
    --civ6-parchment: #f3ecd7;
    --civ6-brown: #453c29;
    --civ6-dark-brown: #2a2418;
    --civ6-navy: #0a2239;
    --civ6-text: #f3ecd7;
    --civ6-text-dark: #22211e;
    --civ6-border: #a98c36;
}

/* Global */
body, .gradio-container {
    background: var(--civ6-dark-brown) !important;
    font-family: 'Cinzel', 'Garamond', 'Georgia', serif !important;
    color: var(--civ6-text) !important;
}

.gradio-container {
    max-width: 100% !important;
}

/* Header / title */
.app-title {
    text-align: center;
    color: var(--civ6-gold) !important;
    font-family: 'Cinzel Decorative', 'Cinzel', serif !important;
    font-weight: 700;
    font-size: 1.6em;
    text-transform: uppercase;
    letter-spacing: 0.15em;
    padding: 12px 0 4px 0;
    border-bottom: 2px solid var(--civ6-dark-gold);
    margin-bottom: 8px;
    text-shadow: 1px 1px 3px rgba(0,0,0,0.5);
}

.subtitle {
    text-align: center;
    color: var(--civ6-parchment);
    font-size: 0.85em;
    opacity: 0.7;
    margin-bottom: 12px;
    letter-spacing: 0.05em;
}

/* Chat container */
.chatbot {
    background: var(--civ6-brown) !important;
    border: 2px solid var(--civ6-dark-gold) !important;
    border-radius: 8px !important;
    box-shadow: 0 4px 16px rgba(0,0,0,0.4) !important;
}

/* Chat messages */
.chatbot .message {
    font-family: 'Cinzel', 'Georgia', serif !important;
    font-size: 0.95em !important;
    line-height: 1.6 !important;
}

.chatbot .user-message, .chatbot .message.user {
    background: var(--civ6-navy) !important;
    color: var(--civ6-parchment) !important;
    border: 1px solid var(--civ6-dark-gold) !important;
    border-radius: 8px !important;
}

.chatbot .bot-message, .chatbot .message.bot {
    background: var(--civ6-dark-brown) !important;
    color: var(--civ6-parchment) !important;
    border: 1px solid rgba(169, 140, 54, 0.4) !important;
    border-radius: 8px !important;
}

/* Input area */
.textbox textarea, .textbox input {
    background: var(--civ6-brown) !important;
    color: var(--civ6-parchment) !important;
    border: 2px solid var(--civ6-dark-gold) !important;
    border-radius: 6px !important;
    font-family: 'Cinzel', 'Georgia', serif !important;
    font-size: 0.95em !important;
}

.textbox textarea:focus, .textbox input:focus {
    border-color: var(--civ6-gold) !important;
    box-shadow: 0 0 8px rgba(223, 195, 115, 0.3) !important;
}

.textbox textarea::placeholder, .textbox input::placeholder {
    color: rgba(243, 236, 215, 0.4) !important;
}

/* Buttons */
button.primary, button.submit-btn {
    background: linear-gradient(135deg, var(--civ6-dark-gold), var(--civ6-gold)) !important;
    color: var(--civ6-dark-brown) !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'Cinzel', serif !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
    box-shadow: 0 2px 6px rgba(0,0,0,0.3) !important;
    transition: all 0.2s ease !important;
}

button.primary:hover, button.submit-btn:hover {
    background: linear-gradient(135deg, var(--civ6-gold), #edd99a) !important;
    box-shadow: 0 3px 10px rgba(223, 195, 115, 0.4) !important;
}

button.secondary {
    background: var(--civ6-brown) !important;
    color: var(--civ6-gold) !important;
    border: 1px solid var(--civ6-dark-gold) !important;
    border-radius: 6px !important;
    font-family: 'Cinzel', serif !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}

button.secondary:hover {
    background: var(--civ6-dark-brown) !important;
    border-color: var(--civ6-gold) !important;
}

/* Sidebar / settings panel */
.sidebar-panel {
    background: var(--civ6-brown) !important;
    border: 1px solid var(--civ6-dark-gold) !important;
    border-radius: 8px !important;
    padding: 12px !important;
}

/* Radio buttons / dropdowns */
.gradio-radio label, .gradio-dropdown {
    color: var(--civ6-parchment) !important;
    font-family: 'Cinzel', serif !important;
}

/* Labels */
label, .label-text {
    color: var(--civ6-gold) !important;
    font-family: 'Cinzel', serif !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
    font-size: 0.85em !important;
}

/* Scrollbar styling */
::-webkit-scrollbar {
    width: 8px;
}
::-webkit-scrollbar-track {
    background: var(--civ6-dark-brown);
}
::-webkit-scrollbar-thumb {
    background: var(--civ6-dark-gold);
    border-radius: 4px;
}
::-webkit-scrollbar-thumb:hover {
    background: var(--civ6-gold);
}

/* Screenshot thumbnail */
.screenshot-thumb img {
    border: 1px solid var(--civ6-dark-gold);
    border-radius: 4px;
    max-height: 200px;
}

/* Accordion */
.accordion {
    border: 1px solid var(--civ6-dark-gold) !important;
    background: var(--civ6-brown) !important;
    border-radius: 6px !important;
}

/* Markdown in bot messages */
.chatbot .message h1, .chatbot .message h2, .chatbot .message h3 {
    color: var(--civ6-gold) !important;
}

.chatbot .message strong {
    color: var(--civ6-gold) !important;
}

.chatbot .message ul, .chatbot .message ol {
    margin-left: 1.2em;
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
    with gr.Blocks(title="Civ AI — Grand Strategist") as app:
        gr.HTML('<div class="app-title">⚔️ The Grand Strategist ⚔️</div>')
        gr.HTML('<div class="subtitle">Your Civilization VI AI Advisor</div>')

        with gr.Row():
            with gr.Column(scale=4):
                chatbot = gr.Chatbot(
                    height=600,
                    show_label=False,
                )
                msg = gr.Textbox(
                    placeholder="What should I build next? Where should I settle? What's happening on my borders?",
                    show_label=False,
                    container=False,
                    scale=4,
                )

            with gr.Column(scale=1):
                gr.HTML('<div style="color: var(--civ6-gold); font-family: Cinzel, serif; '
                        'text-transform: uppercase; letter-spacing: 0.1em; font-size: 0.9em; '
                        'border-bottom: 1px solid #a98c36; padding-bottom: 6px; margin-bottom: 10px;">'
                        '⚙ Advisor Settings</div>')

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
