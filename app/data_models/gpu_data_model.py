# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from dataclasses import dataclass


# Facts about the GPU that never change. They are read once, at the start
@dataclass
class GpuInfo():
    name : str
    device_id : str
    total_vram : int       # in bytes
    total_cores : int      # 0 = the driver could not tell us
    cores_per_group : int
    max_gpu_clock : int    # in MHz, 0 = the driver could not tell us
    max_vram_clock : int   # in MHz, 0 = the driver could not tell us


# One program that uses the GPU right now
@dataclass
class GpuProgram():
    name : str
    kind : str             # "Compute", "Graphics" or "Both"
    pid : int
    gpu_percent : int
    vram : int             # in bytes


# The measurements of the sensors at one moment. None = this GPU or this driver can't tell us
@dataclass
class GpuSensors():
    gpu_temperature : int | None    # in degrees Celsius
    gpu_clock : int | None          # in MHz
    vram_clock : int | None         # in MHz
    power : float | None            # in watts
    power_limit : float | None      # in watts
    fan_rpm : int | None            # rotations per minute, 0 = the fan stands still
    fan_percent : int | None        # only the fan of a desktop card has a percentage
    throttling : list[str] | None   # the reasons, an empty list = no throttling


# What the GPU is doing at one moment. The window asks for a new one every second
@dataclass
class GpuSnapshot():
    gpu_percent : int
    used_vram : int        # in bytes
    free_vram : int        # in bytes
    programs : list[GpuProgram]
    sensors : GpuSensors
