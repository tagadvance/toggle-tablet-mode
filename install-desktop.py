#!/usr/bin/env python3

import os
import re
import stat
import sys

LAUNCHERS = [
    ('toggle', '', 'Toggle Tablet Mode'),
    ('toggle-left', ' left', 'Toggle Tablet Mode and Rotate Left'),
    ('toggle-right', ' right', 'Toggle Tablet Mode and Rotate Right'),
    ('toggle-inverted', ' inverted', 'Toggle Tablet Mode and Invert Display'),
]


def quote_exec_argument(argument: str) -> str:
    # Desktop Entry spec: quote and escape for Exec, then escape backslashes again
    # for the string value itself. A % cannot be escaped; main refuses it.
    quoted = '"' + re.sub(r'(["`$\\])', r'\\\1', argument) + '"'
    return quoted.replace('\\', '\\\\')


def main() -> None:
    dir_path = os.path.dirname(os.path.realpath(__file__))
    script = quote_exec_argument(os.path.join(dir_path, 'toggle-tablet-mode.py'))
    if '%' in dir_path:
        # GLib does not un-double %% when locating the executable, so no escaping works
        sys.exit(
            f'{dir_path} contains %, which desktop launchers cannot handle. '
            'Please move the clone.'
        )
    icon_dir = dir_path.replace('\\', '\\\\')
    applications = os.path.expanduser('~/.local/share/applications')
    os.makedirs(applications, exist_ok=True)
    for name, argument, title in LAUNCHERS:
        path = os.path.join(applications, f'{name}.desktop')
        with open(path, 'w') as w:
            w.write(
                f"""\
#!/usr/bin/env xdg-open
[Desktop Entry]
Version=1.0
Type=Application
Terminal=false
Exec={script}{argument}
Name={title}
Comment={title}
Icon={icon_dir}/{name}.png
"""
            )
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)


if __name__ == '__main__':
    main()
