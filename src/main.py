"""Entry point and startup orchestrator for Civ AI."""

import logging
import sys
import threading
import time
from pathlib import Path

# Configure logging FIRST — before any imports that might log
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("civ-ai")

BANNER = r"""
  ╔══════════════════════════════════════════════╗
  ║   ⚔️  CIV AI — THE GRAND STRATEGIST  ⚔️      ║
  ║   Your Civilization VI AI Advisor            ║
  ╚══════════════════════════════════════════════╝
"""


def _step(msg: str) -> None:
    logger.info(f"▸ {msg}")
    sys.stdout.flush()


def main(config: "Config | None" = None, skip_game: bool = False) -> None:
    """Launch the full Civ AI experience.

    Args:
        config: Override the default configuration.
        skip_game: If True, skip launching Civ VI (useful for development).
    """
    print(BANNER)

    # --- Lazy imports so banner prints immediately ---
    _step("Loading modules …")
    from src.config import Config, DEFAULT_CONFIG
    from src.knowledge.rag import CivKnowledgeRAG
    from src.llm import ChatEngine, check_ollama_health, ensure_model, OllamaError
    from src.ui import create_ui, CIV6_CSS
    from src.window_manager import (
        arrange_windows,
        launch_civ6_via_steam,
        open_url_in_browser,
        wait_for_window,
    )

    config = config or DEFAULT_CONFIG
    logger.info("✓ Modules loaded")

    # ------------------------------------------------------------------
    # Step 0: Check Screen Recording permission
    # ------------------------------------------------------------------
    from src.capture import list_windows
    test_windows = list_windows()
    if not test_windows:
        logger.warning(
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  ⚠️  SCREEN RECORDING PERMISSION REQUIRED\n"
            "  \n"
            "  No windows are visible — macOS is blocking window access.\n"
            "  \n"
            "  To fix: System Settings → Privacy & Security →\n"
            "  Screen Recording → enable your terminal app\n"
            "  (Terminal, iTerm2, VS Code, etc.)\n"
            "  \n"
            "  Then restart this app.\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        )
    else:
        logger.info(f"✓ Screen Recording OK ({len(test_windows)} windows visible)")

    # ------------------------------------------------------------------
    # Step 1: Check Ollama
    # ------------------------------------------------------------------
    _step("Checking Ollama …")
    if not check_ollama_health(config.model.ollama_host):
        logger.info("Ollama not running — attempting to start …")
        import subprocess
        try:
            subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(3)
        except FileNotFoundError:
            logger.error(
                "Ollama is not installed. Please install it from https://ollama.com"
            )
            sys.exit(1)

        if not check_ollama_health(config.model.ollama_host):
            logger.error("Could not start Ollama. Please start it manually.")
            sys.exit(1)

    logger.info("✓ Ollama is running")

    # ------------------------------------------------------------------
    # Step 2: Ensure model is available
    # ------------------------------------------------------------------
    _step(f"Checking model {config.model.primary} …")
    try:
        ensure_model(config.model.primary, config.model.ollama_host)
        logger.info(f"✓ Model {config.model.primary} is ready")
    except OllamaError as e:
        logger.error(f"Model error: {e}")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Step 3: Build RAG index
    # ------------------------------------------------------------------
    _step("Building knowledge index …")
    rag = CivKnowledgeRAG(
        data_dir=config.knowledge_data_dir,
        persist_dir=str(config.project_root / config.rag.persist_directory),
        embedding_model=config.rag.embedding_model,
        collection_name=config.rag.collection_name,
    )
    chunk_count = rag.build_index()
    logger.info(f"✓ Indexed {chunk_count} knowledge chunks")

    # ------------------------------------------------------------------
    # Step 4: Launch Civ VI (unless skipped)
    # ------------------------------------------------------------------
    if not skip_game:
        _step("Launching Civilization VI via Steam …")
        logger.info(
            "💡 TIP: Set Civ VI to windowed mode in Steam → Right-click "
            "Civilization VI → Properties → Launch Options → add: -windowed"
        )
        launch_civ6_via_steam(app_id=config.steam.app_id)
        _step(
            f"Waiting for Civ VI window (timeout: "
            f"{config.steam.startup_timeout_seconds}s) …"
        )
        logger.info(
            "⚠ If window detection fails, grant Screen Recording permission: "
            "System Settings → Privacy & Security → Screen Recording → enable Terminal"
        )
        found = wait_for_window(
            title_search=config.capture.window_title_search,
            timeout=config.steam.startup_timeout_seconds,
            poll_interval=config.steam.poll_interval_seconds,
        )
        if found:
            logger.info("✓ Civ VI window detected")
        else:
            logger.warning(
                "⚠ Civ VI window not found — continuing without game. "
                "You can launch the game manually."
            )
    else:
        logger.info("Skipping game launch (--skip-game)")

    # ------------------------------------------------------------------
    # Step 5: Start chat engine + Gradio UI
    # ------------------------------------------------------------------
    _step("Starting the Grand Strategist …")
    engine = ChatEngine(config=config, rag=rag)
    app = create_ui(config=config, engine=engine, rag=rag)

    gradio_url = f"http://localhost:{config.gradio_port}"

    # Open browser and arrange windows after a short delay
    def _post_launch():
        time.sleep(3)
        open_url_in_browser(gradio_url)
        if not skip_game:
            time.sleep(2)
            _step("Arranging windows …")
            arrange_windows(
                game_app_name="Civilization VI",
                game_ratio=config.layout.game_width_ratio,
                padding=config.layout.padding,
            )
            logger.info("✓ Windows arranged")
        logger.info(f"✓ Ready! Chat at {gradio_url}")

    threading.Thread(target=_post_launch, daemon=True).start()

    import gradio as gr
    app.launch(
        server_port=config.gradio_port,
        share=False,
        inbrowser=False,
        css=CIV6_CSS,
        theme=gr.themes.Base(),
    )


if __name__ == "__main__":
    skip = "--skip-game" in sys.argv
    main(skip_game=skip)
