"""Configuration for Civ AI."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class ExpertiseLevel(Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


@dataclass
class ModelConfig:
    primary: str = "qwen2.5vl:7b"
    fallback_1: str = "qwen2.5vl:32b"
    fallback_2: str = "qwen2.5vl:7b"
    temperature: float = 0.7
    context_length: int = 32768
    ollama_host: str = "http://localhost:11434"


@dataclass
class CaptureConfig:
    window_title_search: str = "Civilization"
    fallback_titles: list[str] = field(
        default_factory=lambda: [
            "Civilization VI",
            "Civilization® VI",
            "Sid Meier",
            "Civ6",
            "CIVILIZATION",
            "2K Launcher",
        ]
    )
    max_image_width: int = 1920
    max_image_height: int = 1080


@dataclass
class LayoutConfig:
    game_width_ratio: float = 0.70
    chat_width_ratio: float = 0.30
    padding: int = 0


@dataclass
class SteamConfig:
    app_id: str = "289070"
    launch_args: list[str] = field(
        default_factory=lambda: ["-windowed"]
    )
    startup_timeout_seconds: int = 120
    poll_interval_seconds: int = 3


@dataclass
class RAGConfig:
    embedding_model: str = "all-MiniLM-L6-v2"
    collection_name: str = "civ6_knowledge"
    top_k: int = 8
    chunk_max_tokens: int = 512
    persist_directory: str = ".chromadb"


@dataclass
class Config:
    model: ModelConfig = field(default_factory=ModelConfig)
    capture: CaptureConfig = field(default_factory=CaptureConfig)
    layout: LayoutConfig = field(default_factory=LayoutConfig)
    steam: SteamConfig = field(default_factory=SteamConfig)
    rag: RAGConfig = field(default_factory=RAGConfig)
    expertise_level: ExpertiseLevel = ExpertiseLevel.INTERMEDIATE
    project_root: Path = field(default_factory=lambda: Path(__file__).parent.parent)
    knowledge_data_dir: Path = field(init=False)
    gradio_port: int = 7860

    def __post_init__(self):
        self.knowledge_data_dir = self.project_root / "src" / "knowledge" / "data"

    @property
    def active_model(self) -> str:
        return self.model.primary


# Singleton default config
DEFAULT_CONFIG = Config()
DEFAULT_MODEL = DEFAULT_CONFIG.model.primary
