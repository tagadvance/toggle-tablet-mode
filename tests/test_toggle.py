import subprocess
from types import ModuleType
from typing import Any

import pytest
from conftest import FakeRun

XINPUT_LIST = (
    '⎡ Virtual core pointer                    \tid=2\t[master pointer  (3)]\n'
    '⎜   ↳ Virtual core XTEST pointer              \tid=4\t[slave  pointer  (2)]\n'
    '⎜   ↳ ELAN2514:00 04F3:29CE                   \tid=8\t[slave  pointer  (2)]\n'
    '⎜   ↳ SYNA3290:01 06CB:CD4F Touchpad          \tid=11\t[slave  pointer  (2)]\n'
    '⎣ Virtual core keyboard                   \tid=3\t[master keyboard (2)]\n'
    '    ↳ Virtual core XTEST keyboard             \tid=5\t[slave  keyboard (3)]\n'
    '    ↳ AT Translated Set 2 keyboard            \tid=12\t[slave  keyboard (3)]\n'
)

XINPUT_LIST_LONG = (
    '⎡ Virtual core pointer                    \tid=2\t[master pointer  (3)]\n'
    '\tReporting 2 classes:\n'
    '\t\tClass originated from: 8. Type: XITouchClass\n'
    '\t\tTouch mode: direct\n'
    '\t\tMax number of touches: 10\n'
    '⎜   ↳ ELAN2514:00 04F3:29CE                   \tid=8\t[slave  pointer  (2)]\n'
    '\tReporting 2 classes:\n'
    '\t\tClass originated from: 8. Type: XIButtonClass\n'
    '\t\tButtons supported: 1\n'
    '\t\tClass originated from: 8. Type: XITouchClass\n'
    '\t\tTouch mode: direct\n'
    '\t\tMax number of touches: 10\n'
    '⎜   ↳ ELAN2514:00 04F3:29CE Stylus stylus     \tid=9\t[slave  pointer  (2)]\n'
    '\tReporting 1 classes:\n'
    '\t\tClass originated from: 9. Type: XIButtonClass\n'
    '⎜   ↳ SYNA3290:01 06CB:CD4F Touchpad          \tid=11\t[slave  pointer  (2)]\n'
    '\tReporting 1 classes:\n'
    '\t\tClass originated from: 11. Type: XITouchClass\n'
    '\t\tTouch mode: dependent\n'
    '⎣ Virtual core keyboard                   \tid=3\t[master keyboard (2)]\n'
    '\tReporting 1 classes:\n'
    '\t\tClass originated from: 3. Type: XIKeyClass\n'
    '    ↳ AT Translated Set 2 keyboard            \tid=12\t[slave  keyboard (3)]\n'
    '\tReporting 1 classes:\n'
    '\t\tClass originated from: 12. Type: XIKeyClass\n'
)


def list_props(enabled: int) -> str:
    return (
        "Device 'Some Device':\n"
        f'\tDevice Enabled (174):\t{enabled}\n'
        '\tCoordinate Transformation Matrix (176):\t1.000000, 0.000000, 0.000000, '
        '0.000000, 1.000000, 0.000000, 0.000000, 0.000000, 1.000000\n'
    )


def xrandr(orientation: str, primary: bool = True) -> str:
    geometry = '1080x1920+0+0' if orientation in ('left', 'right') else '1920x1080+0+0'
    return (
        'Screen 0: minimum 320 x 200, current 1920 x 1080, maximum 16384 x 16384\n'
        f'eDP connected {"primary " if primary else ""}{geometry} (0x56) {orientation} '
        '(normal left inverted right x axis y axis) 344mm x 194mm\n'
        '\tIdentifier: 0x52\n'
        '  1920x1080 (0x56) 138.700MHz +HSync -VSync *current +preferred\n'
        'HDMI-1 disconnected (normal left inverted right x axis y axis)\n'
    )


def fake_run(
    keyboard: int = 1, touchpad: int = 1, orientation: str = 'normal'
) -> FakeRun:
    return FakeRun(
        {
            ('xinput', '--list'): XINPUT_LIST,
            ('xinput', 'list', '--long'): XINPUT_LIST_LONG,
            ('xinput', 'list-props', '12'): list_props(keyboard),
            ('xinput', 'list-props', '11'): list_props(touchpad),
            ('xrandr', '--query', '--verbose'): xrandr(orientation),
        }
    )


def test_run_passes_an_argument_list_without_a_shell(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[Any, ...]] = []

    def fake_subprocess_run(
        *args: Any, **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args[0], 0, stdout='out', stderr='')

    monkeypatch.setattr(toggle.subprocess, 'run', fake_subprocess_run)

    assert toggle.run('xrandr', '-o', 'left; touch pwned') == 'out'
    assert calls == [
        (
            (['xrandr', '-o', 'left; touch pwned'],),
            {'capture_output': True, 'text': True, 'check': True},
        )
    ]


def test_run_raises_on_a_failed_command(toggle: ModuleType) -> None:
    with pytest.raises(subprocess.CalledProcessError):
        toggle.run('false')


def test_finds_device_ids(toggle: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(toggle, 'run', fake_run())

    assert toggle.get_keyboard() == '12'
    assert toggle.get_touchpad() == '11'
    assert toggle.get_touchpad('touchpad') == '11'


def test_reads_device_enabled(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(toggle, 'run', fake_run(keyboard=0, touchpad=1))

    assert toggle.is_enabled('12') is False
    assert toggle.is_enabled('11') is True
    assert toggle.is_input_enabled() is False


def test_missing_device_raises_a_clear_error(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(toggle, 'run', FakeRun({('xinput', '--list'): ''}))

    with pytest.raises(toggle.ToggleError, match='AT Translated Set 2 keyboard'):
        toggle.get_keyboard()
    with pytest.raises(toggle.ToggleError, match='Touchpad'):
        toggle.get_touchpad()


def test_missing_enabled_property_raises_a_clear_error(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(toggle, 'run', FakeRun({}))

    with pytest.raises(toggle.ToggleError, match='Device Enabled'):
        toggle.is_enabled('12')


@pytest.mark.parametrize('orientation', ['normal', 'left', 'right', 'inverted'])
@pytest.mark.parametrize('primary', [True, False])
def test_reads_display_orientation(
    toggle: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    orientation: str,
    primary: bool,
) -> None:
    output = xrandr(orientation, primary)
    monkeypatch.setattr(
        toggle, 'run', FakeRun({('xrandr', '--query', '--verbose'): output})
    )

    assert toggle.get_orientation() == orientation


def test_unreadable_orientation_raises_a_clear_error(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = 'eDP connected (normal left inverted right x axis y axis)\n'
    monkeypatch.setattr(
        toggle, 'run', FakeRun({('xrandr', '--query', '--verbose'): output})
    )

    with pytest.raises(toggle.ToggleError, match='orientation'):
        toggle.get_orientation()


@pytest.mark.parametrize(
    'args', [['sideways'], ['normal'], ['LEFT'], ['left;reboot'], ['left', 'right']]
)
def test_invalid_argument_changes_nothing(
    toggle: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
) -> None:
    run = fake_run()
    monkeypatch.setattr(toggle, 'run', run)

    assert toggle.main(args) == 2
    assert run.calls == []
    assert (
        'usage: toggle-tablet-mode.py [left|right|inverted]' in capsys.readouterr().err
    )


def enable(device: str, state: str) -> tuple[str, ...]:
    return ('xinput', 'set-prop', device, 'Device Enabled', state)


def rotate(orientation: str) -> tuple[str, ...]:
    return ('xrandr', '-o', orientation)


MATRICES = {
    'normal': ('1', '0', '0', '0', '1', '0', '0', '0', '1'),
    'left': ('0', '-1', '1', '1', '0', '0', '0', '0', '1'),
    'right': ('0', '1', '0', '-1', '0', '1', '0', '0', '1'),
    'inverted': ('-1', '0', '1', '0', '-1', '1', '0', '0', '1'),
}


def touch(orientation: str) -> tuple[str, ...]:
    return (
        'xinput',
        'set-prop',
        '8',
        'Coordinate Transformation Matrix',
        *MATRICES[orientation],
    )


def expected_changes(state: str, display: str) -> list[tuple[str, ...]]:
    """Input is enabled before rotating and disabled only after rotating."""
    input_changes = [enable('12', state), enable('11', state)]
    display_changes = [rotate(display), touch(display)]
    if state == '1':
        return [*input_changes, *display_changes]
    return [*display_changes, *input_changes]


@pytest.mark.parametrize(
    ('keyboard', 'touchpad', 'state'), [(1, 0, '0'), (0, 1, '1'), (1, 1, '0')]
)
def test_no_argument_sets_both_devices_opposite_the_keyboard(
    toggle: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    keyboard: int,
    touchpad: int,
    state: str,
) -> None:
    run = fake_run(keyboard=keyboard, touchpad=touchpad, orientation='left')
    monkeypatch.setattr(toggle, 'run', run)

    assert toggle.main([]) == 0
    assert run.changes() == expected_changes(state, 'normal')


@pytest.mark.parametrize(
    ('keyboard', 'touchpad', 'current', 'requested', 'state', 'display'),
    [
        # laptop mode -> tablet mode
        (1, 1, 'normal', 'left', '0', 'left'),
        # same orientation while disabled -> laptop mode
        (0, 0, 'left', 'left', '1', 'normal'),
        (0, 1, 'left', 'left', '1', 'normal'),
        # another orientation while disabled stays disabled
        (0, 0, 'inverted', 'right', '0', 'right'),
        # same orientation while enabled -> disable, stay rotated
        (1, 1, 'right', 'right', '0', 'right'),
        (1, 0, 'normal', 'inverted', '0', 'inverted'),
    ],
)
def test_orientation_sets_both_devices_to_one_state(
    toggle: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    keyboard: int,
    touchpad: int,
    current: str,
    requested: str,
    state: str,
    display: str,
) -> None:
    run = fake_run(keyboard=keyboard, touchpad=touchpad, orientation=current)
    monkeypatch.setattr(toggle, 'run', run)

    assert toggle.main([requested]) == 0
    assert run.changes() == expected_changes(state, display)


def test_failed_rotation_does_not_disable_input(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = fake_run()
    run.failures.add(rotate('left'))
    monkeypatch.setattr(toggle, 'run', run)

    with pytest.raises(subprocess.CalledProcessError):
        toggle.main(['left'])
    assert enable('12', '0') not in run.calls
    assert enable('11', '0') not in run.calls


def test_finds_only_direct_touch_slave_devices(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(toggle, 'run', fake_run())

    assert toggle.get_touchscreens() == ['8']


@pytest.mark.parametrize('orientation', ['normal', 'left', 'right', 'inverted'])
def test_rotation_maps_the_touchscreen(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch, orientation: str
) -> None:
    run = fake_run()
    monkeypatch.setattr(toggle, 'run', run)

    toggle.set_display_orientation(orientation)

    assert run.changes() == [rotate(orientation), touch(orientation)]


def test_rotation_without_a_touchscreen(
    toggle: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = fake_run()
    run.responses[('xinput', 'list', '--long')] = ''
    monkeypatch.setattr(toggle, 'run', run)

    toggle.set_display_orientation('left')

    assert run.changes() == [rotate('left')]
