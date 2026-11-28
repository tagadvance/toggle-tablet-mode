import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load_script(filename: str) -> ModuleType:
    path = ROOT / filename
    spec = importlib.util.spec_from_file_location(path.stem.replace('-', '_'), path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def toggle() -> ModuleType:
    return load_script('toggle-tablet-mode.py')


class FakeRun:
    """Stands in for the subprocess wrapper: records every call and answers queries."""

    def __init__(self, responses: dict[tuple[str, ...], str]) -> None:
        self.responses = responses
        self.failures: set[tuple[str, ...]] = set()
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, *args: str) -> str:
        self.calls.append(args)
        if args in self.failures:
            raise subprocess.CalledProcessError(1, list(args), '', 'simulated failure')
        return self.responses.get(args, '')

    def changes(self) -> list[tuple[str, ...]]:
        """Calls that change state, in order."""
        return [
            c
            for c in self.calls
            if c[:2] == ('xinput', 'set-prop') or c[:2] == ('xrandr', '-o')
        ]
