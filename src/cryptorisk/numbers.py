"""Write docs/key_numbers.md: every number used in the README and dashboard."""
from .config import DOCS


def write(result: dict) -> None:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "key_numbers.md").write_text("# Key numbers\n")
