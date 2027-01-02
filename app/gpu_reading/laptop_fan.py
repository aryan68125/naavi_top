# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from pathlib import Path

from log_keeping.call_log import logged, logged_routine, step, warn

SENSOR_FOLDER = Path("/sys/class/hwmon")  # Linux shows the sensors of the computer here, as small files
GPU_FAN_NAMES = ("gpu_fan", "gpu fan", "video fan")  # ASUS, Alienware and Dell


# In a laptop, the fan belongs to the laptop and not to the GPU, so NVIDIA's driver doesn't know it.
# fan2_label contains the name of the fan, and fan2_input its speed
@logged
def find_laptop_fan() -> Path | None:
    for label in sorted(SENSOR_FOLDER.glob("hwmon*/fan*_label")):
        try:
            if label.read_text().strip().lower() in GPU_FAN_NAMES:
                return label.with_name(label.name.replace("_label", "_input"))
        except OSError as e:  # this sensor doesn't answer
            step(f"a sensor doesn't answer: {e}")
            continue
    return None


# In rotations per minute. 0 = the fan stands still, None = no answer
@logged_routine
def read_laptop_fan(speed_file : Path) -> int | None:
    try:
        return int(speed_file.read_text())
    except (OSError, ValueError) as e:
        warn(f"the fan doesn't answer: {e}")
        return None
