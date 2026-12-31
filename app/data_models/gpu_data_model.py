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


# One program that uses the GPU right now
@dataclass
class GpuProgram():
    name : str
    kind : str             # "Compute", "Graphics" or "Both"
    pid : int
    gpu_percent : int
    vram : int             # in bytes


# What the GPU is doing at one moment. The window asks for a new one every second
@dataclass
class GpuSnapshot():
    gpu_percent : int
    used_vram : int        # in bytes
    free_vram : int        # in bytes
    programs : list[GpuProgram]
