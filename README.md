# Toggle Tablet Mode -- Debian/Ubuntu on an ENVY x360

[![CI](https://img.shields.io/github/actions/workflow/status/tagadvance/toggle-tablet-mode/ci.yml)](https://github.com/tagadvance/toggle-tablet-mode/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/tagadvance/toggle-tablet-mode)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)

## Support
Please note that **Wayland is not supported**.
```bash
sudo apt-get update
sudo apt install xinput
```

## What's this?
This is a script for 2-in-1 laptops. It allows one to disable/re-enable the keyboard and touchpad. It was specifically designed to run on an HP ENVY x360; however, it should work on any HP 2-in-1 running Ubuntu 20+. Your mileage may vary!

## Installation
```bash
mkdir -p ~/git; cd ~/git; git clone git@github.com:tagadvance/toggle-tablet-mode.git
cd toggle-tablet-mode
# create shortcut
./install-desktop.py
```

Finally, add the toggle button to your dock/favorites. Tap the icon to disable or re-enable your keyboard and touchpad.

![toggle icon](toggle.png)

## Inspiration
The following two Ask Ubuntu questions served as the inspiration for this script.
 
* [Switch into tablet mode (in Gnome)](https://askubuntu.com/questions/716501/switch-into-tablet-mode-in-gnome/739091)
* [Can I make my keyboard disable / enter tablet mode when folding back my display?](https://askubuntu.com/questions/867350/can-i-make-my-keyboard-disable-enter-tablet-mode-when-folding-back-my-display)

---
Support this project via [GitHub Sponsors](https://github.com/sponsors/tagadvance).
