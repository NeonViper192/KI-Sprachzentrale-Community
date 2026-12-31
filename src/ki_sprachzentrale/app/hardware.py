"""Read-only Windows hardware report for manual Whisper configuration."""

import ctypes
import os
import platform
import shutil
from dataclasses import dataclass
from pathlib import Path

_MIB = 1024**2
_GIB = 1024**3


class _MemoryStatus(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_uint32),
        ("load", ctypes.c_uint32),
        ("total_physical", ctypes.c_uint64),
        ("available_physical", ctypes.c_uint64),
        ("total_page_file", ctypes.c_uint64),
        ("available_page_file", ctypes.c_uint64),
        ("total_virtual", ctypes.c_uint64),
        ("available_virtual", ctypes.c_uint64),
        ("available_extended_virtual", ctypes.c_uint64),
    ]


@dataclass(frozen=True)
class Hardware:
    cpu: tuple[str, ...] = ()
    gpu: tuple[str, ...] = ()
    ram_bytes: int = 0
    free_bytes: int | None = None
    microphones: tuple[str, ...] = ()
    logical_cpus: int = 0
    architecture: str = ""


def _windows_cpu_name() -> str:
    import winreg

    try:
        key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
            name, _ = winreg.QueryValueEx(handle, "ProcessorNameString")
    except OSError:
        return os.environ.get("PROCESSOR_IDENTIFIER", "")
    return name if isinstance(name, str) else ""


def _windows_display_adapters() -> list[str]:
    try:
        import win32api
    except ImportError:
        return []

    enumerate_devices = getattr(win32api, "EnumDisplayDevices", None)
    if enumerate_devices is None:
        return []
    adapters = []
    for index in range(32):
        try:
            adapter = enumerate_devices(None, index, 0)
        except win32api.error:
            break
        if adapter.DeviceString and adapter.DeviceString not in adapters:
            adapters.append(adapter.DeviceString)
    return adapters


def _windows_hardware() -> dict:
    if os.name != "nt":
        return {}
    memory = _MemoryStatus()
    memory.length = ctypes.sizeof(memory)
    available = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    return {
        "cpu": _windows_cpu_name(),
        "gpu": _windows_display_adapters(),
        "ram_bytes": memory.total_physical if available else 0,
    }


def _microphones() -> tuple[str, ...]:
    try:
        import sounddevice

        devices = sounddevice.query_devices()
    except (ImportError, OSError):
        return ()
    except sounddevice.PortAudioError:
        return ()

    return tuple(
        dict.fromkeys(str(device["name"]) for device in devices if device["max_input_channels"] > 0)
    )


def _names(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return ()
    return tuple(name.strip() for name in value if isinstance(name, str) and name.strip())


def detect_hardware(profile_dir: Path, *, include_microphones: bool = True) -> Hardware:
    info = _windows_hardware()
    ram = info.get("ram_bytes")
    try:
        # disk_usage needs an existing path. Do not create the profile for a report.
        volume = next(path for path in (profile_dir, *profile_dir.parents) if path.is_dir())
        free = shutil.disk_usage(volume).free
    except (OSError, StopIteration):
        free = None
    return Hardware(
        cpu=_names(info.get("cpu")),
        gpu=_names(info.get("gpu")),
        ram_bytes=ram if type(ram) is int and ram > 0 else 0,
        free_bytes=free,
        microphones=_microphones() if include_microphones else (),
        logical_cpus=os.cpu_count() or 0,
        architecture=platform.machine(),
    )


def recommend_model(hardware: Hardware) -> str | None:
    """Conservative multilingual CPU starting point. Unknown disk size permits the smaller candidate."""
    if hardware.free_bytes is None:
        return "ggml-base.bin"
    if hardware.free_bytes < 512 * _MIB:
        return None
    if (hardware.ram_bytes >= 8 * _GIB and hardware.free_bytes >= _GIB
            and (not hardware.logical_cpus or hardware.logical_cpus >= 4)):
        return "ggml-small.bin"
    return "ggml-base.bin"


def format_hardware(hardware: Hardware) -> str:
    model = recommend_model(hardware)
    lines = [
        "CPU: " + (", ".join(hardware.cpu) or "unbekannt"),
        "GPU: " + (", ".join(hardware.gpu) or "unbekannt"),
        "RAM: " + (f"{hardware.ram_bytes / _GIB:.1f} GiB" if hardware.ram_bytes else "unbekannt"),
        "Frei: " + (f"{hardware.free_bytes / _GIB:.1f} GiB" if hardware.free_bytes is not None else "unbekannt"),
        "Mikrofone: " + (", ".join(hardware.microphones) or "keine erkannt"),
        "CPU-Startmodell: " + (model or "zu wenig freier Speicher"),
    ]
    if any("nvidia" in name.lower() for name in hardware.gpu):
        lines.append("NVIDIA erkannt. CUDA erst nach einem erfolgreichen Whisper-Test verwenden.")
    return "\n".join(lines)

