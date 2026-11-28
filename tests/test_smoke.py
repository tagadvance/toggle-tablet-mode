import importlib.util
from pathlib import Path


def test_module_exposes_main() -> None:
    path = Path(__file__).resolve().parent.parent / 'toggle-tablet-mode.py'
    spec = importlib.util.spec_from_file_location('toggle_tablet_mode', path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(module.main)
