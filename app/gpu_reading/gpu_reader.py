# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 Aditya Kumar

from pathlib import Path
from time import time

from data_models.gpu_data_model import GpuInfo, GpuProgram, GpuSensors, GpuSnapshot
from gpu_reading.laptop_fan import find_laptop_fan, read_laptop_fan
from log_keeping.call_log import logged, logged_routine, step
from third_party import pynvml

# The other files use this name, so this is the only file that has to know pynvml
GpuError = pynvml.NVMLError

# NVIDIA builds the cores in groups. Most GPUs have 128 cores in a group, these two generations have 64
CORES_PER_GROUP = {pynvml.NVML_DEVICE_ARCH_VOLTA: 64, pynvml.NVML_DEVICE_ARCH_TURING: 64}

# Why the GPU can be slower than it wants to be. The driver has more reasons, but those are normal: for example
# "nothing to do", or "Reliability", which is also active when a cool GPU simply runs at full speed
THROTTLE_REASONS = {
    pynvml.nvmlClocksThrottleReasonSwPowerCap: "power limit",
    pynvml.nvmlClocksThrottleReasonHwSlowdown: "hardware protection",
    pynvml.nvmlClocksThrottleReasonSwThermalSlowdown: "temperature",
    pynvml.nvmlClocksThrottleReasonHwThermalSlowdown: "temperature",
    pynvml.nvmlClocksThrottleReasonHwPowerBrakeSlowdown: "power supply",
    pynvml.nvmlClocksThrottleReasonBoardLimit: "board limit",
}


# This class asks the NVIDIA driver what the GPU is doing
class GpuReader():
    @logged
    def __init__(self):
        pynvml.nvmlInit()
        self.gpu = pynvml.nvmlDeviceGetHandleByIndex(0)  # 0 = the first GPU
        # Desktop: the graphics card has its own fans, and NVIDIA's driver knows them.
        # Laptop: the card has no fans, because the fan belongs to the laptop. So we look for it in Linux
        card_has_fans = self.ask(pynvml.nvmlDeviceGetNumFans, otherwise=0) > 0
        self.laptop_fan = None if card_has_fans else find_laptop_fan()
        step(f"the fan belongs to the {'card' if card_has_fans else 'laptop'}")

    # Not every GPU can answer every question. If it can't, we go on with the other value
    @logged_routine
    def ask(self, question, *details, otherwise):
        step(question.__name__)
        try:
            return question(self.gpu, *details)
        except GpuError as e:
            step(f"{question.__name__} has no answer: {e}")
            return otherwise

    # NVIDIA replaces some functions by new ones. Old drivers only know the old one, future drivers only the new one
    @logged_routine
    def ask_new_or_old(self, new_question, old_question, *details):
        answer = self.ask(new_question, *details, otherwise=None)
        return self.ask(old_question, *details, otherwise=None) if answer is None else answer

    @logged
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
            max_gpu_clock=self.ask(pynvml.nvmlDeviceGetMaxClockInfo, pynvml.NVML_CLOCK_GRAPHICS, otherwise=0),
            max_vram_clock=self.ask(pynvml.nvmlDeviceGetMaxClockInfo, pynvml.NVML_CLOCK_MEM, otherwise=0),
        )

    @logged_routine
    def read_snapshot(self) -> GpuSnapshot:
        # version 2 counts like nvidia-smi: the part that the driver keeps for itself is not "used"
        memory = pynvml.nvmlDeviceGetMemoryInfo(self.gpu, version=pynvml.nvmlMemory_v2)
        return GpuSnapshot(
            gpu_percent=pynvml.nvmlDeviceGetUtilizationRates(self.gpu).gpu,
            used_vram=memory.used,
            free_vram=memory.free,
            programs=self.read_programs(),
            sensors=self.read_sensors(),
        )

    @logged_routine
    def read_sensors(self) -> GpuSensors:
        fan_rpm, fan_percent = self.read_fan()
        return GpuSensors(
            gpu_temperature=self.ask_new_or_old(pynvml.nvmlDeviceGetTemperatureV, pynvml.nvmlDeviceGetTemperature,
                                                pynvml.NVML_TEMPERATURE_GPU),
            gpu_clock=self.ask(pynvml.nvmlDeviceGetClockInfo, pynvml.NVML_CLOCK_GRAPHICS, otherwise=None),
            vram_clock=self.ask(pynvml.nvmlDeviceGetClockInfo, pynvml.NVML_CLOCK_MEM, otherwise=None),
            power=self.read_watts(pynvml.nvmlDeviceGetPowerUsage),
            power_limit=self.read_watts(pynvml.nvmlDeviceGetEnforcedPowerLimit),
            fan_rpm=fan_rpm,
            fan_percent=fan_percent,
            throttling=self.read_throttling(),
        )

    # The driver counts in milliwatts
    @logged_routine
    def read_watts(self, question) -> float | None:
        milliwatts = self.ask(question, otherwise=None)
        return None if milliwatts is None else milliwatts / 1000

    # (rotations per minute, percent)
    @logged_routine
    def read_fan(self) -> tuple[int | None, int | None]:
        if self.laptop_fan:  # no percentage, because nobody tells us the highest speed of this fan
            return read_laptop_fan(self.laptop_fan), None
        return (self.ask(pynvml.nvmlDeviceGetFanSpeedRPM, otherwise=None),
                self.ask(pynvml.nvmlDeviceGetFanSpeed, otherwise=None))

    # The driver packs all reasons into one number, every bit is one reason
    @logged_routine
    def read_throttling(self) -> list[str] | None:
        bits = self.ask_new_or_old(pynvml.nvmlDeviceGetCurrentClocksEventReasons,
                                   pynvml.nvmlDeviceGetCurrentClocksThrottleReasons)
        if bits is None:
            return None
        reasons = [text for bit, text in THROTTLE_REASONS.items() if bits & bit]
        return list(dict.fromkeys(reasons))  # "temperature" can be in the list twice, once is enough

    # The program with the most VRAM comes first
    @logged_routine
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
    @logged_routine
    def read_gpu_percent_per_program(self) -> dict[int, int]:
        one_second_ago = int((time() - 1) * 1_000_000)  # the driver counts in microseconds
        samples = self.ask(pynvml.nvmlDeviceGetProcessUtilization, one_second_ago, otherwise=[])
        return {sample.pid: sample.smUtil for sample in samples}

    # "python3 main.py" says more than "python3", so the first argument is shown too
    @logged_routine
    def program_name(self, pid : int) -> str:
        try:
            # Linux keeps the command of every running program in this file, with a zero byte between the words
            words = Path(f"/proc/{pid}/cmdline").read_text(errors="replace").split("\0")
        except OSError:  # the program has ended in the meantime
            step("a program has already ended")
            return "unknown"
        name = Path(words[0].split(" ")[0]).name
        if len(words) > 1 and words[1] and not words[1].startswith("-"):
            name += f" {Path(words[1]).name}"
        return name or "unknown"
