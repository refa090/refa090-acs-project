"""Remember which model the user picked. Nothing switches models on its own."""

from pathlib import Path

from .extract import installed_models

MODELS = {"8b": "qwen3:8b-q4_K_M", "27b": "qwen3.8:27b-mtp-q4_K_M"}
DEFAULT = "8b"
FILE = Path("data/model.txt")


def full_tag(name):
    """Turn a short name into the pinned tag; a full tag stays as it is."""
    return MODELS.get(name.strip().lower(), name.strip())


def current(file=FILE):
    """The picked model, or the default if none was picked yet."""
    saved = file.read_text(encoding="utf-8").strip() if file.exists() else ""
    return full_tag(saved or DEFAULT)


def pick(name, file=FILE):
    """Save the choice. An unknown or missing model is refused, so a typo is not saved."""
    tag = full_tag(name)
    if tag not in installed_models():
        raise ValueError(f"Model {tag} ni nameščen. Namesti ga z: ollama pull {tag}")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(tag, encoding="utf-8")
    return tag
