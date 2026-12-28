import ast
from pathlib import Path


def test_gui_module_parses_as_valid_python() -> None:
    gui_path = Path(__file__).parents[1] / "src" / "apit" / "gui.py"
    ast.parse(gui_path.read_text(encoding="utf-8"), filename=str(gui_path))
