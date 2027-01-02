# GPU Monitor

A small desktop application for Linux that shows what your NVIDIA GPU is doing, updated every second.

![GPU Monitor with its menu at the top, showing usage, clocks, power, temperature, fan, history, core tiles and the programs on the GPU](docs_images/gpu_monitor_screenshot.png)

## What it does

| Part of the window | What it shows |
|---|---|
| Top | GPU name, device ID, total VRAM and available VRAM |
| GPU usage | How busy the GPU is, in percent |
| VRAM usage | How much video memory is used, in MiB and percent |
| GPU clock and VRAM clock | The current and the highest speed, in MHz |
| Power | The current power and the power limit, in watts |
| GPU temperature | The temperature of the GPU, in °C. The number turns red above 85 °C |
| Fan | The speed in RPM. Desktop cards also show a percentage |
| Throttling | Whether something slows the GPU down, and the reason |
| History | GPU usage, VRAM usage, GPU clock, VRAM clock and GPU temperature over the last two minutes. For the clocks, 100 is the highest speed. The temperature line is red where it was above 85 °C |
| Cores in use | An upper limit for the number of busy cores, with one tile per core group |
| Programs on the GPU | Each program's name, type (Compute, Graphics or Both), process ID, GPU usage and VRAM |

The menu has three parts: **Theme** (dark, light, or like your system), **Updates** and **About**. In KDE Plasma with the Global Menu widget, it is in the panel. Otherwise, it is at the top of the window.

**Limits**

- NVIDIA does not report the usage of single cores. "Cores in use" is calculated from the overall GPU usage, so every tile shows the same value.
- In the history, the line of the VRAM clock is drawn about 5% higher than its real value. Otherwise it would hide the line of the GPU usage under full load.
- Only the first NVIDIA GPU is shown. AMD and Intel GPUs are not supported.
- On laptops, the fan speed is only shown if the laptop's Linux driver gives the fan a name (tested on ASUS). There is no percentage.
- On desktop cards, the fan speed in RPM needs driver 565 or newer. Older drivers only give the percentage.

## Supported platforms

You need:

- A Debian-based Linux distribution with a graphical desktop
- An NVIDIA GPU with NVIDIA's proprietary driver (version 510 or newer)
- Python 3.10 or newer

| Distribution | Status |
|---|---|
| Ubuntu 26.04 | Application tested on an RTX 4060 Laptop GPU |
| Ubuntu 24.04 | Expected to work |
| Debian 12 and 13 | Expected to work |
| Linux Mint 22 | Expected to work, not tested |
| Ubuntu 22.04 and older | Not supported |

The package contains only Python code (`Architecture: all`). It has been tested on 64-bit Intel/AMD (amd64) only.

On Ubuntu 24.04 and Debian 12, **Follow System** does not notice a light/dark change while the application is running. Restart it, or choose **Dark** or **Light**.

## Install

### 1. Check the NVIDIA driver

```bash
nvidia-smi
```

If this prints a table with your GPU, continue. If not, install the NVIDIA driver first (see [Libraries you may need to install yourself](#libraries-you-may-need-to-install-yourself)).

### 2. Download the package

Download the `.deb` file from the [latest release](https://github.com/aryan68125/naavi_top/releases/latest), or run:

```bash
wget https://github.com/aryan68125/naavi_top/releases/download/v1.4.0/gpu-monitor_1.4.0_all.deb
```

### 3. Install

Run this in the folder where the file is. A browser usually saves it in `Downloads`.

```bash
sudo apt install ./gpu-monitor_1.4.0_all.deb
```

Keep the `./` at the start. It tells `apt` to install a file. `apt` also installs the libraries the application needs.

`apt` may print `Download is performed unsandboxed as root`. This is harmless.

## Run

Open your application menu and search for **GPU Monitor**, or type this in a terminal:

```bash
gpu-monitor
```

## Libraries

### Installed automatically

| Library | Purpose |
|---|---|
| `python3` (3.10 or newer) | Runs the application |
| `python3-pyqt6` | The window and its widgets. It brings the Qt 6 libraries with it |
| `pkexec` | Asks for your password before an update |
| `ca-certificates` | Secure connections to GitHub, for the updates |
| `zenity`, `kdialog` or `x11-utils` | Shows an error if Qt itself has a problem. Most desktops already have one of them |

### Included in the package

| Library | Purpose |
|---|---|
| [`pynvml.py`](app/third_party/README.md) 13.620.70, BSD-3-Clause | NVIDIA's Python module for reading GPU information |

You do not need `python3-pynvml` or anything from `pip`.

### Libraries you may need to install yourself

The package does **not** install the NVIDIA driver. The driver provides `libnvidia-ml.so.1`, which the application needs to read the GPU.

If `nvidia-smi` already works, you have it. Do not install a second driver.

On **Ubuntu**:

```bash
sudo ubuntu-drivers install
sudo reboot
```

On **Debian**, first enable the `contrib`, `non-free` and `non-free-firmware` components in your APT sources, then:

```bash
sudo apt update
sudo apt install linux-headers-amd64 nvidia-driver firmware-misc-nonfree
sudo reboot
```

## Update

From version 1.4.0 on, choose **Check for Updates** in the menu **Updates**.

For older versions, download the newer `.deb` file from the [latest release](https://github.com/aryan68125/naavi_top/releases/latest) and install it over the old one:

```bash
sudo apt install ./gpu-monitor_<new version>_all.deb
```

## If something goes wrong

GPU Monitor shows a window with three parts:

1. What has happened, and what happens next
2. The exact error
3. The possible causes, and what you can do about each of them

**Copy Details** copies all of it, for a bug report. Your home folder appears as `~` in this text, but read it before you send it to somebody.

If Qt or the NVIDIA driver crashes, the same window appears a moment later, with a button that starts GPU Monitor again.

## Logs

GPU Monitor writes one log file per day, for example `2027-01-01_logs.log`:

| How you run it | Folder |
|---|---|
| Installed | `~/.local/state/gpu-monitor/logs` |
| From the source | `app/logs` |

It deletes files that are older than 7 days when it starts, and at midnight. The logs stay on your computer. They contain the names and process IDs of the programs that use your GPU, so read them before you send them to somebody.

## Uninstall

```bash
sudo apt remove gpu-monitor
```

Your logs and settings stay in your home folder. To delete them too:

```bash
rm -r ~/.local/state/gpu-monitor ~/.config/gpu-monitor
```

## Troubleshooting

| What you see | Solution |
|---|---|
| `GPU Monitor can't start` | The possible causes are in the same window. Also check that `nvidia-smi` works |
| `Driver/library version mismatch` from `nvidia-smi` | Restart the computer. The driver was updated while running |
| `Unsupported file ... given on commandline` | Check the file name, and run the command from the folder where you saved the file |
| `gpu-monitor is already the newest version` | You already have this version. Nothing needs to be done |

## For developers

Get the source:

```bash
git clone https://github.com/aryan68125/naavi_top.git
cd naavi_top/app
```

Run the application without installing it:

```bash
sudo apt install python3-pyqt6
sh packaging/gpu-monitor
```

This is the same starter as in the package. It uses `/usr/bin/python3`, because a virtual environment cannot see the system's PyQt6. `/usr/bin/python3 main.py` works too, but then nobody can tell you about a crash of Qt or the driver.

Build the package and install it:

```bash
sh packaging/build_deb.sh
sudo apt install ./build/gpu-monitor_*_all.deb
```

Raise `VERSION` in [`app/version.py`](app/version.py) for every release. Otherwise `apt` treats the new package as already installed, and **Check for Updates** does not find it.

## License

Copyright (C) 2027 Aditya Kumar

GPU Monitor is free software under the [GNU General Public License, version 3 or later](LICENSE).

The included [`pynvml.py`](app/third_party/pynvml.py) is NVIDIA's code, under the BSD-3-Clause license.
