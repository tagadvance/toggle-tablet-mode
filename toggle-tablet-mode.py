#!/usr/bin/env python3

import re
import subprocess
import sys

ORIENTATIONS = ('left', 'right', 'inverted')
TOUCH_MATRICES = {
    'normal': '1 0 0 0 1 0 0 0 1',
    'left': '0 -1 1 1 0 0 0 0 1',
    'right': '0 1 0 -1 0 1 0 0 1',
    'inverted': '-1 0 1 0 -1 1 0 0 1',
}


class ToggleError(Exception):
    pass


def main(args: list[str]) -> int:
    if len(args) > 1 or (args and args[0] not in ORIENTATIONS):
        print(
            f'usage: toggle-tablet-mode.py [{"|".join(ORIENTATIONS)}]', file=sys.stderr
        )
        return 2
    orientation = args[0] if args else None

    if orientation is None:
        enabled = not is_input_enabled()
        display = 'normal'
    elif get_orientation() == orientation and not is_input_enabled():
        # tapping the same orientation again restores laptop mode
        enabled = True
        display = 'normal'
    else:
        # toggling from inverted to right should not re-enable the input devices
        enabled = False
        display = orientation

    # rotate first so a failed rotation never leaves input disabled
    if enabled:
        set_input_enabled(True)
        set_display_orientation(display)
    else:
        set_display_orientation(display)
        set_input_enabled(False)
    return 0


def is_input_enabled() -> bool:
    keyboard_id = get_keyboard()
    return is_enabled(keyboard_id)


def set_input_enabled(enabled: bool) -> None:
    state = '1' if enabled else '0'
    for device in (get_keyboard(), get_touchpad()):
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
        run('xrandr', '--query', '--verbose'),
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


def set_display_orientation(orientation: str) -> None:
    run('xrandr', '-o', orientation)
    matrix = TOUCH_MATRICES[orientation].split()
    for device in get_touchscreens():
        run('xinput', 'set-prop', device, 'Coordinate Transformation Matrix', *matrix)


def run(*args: str) -> str:
    return subprocess.run(list(args), capture_output=True, text=True, check=True).stdout


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
