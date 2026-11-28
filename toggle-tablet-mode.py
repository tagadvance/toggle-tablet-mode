#!/usr/bin/env python3

import re
import subprocess
import sys

ORIENTATIONS = ('left', 'right', 'inverted')


class ToggleError(Exception):
    pass


def main(args: list[str]) -> int:
    if len(args) > 1 or (args and args[0] not in ORIENTATIONS):
        print(
            f'usage: toggle-tablet-mode.py [{"|".join(ORIENTATIONS)}]', file=sys.stderr
        )
        return 2
    orientation = args[0] if args else None

    # toggling from inverted to right should not re-enable the input devices
    if orientation is None:
        # default behavior
        toggle_input()
        reset_display_orientation()
    else:
        # we are already in this orientation: reset OR the keyboard is enabled and needs to be disabled
        if is_in_orientation(orientation) or is_input_enabled():
            toggle_input()
        toggle_display_orientation(orientation)
    return 0


def is_input_enabled() -> bool:
    keyboard_id = get_keyboard()
    return is_enabled(keyboard_id)


def toggle_input() -> None:
    keyboard_id = get_keyboard()
    touchpad_id = get_touchpad()
    toggle_device(keyboard_id)
    toggle_device(touchpad_id)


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


def toggle_device(device: str) -> None:
    new_state = 0 if is_enabled(device) else 1
    run('xinput', 'set-prop', device, 'Device Enabled', str(new_state))


def is_enabled(device: str) -> bool:
    m = re.search(
        r'Device Enabled \(\d+\):\s*(\d+)', run('xinput', 'list-props', device)
    )
    if m is None:
        raise ToggleError(f'no "Device Enabled" property on input device {device}')
    return m.group(1) != '0'


def is_in_orientation(orientation: str) -> bool:
    current_orientation = get_orientation()
    return current_orientation == orientation


def toggle_display_orientation(orientation: str) -> None:
    set_display_orientation('normal' if is_in_orientation(orientation) else orientation)


def get_orientation() -> str:
    m = re.search(
        r'^eDP\S*\s+connected\s+(?:primary\s+)?\S+\s+\(0x[0-9a-f]+\)\s+(\w+)',
        run('xrandr', '--query', '--verbose'),
        re.MULTILINE,
    )
    if m is None:
        raise ToggleError('cannot read the eDP display orientation from xrandr')
    return m.group(1)


def set_display_orientation(orientation: str) -> None:
    run('xrandr', '-o', orientation)


def reset_display_orientation() -> None:
    set_display_orientation('normal')


def run(*args: str) -> str:
    return subprocess.run(list(args), capture_output=True, text=True, check=True).stdout


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
