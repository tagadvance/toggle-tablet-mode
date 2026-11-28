#!/usr/bin/env python3

import re
import subprocess
from sys import argv


class ToggleError(Exception):
    pass


def main() -> None:
    orientation = None if (len(argv) < 2) else argv[1]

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


def is_input_enabled() -> int:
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
    state = is_enabled(device)
    new_state = state ^ 1
    run('xinput', 'set-prop', device, 'Device Enabled', str(new_state))


def is_enabled(device: str) -> int:
    m = re.search(
        r'Device Enabled \(\d+\):\s*(\d+)', run('xinput', 'list-props', device)
    )
    if m is None:
        raise ToggleError(f'no "Device Enabled" property on input device {device}')
    return int(m.group(1))


def is_in_orientation(orientation: str) -> bool:
    current_orientation = get_orientation()
    return current_orientation == orientation


def toggle_display_orientation(orientation: str) -> None:
    set_display_orientation('normal' if is_in_orientation(orientation) else orientation)


def get_orientation() -> str:
    line = next(
        line
        for line in run('xrandr', '--query', '--verbose').splitlines()
        if 'eDP' in line
    )
    return line.split(' ')[5]


def set_display_orientation(orientation: str) -> None:
    run('xrandr', '-o', orientation)


def reset_display_orientation() -> None:
    set_display_orientation('normal')


def run(*args: str) -> str:
    return subprocess.run(list(args), capture_output=True, text=True, check=True).stdout


if __name__ == '__main__':
    main()
