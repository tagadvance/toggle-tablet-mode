import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load_script(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(path.stem.replace('-', '_'), path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def toggle() -> ModuleType:
    return load_script(ROOT / 'toggle-tablet-mode.py')


class FakeRun:
    """Stands in for the subprocess wrapper: records every call and answers queries."""

    def __init__(self, responses: dict[tuple[str, ...], str]) -> None:
        self.responses = responses
        self.failures: dict[tuple[str, ...], Exception] = {}
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, *args: str) -> str:
        self.calls.append(args)
        if args in self.failures:
            raise self.failures[args]
        return self.responses.get(args, '')

    def changes(self) -> list[tuple[str, ...]]:
        """Calls that change state, in order."""
        return [
            c
            for c in self.calls
            if c[:2] == ('xinput', 'set-prop') or c[:2] == ('xrandr', '-o')
        ]


@pytest.fixture(autouse=True)
def notifications(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Records notify-send calls so no test ever pops a real notification."""
    sent: list[list[str]] = []

    def fake_subprocess_run(
        args: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        assert args[0] == 'notify-send'
        sent.append(args)
        return subprocess.CompletedProcess(args, 0, stdout='', stderr='')

    monkeypatch.setattr(subprocess, 'run', fake_subprocess_run)
    return sent
