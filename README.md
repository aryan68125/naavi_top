# GPU Monitor

A small desktop application for Linux that shows what your NVIDIA GPU is doing, updated every second.

![GPU Monitor showing GPU usage, VRAM usage, history, core tiles and the programs on the GPU](docs_images/gpu_monitor_screenshot.png)

## What it does

| Part of the window | What it shows |
|---|---|
| Top | GPU name, device ID, total VRAM and available VRAM |
| GPU usage | How busy the GPU is, in percent |
| VRAM usage | How much video memory is used, in MiB and percent |
| History | GPU and VRAM usage over the last two minutes |
| Cores in use | An upper limit for the number of busy cores, with one tile per core group |
| Programs on the GPU | Each program's name, type (Compute, Graphics or Both), process ID, GPU usage and VRAM |

The window starts in your desktop's light or dark mode. The button in the top right corner switches between them.

**Limits**

- NVIDIA does not report the usage of single cores. "Cores in use" is calculated from the overall GPU usage, so every tile shows the same value.
- Only the first NVIDIA GPU is shown. AMD and Intel GPUs are not supported.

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

On Ubuntu 24.04 and Debian 12, the window does not follow a light/dark change while it is running. Use the button or restart the application.

## Install

### 1. Check the NVIDIA driver

```bash
nvidia-smi
```

If this prints a table with your GPU, continue. If not, install the NVIDIA driver first (see [Libraries you may need to install yourself](#libraries-you-may-need-to-install-yourself)).

### 2. Download the package

Download the `.deb` file from the [latest release](https://github.com/aryan68125/naavi_top/releases/latest), or run:

```bash
wget https://github.com/aryan68125/naavi_top/releases/download/v1.0.0/gpu-monitor_1.0.0_all.deb
```

### 3. Install

Run this in the folder where the file is. A browser usually saves it in `Downloads`.

```bash
sudo apt install ./gpu-monitor_1.0.0_all.deb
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

### Included in the package

| Library | Purpose |
|---|---|
| [`pynvml.py`](app/third_party/README.md) 12.550.89, BSD-3-Clause | NVIDIA's Python module for reading GPU information |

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

Download the newer `.deb` file from the [latest release](https://github.com/aryan68125/naavi_top/releases/latest) and install it over the old one:

```bash
sudo apt install ./gpu-monitor_<new version>_all.deb
```

## Uninstall

```bash
sudo apt remove gpu-monitor
```

## Troubleshooting

| What you see | Solution |
|---|---|
| `No NVIDIA GPU can be used on this computer` | Check that `nvidia-smi` works. Install the driver if it does not |
| `Driver/library version mismatch` | Restart the computer. The driver was updated while running |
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
/usr/bin/python3 main.py
```

Use `/usr/bin/python3`, because a virtual environment cannot see the system's PyQt6.

Build the package and install it:

```bash
sh packaging/build_deb.sh
sudo apt install ./build/gpu-monitor_*_all.deb
```

Raise `Version` in [`app/packaging/control`](app/packaging/control) for every release. Otherwise `apt` treats the new package as already installed.

## License

Copyright (C) 2027 Aditya Kumar

GPU Monitor is free software under the [GNU General Public License, version 3 or later](LICENSE).

The included [`pynvml.py`](app/third_party/pynvml.py) is NVIDIA's code, under the BSD-3-Clause license.
