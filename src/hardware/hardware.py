"""Real, read-only Windows hardware detection.

No hardware values are invented. Unknown/unsupported sensors become None ->
UI renders "Unavailable". No sensor failure crashes the app. No commands modify
or delete user data. Windows CIM/WMI + psutil + optional NVIDIA NVML are used.
"""
from __future__ import annotations

import os
import platform
import shutil
import sys
import time
from dataclasses import dataclass, field
from typing import Any

try:
    import psutil
except Exception:  # pragma: no cover - psutil is a required dependency but be safe
    psutil = None  # type: ignore[assignment]

# Optional NVIDIA library. App works without it and on non-NVIDIA GPUs.
try:
    import pynvml  # type: ignore
except Exception:
    pynvml = None  # type: ignore[assignment]

# Optional WMI package. App works with psutil-only fallbacks.
try:
    import wmi  # type: ignore
except Exception:
    wmi = None  # type: ignore[assignment]

try:
    import pythoncom  # type: ignore
except Exception:
    pythoncom = None  # type: ignore[assignment]

UNAVAILABLE = None


@dataclass
class CPUInfo:
    name: str | None = None
    manufacturer: str | None = None
    cores: int | None = None
    threads: int | None = None
    usage_percent: float | None = None
    frequency_mhz: float | None = None
    max_frequency_mhz: float | None = None
    architecture: str | None = None


@dataclass
class RAMInfo:
    total_bytes: int | None = None
    used_bytes: int | None = None
    available_bytes: int | None = None
    usage_percent: float | None = None


@dataclass
class GPUInfo:
    name: str | None = None
    manufacturer: str | None = None
    dedicated_vram_bytes: int | None = None
    shared_memory_bytes: int | None = None
    usage_percent: float | None = None
    memory_used_bytes: int | None = None
    memory_total_bytes: int | None = None
    driver_version: str | None = None
    video_processor: str | None = None
    source: str | None = None


@dataclass
class StorageInfo:
    device: str | None = None
    mountpoint: str | None = None
    fstype: str | None = None
    label: str | None = None
    total_bytes: int | None = None
    used_bytes: int | None = None
    free_bytes: int | None = None
    usage_percent: float | None = None
    is_system: bool = False


@dataclass
class SystemInfo:
    os_name: str | None = None
    os_version: str | None = None
    os_build: str | None = None
    architecture: str | None = None
    hostname: str | None = None
    system_manufacturer: str | None = None
    system_model: str | None = None
    platform_name: str | None = None


@dataclass
class HardwareSnapshot:
    cpu: CPUInfo = field(default_factory=CPUInfo)
    ram: RAMInfo = field(default_factory=RAMInfo)
    gpus: list[GPUInfo] = field(default_factory=list)
    storage: list[StorageInfo] = field(default_factory=list)
    system: SystemInfo = field(default_factory=SystemInfo)
    warnings: list[str] = field(default_factory=list)
    timestamp: str = ""

    def primary_gpu(self) -> GPUInfo | None:
        return self.gpus[0] if self.gpus else None

    def primary_storage(self) -> StorageInfo | None:
        for vol in self.storage:
            if vol.is_system:
                return vol
        return self.storage[0] if self.storage else None


def _to_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        if isinstance(value, bool):
            return int(value)
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num != num or num == float("inf") or num == float("-inf"):
        return None
    return num


def _to_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _get(obj: Any, name: str, default: Any = None) -> Any:
    try:
        value = getattr(obj, name, default)
        return value if value is not None else default
    except Exception:
        return default


def _wmi_query(cls: str) -> list[Any]:
    """Read-only WMI query. Returns [] on any failure. Never raises."""
    if wmi is None or not sys.platform.startswith("win"):
        return []
    initialized = False
    try:
        if pythoncom is not None:
            try:
                pythoncom.CoInitialize()
                initialized = True
            except Exception:
                initialized = False
        conn = wmi.WMI()
        method = getattr(conn, cls, None)
        if method is None:
            return []
        result = method()
        return list(result) if result is not None else []
    except Exception:
        return []
    finally:
        # NOTE: pythoncom.CoUninitialize can emit "Win32 exception occurred
        # releasing IUnknown" on some Windows builds after short WMI queries.
        # Skipping it is safe here; process/COM lifetime is managed by PySide6.
        pass


def scan_cpu() -> CPUInfo:
    info = CPUInfo()
    procs = _wmi_query("Win32_Processor")

    proc = procs[0] if procs else None
    if proc is not None:
        info.name = _to_str(_get(proc, "Name")) or _to_str(platform.processor())
        info.manufacturer = _to_str(_get(proc, "Manufacturer"))
        info.architecture = _cpu_arch(
            _to_str(_get(proc, "Architecture")),
            _to_str(_get(proc, "AddressWidth")),
            platform.machine(),
        )

        cores_sum = 0
        threads_sum = 0
        cores_known = False
        threads_known = False
        max_mhz = _to_float(_get(proc, "MaxClockSpeed"))
        cur_mhz = _to_float(_get(proc, "CurrentClockSpeed"))
        load = _to_float(_get(proc, "LoadPercentage"))

        for p in procs:
            c = _to_int(_get(p, "NumberOfCores"))
            t = _to_int(_get(p, "NumberOfLogicalProcessors"))
            if c is not None:
                cores_sum += c
                cores_known = True
            if t is not None:
                threads_sum += t
                threads_known = True
            pm = _to_float(_get(p, "MaxClockSpeed"))
            if pm is not None and (max_mhz is None or pm > max_mhz):
                max_mhz = pm
            pc = _to_float(_get(p, "CurrentClockSpeed"))
            if pc is not None and cur_mhz is None:
                cur_mhz = pc
            pl = _to_float(_get(p, "LoadPercentage"))
            if pl is not None and load is None:
                load = pl

        if cores_known:
            info.cores = cores_sum
        if threads_known:
            info.threads = threads_sum
        info.max_frequency_mhz = max_mhz
        info.frequency_mhz = cur_mhz
        info.usage_percent = load

    # Fallbacks that are real, not faked.
    if info.name is None:
        info.name = _to_str(platform.processor()) or _to_str(os.environ.get("PROCESSOR_IDENTIFIER"))
    if info.manufacturer is None:
        pid = os.environ.get("PROCESSOR_IDENTIFIER", "")
        if "GenuineIntel" in pid:
            info.manufacturer = "GenuineIntel"
        elif "AuthenticAMD" in pid:
            info.manufacturer = "AuthenticAMD"
    if info.architecture is None:
        info.architecture = _cpu_arch(None, None, platform.machine())

    if psutil is not None:
        try:
            if info.cores is None:
                info.cores = psutil.cpu_count(logical=False)
            if info.threads is None:
                info.threads = psutil.cpu_count(logical=True)
        except Exception:
            pass
        try:
            usage = psutil.cpu_percent(interval=None)
            if info.usage_percent is None:
                info.usage_percent = _to_float(usage)
        except Exception:
            pass
        try:
            freq = psutil.cpu_freq()
            if freq is not None:
                if info.frequency_mhz is None:
                    info.frequency_mhz = _to_float(getattr(freq, "current", None))
                if info.max_frequency_mhz is None:
                    info.max_frequency_mhz = _to_float(getattr(freq, "max", None))
        except Exception:
            pass

    return info


def _cpu_arch(arch: str | None, address_width: str | None, machine: str | None) -> str | None:
    # WMI Architecture enum: 0=x86, 5=ARM, 6=Itanium, 9=x64. Keep real source value too.
    if address_width in ("64", "64-bit"):
        return "x64"
    if address_width in ("32", "32-bit"):
        return "x86"
    m = (machine or "").lower()
    if m in ("amd64", "x86_64", "x64"):
        return "x64"
    if m in ("x86", "i386", "i686"):
        return "x86"
    if m in ("arm64", "aarch64"):
        return "ARM64"
    if arch in ("9",):
        return "x64"
    if arch in ("0",):
        return "x86"
    if arch in ("5",):
        return "ARM"
    if arch in ("6",):
        return "Itanium"
    return _to_str(machine) or _to_str(arch)


def scan_ram() -> RAMInfo:
    info = RAMInfo()
    if psutil is not None:
        try:
            vm = psutil.virtual_memory()
            info.total_bytes = _to_int(getattr(vm, "total", None))
            info.used_bytes = _to_int(getattr(vm, "used", None))
            info.available_bytes = _to_int(getattr(vm, "available", None))
            info.usage_percent = _to_float(getattr(vm, "percent", None))
            return info
        except Exception:
            pass

    # WMI fallback in KB.
    os_items = _wmi_query("Win32_OperatingSystem")
    if os_items:
        os_obj = os_items[0]
        total_kb = _to_int(_get(os_obj, "TotalVisibleMemorySize"))
        free_kb = _to_int(_get(os_obj, "FreePhysicalMemory"))
        if total_kb is not None:
            info.total_bytes = total_kb * 1024
        if free_kb is not None:
            info.available_bytes = free_kb * 1024
        if info.total_bytes is not None and info.available_bytes is not None:
            info.used_bytes = info.total_bytes - info.available_bytes
            info.usage_percent = (
                info.used_bytes / info.total_bytes * 100.0 if info.total_bytes else None
            )
    return info


def scan_gpus() -> list[GPUInfo]:
    gpus: list[GPUInfo] = []

    # NVIDIA NVML (optional, read-only). Works only on NVIDIA; absent -> skip.
    nvidia = _scan_nvidia_nvml()

    # Windows CIM Win32_VideoController. Works on Intel/AMD/NVIDIA; missing -> [].
    controllers = _wmi_query("Win32_VideoController")

    if controllers:
        for c in controllers:
            name = _to_str(_get(c, "Name"))
            vendor = _to_str(_get(c, "AdapterCompatibility")) or _to_str(_get(c, "VideoProcessor"))
            adapter_ram = _to_int(_get(c, "AdapterRAM"))
            if adapter_ram is not None and adapter_ram < 0:
                adapter_ram = None
            shared = _to_int(_get(c, "SharedSystemMemory"))
            g = GPUInfo(
                name=name,
                manufacturer=vendor,
                dedicated_vram_bytes=adapter_ram if adapter_ram and adapter_ram > 0 else None,
                shared_memory_bytes=shared if shared and shared > 0 else None,
                driver_version=_to_str(_get(c, "DriverVersion")),
                video_processor=_to_str(_get(c, "VideoProcessor")),
                source="Windows CIM Win32_VideoController",
            )
            # Merge NVIDIA NVML data if names match.
            match = _match_nvidia(nvidia, name)
            if match is not None:
                if match.dedicated_vram_bytes is not None:
                    g.dedicated_vram_bytes = match.dedicated_vram_bytes
                if match.memory_total_bytes is not None:
                    g.memory_total_bytes = match.memory_total_bytes
                if match.memory_used_bytes is not None:
                    g.memory_used_bytes = match.memory_used_bytes
                if match.usage_percent is not None:
                    g.usage_percent = match.usage_percent
                if match.manufacturer:
                    g.manufacturer = match.manufacturer
                g.source = "Windows CIM + NVIDIA NVML"
            gpus.append(g)

    # If CIM found nothing but NVIDIA NVML did, use NVML entries (real).
    if not gpus and nvidia:
        gpus.extend(nvidia)

    return gpus


def _match_nvidia(nvidia: list[GPUInfo], name: str | None) -> GPUInfo | None:
    if not nvidia:
        return None
    if name is None:
        return nvidia[0] if len(nvidia) == 1 else None
    lname = name.lower()
    for n in nvidia:
        if n.name and (n.name.lower() in lname or lname in n.name.lower()):
            return n
    # Single NVIDIA GPU -> merge anyway.
    return nvidia[0] if len(nvidia) == 1 else None


def _scan_nvidia_nvml() -> list[GPUInfo]:
    if pynvml is None or not sys.platform.startswith("win"):
        return []
    nv = pynvml
    started = False
    results: list[GPUInfo] = []
    try:
        nv.nvmlInit()
        started = True
        count = int(nv.nvmlDeviceGetCount())
        for i in range(count):
            try:
                handle = nv.nvmlDeviceGetHandleByIndex(i)
                name = _to_str(nv.nvmlDeviceGetName(handle))
                mem_total = mem_used = None
                try:
                    mem = nv.nvmlDeviceGetMemoryInfo(handle)
                    mem_total = _to_int(getattr(mem, "total", None))
                    mem_used = _to_int(getattr(mem, "used", None))
                except Exception:
                    pass
                usage = None
                try:
                    util = nv.nvmlDeviceGetUtilizationRates(handle)
                    usage = _to_float(getattr(util, "gpu", None))
                except Exception:
                    pass
                results.append(
                    GPUInfo(
                        name=name,
                        manufacturer="NVIDIA",
                        dedicated_vram_bytes=mem_total,
                        memory_total_bytes=mem_total,
                        memory_used_bytes=mem_used,
                        usage_percent=usage,
                        source="NVIDIA NVML",
                    )
                )
            except Exception:
                continue
    except Exception:
        return []
    finally:
        if started:
            try:
                nv.nvmlShutdown()
            except Exception:
                pass
    return results


def scan_storage() -> list[StorageInfo]:
    volumes: list[StorageInfo] = []
    system_drive = os.environ.get("SystemDrive", "C:").upper()
    system_root = system_drive + "\\"

    partitions: list[Any] = []
    if psutil is not None:
        try:
            partitions = list(psutil.disk_partitions(all=False))
        except Exception:
            partitions = []

    if not partitions:
        # Windows fallback: at least system drive.
        partitions = [_FallbackPartition(device=system_root, mountpoint=system_root, fstype="")]

    seen: set[str] = set()
    for p in partitions:
        device = _to_str(getattr(p, "device", None)) or system_root
        mountpoint = _to_str(getattr(p, "mountpoint", None)) or device
        key = os.path.normcase(os.path.abspath(mountpoint))
        if key in seen:
            continue
        seen.add(key)

        fstype = _to_str(getattr(p, "fstype", None))
        total = used = free = None
        percent = None
        try:
            usage = psutil.disk_usage(mountpoint) if psutil is not None else shutil.disk_usage(mountpoint)
            total = _to_int(getattr(usage, "total", None))
            used = _to_int(getattr(usage, "used", None))
            free = _to_int(getattr(usage, "free", None))
            percent = _to_float(getattr(usage, "percent", None))
            if percent is None and total:
                percent = used / total * 100.0 if used is not None else None
        except Exception:
            # Fallback shutil.
            try:
                usage = shutil.disk_usage(mountpoint)
                total = usage.total
                used = usage.used
                free = usage.free
                percent = (used / total * 100.0) if total else None
            except Exception:
                pass

        is_system = os.path.normcase(os.path.abspath(mountpoint)).startswith(
            os.path.normcase(system_root)
        ) or os.path.normcase(os.path.abspath(device)).startswith(os.path.normcase(system_drive))

        volumes.append(
            StorageInfo(
                device=device,
                mountpoint=mountpoint,
                fstype=fstype,
                label=_to_str(getattr(p, "opts", None)),
                total_bytes=total,
                used_bytes=used,
                free_bytes=free,
                usage_percent=percent,
                is_system=is_system,
            )
        )

    return volumes


class _FallbackPartition:
    def __init__(self, device: str, mountpoint: str, fstype: str) -> None:
        self.device = device
        self.mountpoint = mountpoint
        self.fstype = fstype
        self.opts = ""


def scan_system() -> SystemInfo:
    info = SystemInfo(
        os_name=platform.system() or None,
        os_version=platform.version() or None,
        architecture=_cpu_arch(None, None, platform.machine()),
        hostname=platform.node() or os.environ.get("COMPUTERNAME"),
        platform_name=sys.platform,
    )

    os_items = _wmi_query("Win32_OperatingSystem")
    if os_items:
        o = os_items[0]
        info.os_name = _to_str(_get(o, "Caption")) or info.os_name
        info.os_version = _to_str(_get(o, "Version")) or info.os_version
        info.os_build = _to_str(_get(o, "BuildNumber"))
        info.architecture = _to_str(_get(o, "OSArchitecture")) or info.architecture

    cs_items = _wmi_query("Win32_ComputerSystem")
    if cs_items:
        c = cs_items[0]
        info.system_manufacturer = _to_str(_get(c, "Manufacturer"))
        info.system_model = _to_str(_get(c, "Model"))
        info.hostname = _to_str(_get(c, "Name")) or info.hostname

    if info.os_name is None and sys.platform.startswith("win"):
        info.os_name = "Windows"

    return info


def scan() -> HardwareSnapshot:
    """Run a full read-only scan. Never raises."""
    snap = HardwareSnapshot(timestamp=time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        snap.cpu = scan_cpu()
    except Exception as e:
        snap.warnings.append(f"CPU scan failed safely: {e}")
    try:
        snap.ram = scan_ram()
    except Exception as e:
        snap.warnings.append(f"RAM scan failed safely: {e}")
    try:
        snap.gpus = scan_gpus()
        if not snap.gpus:
            snap.warnings.append("No GPU detected; GPU fields shown as Unavailable.")
    except Exception as e:
        snap.warnings.append(f"GPU scan failed safely: {e}")
    try:
        snap.storage = scan_storage()
    except Exception as e:
        snap.warnings.append(f"Storage scan failed safely: {e}")
    try:
        snap.system = scan_system()
    except Exception as e:
        snap.warnings.append(f"System scan failed safely: {e}")
    return snap
