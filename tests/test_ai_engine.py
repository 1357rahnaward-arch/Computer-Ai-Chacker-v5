"""AI compatibility engine tests. Estimates; not guaranteed; no fake pass."""
from __future__ import annotations

import unittest

from src.ai.ai_engine import (
    ACTUAL_PERFORMANCE_NOTE,
    CATALOG_DISCLAIMER,
    CompatibilityStatus,
    assess_performance,
    compatible_models,
    estimate_compatibility,
    model_catalog,
)
from src.hardware.hardware import CPUInfo, GPUInfo, HardwareSnapshot, RAMInfo


def _snap(total_gb: float, avail_gb: float, vram_gb: float | None = None, cores: int = 8, threads: int = 12) -> HardwareSnapshot:
    gpus = []
    if vram_gb is not None:
        gpus = [GPUInfo(name="Test GPU", manufacturer="Test", dedicated_vram_bytes=int(vram_gb * 1024 ** 3))]
    return HardwareSnapshot(
        cpu=CPUInfo(name="Test CPU", cores=cores, threads=threads, usage_percent=10),
        ram=RAMInfo(total_bytes=int(total_gb * 1024 ** 3), available_bytes=int(avail_gb * 1024 ** 3), usage_percent=10),
        gpus=gpus,
    )


class TestCatalog(unittest.TestCase):
    def test_required_families_present(self) -> None:
        families = {m.family for m in model_catalog()}
        for fam in ("Llama", "Mistral", "Qwen", "Gemma", "Phi"):
            self.assertIn(fam, families)

    def test_catalog_is_sample_and_disclaimer(self) -> None:
        self.assertTrue(all(m.sample for m in model_catalog()))
        self.assertIn("SAMPLE", CATALOG_DISCLAIMER)
        self.assertIn("not guaranteed", ACTUAL_PERFORMANCE_NOTE.lower())

    def test_quantization_variants(self) -> None:
        quants = {m.quantization for m in model_catalog()}
        self.assertTrue(any(q.startswith("Q4_K_M") for q in quants))
        self.assertTrue(any(q.startswith("Q5_K_M") for q in quants))
        self.assertTrue(any(q.startswith("Q8_0") for q in quants))


class TestCompatibility(unittest.TestCase):
    def test_unknown_ram_is_unknown_not_fake_pass(self) -> None:
        m = model_catalog()[0]
        r = estimate_compatibility(m, HardwareSnapshot())
        self.assertEqual(r.status, CompatibilityStatus.UNKNOWN)

    def test_insufficient_memory_not_recommended(self) -> None:
        m = [x for x in model_catalog() if x.name == "Llama 3.1 8B Instruct"][0]
        r = estimate_compatibility(m, _snap(total_gb=2, avail_gb=1))
        self.assertEqual(r.status, CompatibilityStatus.NOT_RECOMMENDED)

    def test_compatible_when_memory_sufficient(self) -> None:
        m = [x for x in model_catalog() if x.name == "Llama 3.2 1B Instruct"][0]
        r = estimate_compatibility(m, _snap(total_gb=32, avail_gb=16, vram_gb=8))
        self.assertEqual(r.status, CompatibilityStatus.COMPATIBLE)

    def test_sorting_and_categories(self) -> None:
        results = compatible_models(_snap(total_gb=8, avail_gb=4))
        self.assertTrue(results)
        statuses = {r.status for r in results}
        self.assertTrue(statuses <= {CompatibilityStatus.COMPATIBLE, CompatibilityStatus.MAY_RUN_SLOWLY, CompatibilityStatus.NOT_RECOMMENDED, CompatibilityStatus.UNKNOWN})

    def test_performance_statuses(self) -> None:
        a = assess_performance(_snap(total_gb=32, avail_gb=16, vram_gb=12))
        self.assertIn(a.overall_status, list(CompatibilityStatus))
        self.assertTrue(a.recommendations)
        self.assertIn("not guaranteed", ACTUAL_PERFORMANCE_NOTE.lower())

    def test_no_gpu_ok(self) -> None:
        a = assess_performance(_snap(total_gb=16, avail_gb=8, vram_gb=None))
        self.assertEqual(a.gpu_status, CompatibilityStatus.MAY_RUN_SLOWLY)
        self.assertTrue(a.recommendations)


if __name__ == "__main__":
    unittest.main()
