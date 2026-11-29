import importlib.util
import subprocess
import sys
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
            if c[0] == 'gnome'
            or c[:2] in (('xinput', 'set-prop'), ('xrandr', '-o'), ('gsettings', 'set'))
        ]


class FakeSubprocess:
    """Stands in for subprocess.run: records notify-send and gsettings calls."""

    def __init__(self) -> None:
        self.notifications: list[list[str]] = []
        self.gsettings: list[tuple[str, ...]] = []
        self.gsettings_error: Exception | None = None
        self.gsettings_returncode = 0

    def __call__(
        self, args: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        if args[0] == 'gsettings':
            self.gsettings.append(tuple(args))
            if self.gsettings_error is not None:
                raise self.gsettings_error
            return subprocess.CompletedProcess(
                args, self.gsettings_returncode, stdout='', stderr=''
            )
        assert args[0] == 'notify-send'
        self.notifications.append(args)
        return subprocess.CompletedProcess(args, 0, stdout='', stderr='')


@pytest.fixture(autouse=True)
def fake_subprocess(monkeypatch: pytest.MonkeyPatch) -> FakeSubprocess:
    """Replaces subprocess.run so no test ever notifies or touches gsettings."""
    fake = FakeSubprocess()
    monkeypatch.setattr(subprocess, 'run', fake)
    return fake


@pytest.fixture
def notifications(fake_subprocess: FakeSubprocess) -> list[list[str]]:
    return fake_subprocess.notifications


@pytest.fixture(autouse=True)
def no_gnome(monkeypatch: pytest.MonkeyPatch) -> None:
    """Hides PyGObject so no test ever reaches the real display configuration."""
    monkeypatch.setitem(sys.modules, 'gi', None)
    monkeypatch.setitem(sys.modules, 'gi.repository', None)
