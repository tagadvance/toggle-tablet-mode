#!/usr/bin/env python3

import re
import subprocess
import sys
from collections.abc import Callable
from functools import partial
from typing import Any

ORIENTATIONS = ('left', 'right', 'inverted')
TOUCH_MATRICES = {
    'normal': '1 0 0 0 1 0 0 0 1',
    'left': '0 -1 1 1 0 0 0 0 1',
    'right': '0 1 0 -1 0 1 0 0 1',
    'inverted': '-1 0 1 0 -1 1 0 0 1',
}
GNOME_TRANSFORMS = {'normal': 0, 'left': 1, 'inverted': 2, 'right': 3}


class ToggleError(Exception):
    pass


def main(args: list[str]) -> int:
    if len(args) > 1 or (args and args[0] not in ORIENTATIONS):
        usage = f'usage: toggle-tablet-mode.py [{"|".join(ORIENTATIONS)}]'
        print(usage, file=sys.stderr)
        notify_error(usage)
        return 2
    try:
        toggle(args[0] if args else None)
    except ToggleError as e:
        print(f'toggle-tablet-mode: {e}', file=sys.stderr)
        notify_error(str(e))
        return 1
    except Exception as e:
        notify_error(f'{type(e).__name__}: {e}')
        raise
    return 0


def notify_error(message: str) -> None:
    # launchers have no terminal; a missing or failing notify-send must not mask the error
    try:
        subprocess.run(
            ['notify-send', '--icon=dialog-error', 'Toggle Tablet Mode', message],
            capture_output=True,
        )
    except OSError:
        pass


def set_screen_keyboard(enabled: bool) -> None:
    # GNOME only, so a missing or failing gsettings must never fail the toggle
    try:
        subprocess.run(
            [
                'gsettings',
                'set',
                'org.gnome.desktop.a11y.applications',
                'screen-keyboard-enabled',
                'true' if enabled else 'false',
            ],
            capture_output=True,
        )
    except OSError:
        pass


def toggle(orientation: str | None) -> None:
    # look everything up before the first change so a missing device changes nothing
    keyboard = get_keyboard()
    touchpad = get_touchpad()
    touchscreens = get_touchscreens()

    if orientation is None or get_orientation() == orientation:
        # tapping the same orientation again resets the display and flips the input
        enabled = not is_enabled(keyboard)
        display = 'normal'
    else:
        # toggling from inverted to right should not re-enable the input devices
        enabled = False
        display = orientation

    try:
        # rotate first so a failed rotation never leaves input disabled
        if enabled:
            set_input_enabled([keyboard, touchpad], True)
            set_display_orientation(display, touchscreens)
            set_screen_keyboard(False)
        else:
            # on before the keyboard goes away so there is always a way to type
            set_screen_keyboard(True)
            set_display_orientation(display, touchscreens)
            set_input_enabled([keyboard, touchpad], False)
    except Exception:
        restore_laptop_mode(keyboard, touchpad, touchscreens)
        raise


def restore_laptop_mode(keyboard: str, touchpad: str, touchscreens: list[str]) -> None:
    matrix = TOUCH_MATRICES['normal'].split()
    steps: list[Callable[[], object]] = [
        partial(run, 'xinput', 'set-prop', keyboard, 'Device Enabled', '1'),
        partial(run, 'xinput', 'set-prop', touchpad, 'Device Enabled', '1'),
        partial(rotate_display, 'normal'),
        *(
            partial(
                run,
                'xinput',
                'set-prop',
                device,
                'Coordinate Transformation Matrix',
                *matrix,
            )
            for device in touchscreens
        ),
    ]
    for step in steps:
        try:
            step()
        except Exception as e:
            print(f'toggle-tablet-mode: restore failed: {e}', file=sys.stderr)
    set_screen_keyboard(False)


def set_input_enabled(devices: list[str], enabled: bool) -> None:
    state = '1' if enabled else '0'
    for device in devices:
        run('xinput', 'set-prop', device, 'Device Enabled', state)


def get_keyboard(device: str = 'AT Translated Set 2 keyboard') -> str:
    return find_device_id(device)


def get_touchpad(device: str = 'Touchpad') -> str:
    return find_device_id(device, re.IGNORECASE)


def find_device_id(device: str, flags: int = 0) -> str:
    m = re.search(
        rf'{re.escape(device)}[^\n]*\bid=(\d+)', run('xinput', '--list'), flags
    )
    if m is None:
        raise ToggleError(f'no input device named like {device!r} in xinput --list')
    return m.group(1)


def is_enabled(device: str) -> bool:
    m = re.search(
        r'Device Enabled \(\d+\):\s*(\d+)', run('xinput', 'list-props', device)
    )
    if m is None:
        raise ToggleError(f'no "Device Enabled" property on input device {device}')
    return m.group(1) != '0'


def get_orientation() -> str:
    m = re.search(
        r'^eDP\S*\s+connected\s+(?:primary\s+)?\S+\s+\(0x[0-9a-f]+\)\s+(\w+)',
        run('xrandr', '--current', '--verbose'),
        re.MULTILINE,
    )
    if m is None:
        raise ToggleError('cannot read the eDP display orientation from xrandr')
    return m.group(1)


def get_touchscreens() -> list[str]:
    # a touchpad reports "Touch mode: dependent"; master devices mirror slave classes
    ids = []
    for block in re.split(r'\n(?!\t)', run('xinput', 'list', '--long')):
        header = block.partition('\n')[0]
        m = re.search(r'\bid=(\d+)\s+\[slave\b', header)
        if m and 'Type: XITouchClass' in block and 'Touch mode: direct' in block:
            ids.append(m.group(1))
    return ids


def set_display_orientation(orientation: str, touchscreens: list[str]) -> None:
    rotate_display(orientation)
    # GNOME never maps the touchscreen, whichever way the display was rotated
    matrix = TOUCH_MATRICES[orientation].split()
    for device in touchscreens:
        run('xinput', 'set-prop', device, 'Coordinate Transformation Matrix', *matrix)


def rotate_display(orientation: str) -> None:
    if not rotate_with_gnome(orientation):
        run('xrandr', '-o', orientation)


def rotate_with_gnome(orientation: str) -> bool:
    # GNOME resets a rotation it did not apply itself when the lid closes,
    # so ask it to rotate; anything short of success falls back to xrandr
    try:
        from gi.repository import Gio, GLib

        proxy = Gio.DBusProxy.new_sync(
            Gio.bus_get_sync(Gio.BusType.SESSION),
            Gio.DBusProxyFlags.NONE,
            None,
            'org.gnome.Mutter.DisplayConfig',
            '/org/gnome/Mutter/DisplayConfig',
            'org.gnome.Mutter.DisplayConfig',
            None,
        )
        state = proxy.call_sync(
            'GetCurrentState', None, Gio.DBusCallFlags.NONE, -1, None
        ).unpack()
        logical_monitors = gnome_logical_monitors(state, orientation)
        if logical_monitors is None:
            return False
        # temporary (1) survives a lid close but not a reboot; persistent would be 2
        temporary = 1
        proxy.call_sync(
            'ApplyMonitorsConfig',
            GLib.Variant(
                '(uua(iiduba(ssa{sv}))a{sv})',
                (state[0], temporary, logical_monitors, {}),
            ),
            Gio.DBusCallFlags.NONE,
            -1,
            None,
        )
    except Exception:
        return False
    return True


def gnome_logical_monitors(
    state: tuple[Any, ...], orientation: str
) -> list[tuple[Any, ...]] | None:
    # copies GetCurrentState's layout with only the built-in panel rotated
    _serial, monitors, logical_monitors, _properties = state
    current_modes = {
        spec[0]: mode[0]
        for spec, modes, _ in monitors
        for mode in modes
        if mode[6].get('is-current')
    }
    rotated = False
    config = []
    for x, y, scale, transform, primary, specs, _ in logical_monitors:
        connectors = [spec[0] for spec in specs]
        if any(connector.startswith('eDP') for connector in connectors):
            transform = GNOME_TRANSFORMS[orientation]
            rotated = True
        monitor_modes: list[tuple[str, str, dict[str, Any]]] = [
            (c, current_modes[c], {}) for c in connectors
        ]
        config.append((x, y, scale, transform, primary, monitor_modes))
    return config if rotated else None


def run(*args: str) -> str:
    try:
        return subprocess.run(
            list(args), capture_output=True, text=True, check=True
        ).stdout
    except subprocess.CalledProcessError as e:
        raise ToggleError(f'{" ".join(args)} failed: {e.stderr.strip()}') from e
    except OSError as e:
        raise ToggleError(f'{args[0]}: {e.strerror}') from e


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
