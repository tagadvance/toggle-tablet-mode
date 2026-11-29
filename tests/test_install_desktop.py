import shutil
import stat
from pathlib import Path

import pytest
from conftest import ROOT, load_script

LAUNCHERS = {
    'toggle.desktop': ('', 'Toggle Tablet Mode', 'toggle.png'),
    'toggle-left.desktop': (
        ' left',
        'Toggle Tablet Mode and Rotate Left',
        'toggle-left.png',
    ),
    'toggle-right.desktop': (
        ' right',
        'Toggle Tablet Mode and Rotate Right',
        'toggle-right.png',
    ),
    'toggle-inverted.desktop': (
        ' inverted',
        'Toggle Tablet Mode and Invert Display',
        'toggle-inverted.png',
    ),
}


def install(clone: Path, home: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    clone.mkdir(parents=True)
    shutil.copy(ROOT / 'install-desktop.py', clone)
    monkeypatch.setenv('HOME', str(home))
    load_script(clone / 'install-desktop.py').main()
    return home / '.local/share/applications'


def test_importing_installs_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv('HOME', str(tmp_path))
    (tmp_path / '.local/share/applications').mkdir(parents=True)

    load_script(ROOT / 'install-desktop.py')

    assert list((tmp_path / '.local/share/applications').iterdir()) == []


def test_writes_the_launchers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clone = tmp_path / 'src/toggle-tablet-mode'
    (tmp_path / 'home/.local/share/applications').mkdir(parents=True)

    applications = install(clone, tmp_path / 'home', monkeypatch)

    assert sorted(p.name for p in applications.iterdir()) == sorted(LAUNCHERS)
    for filename, (argument, title, icon) in LAUNCHERS.items():
        path = applications / filename
        assert path.read_text() == (
            '#!/usr/bin/env xdg-open\n'
            '[Desktop Entry]\n'
            'Version=1.0\n'
            'Type=Application\n'
            'Terminal=false\n'
            f'Exec="{clone}/toggle-tablet-mode.py"{argument}\n'
            f'Name={title}\n'
            f'Comment={title}\n'
            f'Icon={clone}/{icon}\n'
        )
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_creates_the_applications_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    applications = install(tmp_path / 'clone', tmp_path / 'home', monkeypatch)

    assert sorted(p.name for p in applications.iterdir()) == sorted(LAUNCHERS)


def test_quotes_a_clone_path_with_reserved_characters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = tmp_path / 'my "clone" $HOME `x` \\'

    applications = install(clone, tmp_path / 'home', monkeypatch)

    lines = (applications / 'toggle-left.desktop').read_text().splitlines()
    escaped = 'my \\\\"clone\\\\" \\\\$HOME \\\\`x\\\\` \\\\\\\\'
    assert f'Exec="{tmp_path}/{escaped}/toggle-tablet-mode.py" left' in lines
    icon = 'my "clone" $HOME `x` \\\\'
    assert f'Icon={tmp_path}/{icon}/toggle-left.png' in lines


def test_refuses_a_clone_path_with_a_percent_sign(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(SystemExit) as refusal:
        install(tmp_path / '100% clone', tmp_path / 'home', monkeypatch)

    assert '%' in str(refusal.value)
    assert not (tmp_path / 'home/.local/share/applications').exists()
