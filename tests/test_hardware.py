"""Hardware scanning tests. Never fake; never crash on missing sensors."""
from __future__ import annotations

import unittest

from src.hardware.hardware import HardwareSnapshot, scan, scan_cpu, scan_gpus, scan_ram, scan_storage, scan_system


class TestHardware(unittest.TestCase):
    def test_scan_returns_snapshot_never_raises(self) -> None:
        snap = scan()
        self.assertIsInstance(snap, HardwareSnapshot)
        self.assertTrue(snap.timestamp)
        # Unknown remains None, not faked.
        self.assertTrue(snap.cpu.name is None or isinstance(snap.cpu.name, str))
        self.assertTrue(snap.ram.total_bytes is None or isinstance(snap.ram.total_bytes, int))

    def test_cpu_safe(self) -> None:
        cpu = scan_cpu()
        self.assertTrue(cpu.name is None or isinstance(cpu.name, str))
        self.assertTrue(cpu.cores is None or isinstance(cpu.cores, int))
        self.assertTrue(cpu.threads is None or isinstance(cpu.threads, int))
        self.assertTrue(cpu.usage_percent is None or isinstance(cpu.usage_percent, float))

    def test_ram_safe(self) -> None:
        ram = scan_ram()
        self.assertTrue(ram.total_bytes is None or isinstance(ram.total_bytes, int))
        self.assertTrue(ram.available_bytes is None or isinstance(ram.available_bytes, int))

    def test_gpu_missing_is_empty_not_crash(self) -> None:
        gpus = scan_gpus()
        self.assertIsInstance(gpus, list)
        for g in gpus:
            self.assertTrue(g.name is None or isinstance(g.name, str))
            self.assertTrue(g.dedicated_vram_bytes is None or isinstance(g.dedicated_vram_bytes, int))

    def test_storage_safe(self) -> None:
        vols = scan_storage()
        self.assertIsInstance(vols, list)
        for v in vols:
            self.assertTrue(v.total_bytes is None or isinstance(v.total_bytes, int))
            self.assertTrue(v.free_bytes is None or isinstance(v.free_bytes, int))

    def test_system_safe(self) -> None:
        s = scan_system()
        self.assertTrue(s.os_name is None or isinstance(s.os_name, str))
        self.assertTrue(s.architecture is None or isinstance(s.architecture, str))


if __name__ == "__main__":
    unittest.main()
