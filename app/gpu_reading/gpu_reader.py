# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from pathlib import Path
from time import time

from data_models.gpu_data_model import GpuInfo, GpuProgram, GpuSnapshot
from third_party import pynvml

# The other files use this name, so this is the only file that has to know pynvml
GpuError = pynvml.NVMLError

# NVIDIA builds the cores in groups. Most GPUs have 128 cores in a group, these two generations have 64
CORES_PER_GROUP = {pynvml.NVML_DEVICE_ARCH_VOLTA: 64, pynvml.NVML_DEVICE_ARCH_TURING: 64}


# This class asks the NVIDIA driver what the GPU is doing
class GpuReader():
    def __init__(self):
        pynvml.nvmlInit()
        self.gpu = pynvml.nvmlDeviceGetHandleByIndex(0)  # 0 = the first GPU

    # Not every GPU can answer every question. If it can't, we go on with the other value
    def ask(self, question, *details, otherwise):
        try:
            return question(self.gpu, *details)
        except GpuError:
            return otherwise

    def read_info(self) -> GpuInfo:
        # one number for both: the model is in front (28E0), the maker is at the end (10DE = NVIDIA)
        model, maker = divmod(pynvml.nvmlDeviceGetPciInfo(self.gpu).pciDeviceId, 0x10000)
        generation = self.ask(pynvml.nvmlDeviceGetArchitecture, otherwise=None)
        return GpuInfo(
            name=pynvml.nvmlDeviceGetName(self.gpu),
            device_id=f"{maker:04X}:{model:04X}",
            total_vram=pynvml.nvmlDeviceGetMemoryInfo(self.gpu).total,
            total_cores=self.ask(pynvml.nvmlDeviceGetNumGpuCores, otherwise=0),
            cores_per_group=CORES_PER_GROUP.get(generation, 128),
        )

    def read_snapshot(self) -> GpuSnapshot:
        # version 2 counts like nvidia-smi: the part that the driver keeps for itself is not "used"
        memory = pynvml.nvmlDeviceGetMemoryInfo(self.gpu, version=pynvml.nvmlMemory_v2)
        return GpuSnapshot(
            gpu_percent=pynvml.nvmlDeviceGetUtilizationRates(self.gpu).gpu,
            used_vram=memory.used,
            free_vram=memory.free,
            programs=self.read_programs(),
        )

    # The program with the most VRAM comes first
    def read_programs(self) -> list[GpuProgram]:
        compute = self.ask(pynvml.nvmlDeviceGetComputeRunningProcesses, otherwise=[])
        graphics = self.ask(pynvml.nvmlDeviceGetGraphicsRunningProcesses, otherwise=[])
        gpu_percent = self.read_gpu_percent_per_program()

        programs = {}
        for kind, processes in (("Compute", compute), ("Graphics", graphics)):
            for process in processes:
                if process.pid in programs:  # it was already in the first list
                    programs[process.pid].kind = "Both"
                    continue
                programs[process.pid] = GpuProgram(
                    name=self.program_name(process.pid),
                    kind=kind,
                    pid=process.pid,
                    gpu_percent=gpu_percent.get(process.pid, 0),
                    vram=process.usedGpuMemory or 0,  # None = the driver could not tell us
                )
        return sorted(programs.values(), key=lambda program: program.vram, reverse=True)

    # {pid: percent} for the programs that used the GPU in the last second
    def read_gpu_percent_per_program(self) -> dict[int, int]:
        one_second_ago = int((time() - 1) * 1_000_000)  # the driver counts in microseconds
        samples = self.ask(pynvml.nvmlDeviceGetProcessUtilization, one_second_ago, otherwise=[])
        return {sample.pid: sample.smUtil for sample in samples}

    # "python3 main.py" says more than "python3", so the first argument is shown too
    def program_name(self, pid : int) -> str:
        try:
            # Linux keeps the command of every running program in this file, with a zero byte between the words
            words = Path(f"/proc/{pid}/cmdline").read_text(errors="replace").split("\0")
        except OSError:  # the program has ended in the meantime
            return "unknown"
        name = Path(words[0].split(" ")[0]).name
        if len(words) > 1 and words[1] and not words[1].startswith("-"):
            name += f" {Path(words[1]).name}"
        return name or "unknown"
