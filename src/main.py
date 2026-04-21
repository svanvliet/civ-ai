"""Entry point and startup orchestrator for Civ AI."""

from src.config import DEFAULT_CONFIG


def main():
    """Launch the Civ AI advisor."""
    print(f"Civ AI starting with model: {DEFAULT_CONFIG.active_model}")
    print(f"Expertise level: {DEFAULT_CONFIG.expertise_level.value}")


if __name__ == "__main__":
    main()
