# Toggle Tablet Mode -- Debian/Ubuntu on an ENVY x360

[![CI](https://img.shields.io/github/actions/workflow/status/tagadvance/toggle-tablet-mode/ci.yml)](https://github.com/tagadvance/toggle-tablet-mode/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/tagadvance/toggle-tablet-mode)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)

## Support
Please note that **Wayland is not supported**.
```bash
sudo apt-get update
sudo apt install xinput x11-xserver-utils
```
Check the session type with `echo $XDG_SESSION_TYPE`. It must print `x11`.

Tablet mode supports the built-in display only, so disconnect external monitors before rotating. Stylus and pen input is not rotated with the display. Install `libnotify-bin` to see a popup when the toggle fails.

On GNOME, install `python3-gi` so the rotation goes through GNOME and survives closing the lid. On other desktops, closing the lid while rotated can reset the display but not the touch mapping. Tap the plain "Toggle Tablet Mode" launcher to recover.

## What's this?
This is a script for 2-in-1 laptops. It allows one to disable/re-enable the keyboard and touchpad. It was specifically designed to run on an HP ENVY x360; however, it should work on any HP 2-in-1 running Ubuntu 20+. Your mileage may vary!

On GNOME, tablet mode also turns the on-screen keyboard on so the lock screen can still be unlocked. It turns the on-screen keyboard off again when the keyboard is re-enabled, which overrides the "Screen Keyboard" accessibility setting.

## Installation
```bash
mkdir -p ~/git; cd ~/git; git clone https://github.com/tagadvance/toggle-tablet-mode.git
cd toggle-tablet-mode
# create shortcut
./install-desktop.py
```

Finally, add the toggle button to your dock/favorites. Tap the icon to disable or re-enable your keyboard and touchpad.

![toggle icon](toggle.png)

The installer creates four launchers:

| Icon | Launcher | What it does |
| --- | --- | --- |
| ![toggle](toggle.png) | Toggle Tablet Mode | Disables or re-enables the keyboard and touchpad. Resets the screen to normal orientation. |
| ![toggle left](toggle-left.png) | Toggle Tablet Mode and Rotate Left | Rotates the screen left and disables the keyboard and touchpad. Tap it again while rotated left to restore laptop mode. |
| ![toggle right](toggle-right.png) | Toggle Tablet Mode and Rotate Right | Rotates the screen right and disables the keyboard and touchpad. Tap it again while rotated right to restore laptop mode. |
| ![toggle inverted](toggle-inverted.png) | Toggle Tablet Mode and Invert Display | Turns the screen upside down and disables the keyboard and touchpad. Tap it again while inverted to restore laptop mode. |

The touchscreen is rotated together with the display.

If you move the clone, re-run `./install-desktop.py`. The launchers store its absolute path.

## Recovery
If the keyboard and touchpad are disabled and you cannot tap a launcher:

1. Tap the plain "Toggle Tablet Mode" launcher. It re-enables input and resets the screen.
2. Otherwise, plug in a USB keyboard or mouse. External devices are never disabled. Open a terminal and run:
   ```bash
   xinput enable "AT Translated Set 2 keyboard"
   xrandr -o normal
   ```
   Then run `xinput list` to find the touchpad id, and `xinput enable <id>`.
3. As a last resort, log out or reboot. The changes do not survive a new X session.

On desktops other than GNOME, a locked screen in tablet mode needs a USB keyboard to unlock.

## Uninstall
```bash
rm ~/.local/share/applications/toggle{,-left,-right,-inverted}.desktop
```

## Why not automatic?
The launchers are manual because Linux cannot detect the fold or the screen orientation on the hardware this was written for. On an HP ENVY x360 15-ds1xxx (Ryzen 4000 series), checked on kernels 6.12 and 7.3:

* The `hp_wmi` driver advertises a tablet mode switch, but it never changes state. The firmware does not implement the query the driver relies on.
* The firmware reports the hinge and the accelerometer through the AMD Sensor Fusion Hub. The `amd_sfh` driver finds no sensors, and forcing them with `amd_sfh.sensor_mask=5` does not help.
* HP's own accelerometer device (`HPQ6007`) is declared by the firmware, but `hp_accel` cannot read a sensor behind it.

Other models may behave differently. To check yours, run `sudo evtest` on the "HP WMI hotkeys" device and fold the screen, and look for devices under `/sys/bus/iio/devices`. Folding the screen fully back once left the built-in keyboard and touchpad unresponsive until a restart, while this script was not running. The likely cause is the laptop's firmware disabling them, but this was observed only once and was not reproduced.

## Inspiration
The following two Ask Ubuntu questions served as the inspiration for this script.
 
* [Switch into tablet mode (in Gnome)](https://askubuntu.com/questions/716501/switch-into-tablet-mode-in-gnome/739091)
* [Can I make my keyboard disable / enter tablet mode when folding back my display?](https://askubuntu.com/questions/867350/can-i-make-my-keyboard-disable-enter-tablet-mode-when-folding-back-my-display)

---
Support this project via [GitHub Sponsors](https://github.com/sponsors/tagadvance).
