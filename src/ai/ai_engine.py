"""AI model compatibility engine. ESTIMATES only; nothing is guaranteed.

No AI model is pretended to be tested. Catalog entries are SAMPLE/reference
approximations. Required RAM/VRAM and estimated memory/performance are not
measured benchmarks. Actual performance depends on quantization, context
length, software backend, model quality, available memory, OS, and background
load.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.hardware.hardware import HardwareSnapshot

ACTUAL_PERFORMANCE_NOTE = (
    "Compatibility estimates are not guaranteed. Actual performance depends on "
    "quantization, context length, software backend, model quality, available "
    "memory, operating system, GPU/CPU drivers, and background load. No AI model "
    "has been tested by this app; no measured benchmark is implied."
)

CATALOG_DISCLAIMER = (
    "Catalog entries are SAMPLE / reference approximations, not tested results. "
    "Sizes vary by quantization, runtime, and format. Required RAM/VRAM and "
    "estimated memory/performance are estimates."
)

GB = 1024 ** 3


class CompatibilityStatus(Enum):
    COMPATIBLE = "Compatible"
    MAY_RUN_SLOWLY = "May run slowly"
    NOT_RECOMMENDED = "Not recommended"
    UNKNOWN = "Unknown"


class StatusColor(Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"
    GRAY = "gray"


@dataclass(frozen=True)
class AiModel:
    name: str
    family: str
    parameters_billion: float
    model_size_gb: float
    required_ram_gb: float
    required_vram_gb: float
    recommended_ram_gb: float
    quantization: str = "Q4_K_M (approx.)"
    sample: bool = True
    description: str = ""
    license: str = "See model license"


@dataclass
class CompatibilityResult:
    model: AiModel
    status: CompatibilityStatus
    color: StatusColor
    required_ram_gb: float
    required_vram_gb: float
    estimated_memory_gb: float
    estimated_performance: str
    reasons: list[str]
    available_ram_gb: float | None
    available_vram_gb: float | None
    total_ram_gb: float | None
    uses_gpu: bool

    @property
    def status_text(self) -> str:
        return self.status.value


@dataclass
class PerformanceAnalysis:
    overall_status: CompatibilityStatus
    overall_color: StatusColor
    cpu_status: CompatibilityStatus
    cpu_color: StatusColor
    ram_status: CompatibilityStatus
    ram_color: StatusColor
    gpu_status: CompatibilityStatus
    gpu_color: StatusColor
    overall_text: str
    cpu_text: str
    ram_text: str
    gpu_text: str
    recommendations: list[str]


def _q4(model: AiModel, **overrides: object) -> AiModel:
    return AiModel(**{**model.__dict__, **overrides})  # type: ignore[arg-type]


# SAMPLE / reference catalog. Approximate public info. Not tested.
_BASE_CATALOG: list[AiModel] = [
    # Llama
    AiModel("Llama 3.2 1B Instruct", "Llama", 1.24, 0.8, 2, 1, 4, "Q4_K_M (approx.)", True, "Small instruction-tuned Llama."),
    AiModel("Llama 3.2 3B Instruct", "Llama", 3.21, 2.0, 4, 2, 6, "Q4_K_M (approx.)", True, "Balanced small Llama."),
    AiModel("Llama 3.1 8B Instruct", "Llama", 8.03, 4.9, 8, 6, 12, "Q4_K_M (approx.)", True, "Popular general-purpose 8B Llama."),
    AiModel("Llama 3.3 70B Instruct", "Llama", 70.6, 40, 48, 24, 64, "Q4_K_M (approx.)", True, "Large Llama; substantial memory."),
    # Mistral
    AiModel("Mistral 7B Instruct", "Mistral", 7, 4.4, 8, 5, 12, "Q4_K_M (approx.)", True, "Mistral 7B."),
    AiModel("Mistral Nemo 12B", "Mistral", 12, 7.3, 12, 8, 16, "Q4_K_M (approx.)", True, "Mistral Nemo 12B."),
    AiModel("Mistral Small 24B", "Mistral", 24, 14, 20, 12, 32, "Q4_K_M (approx.)", True, "Mistral Small 24B."),
    # Qwen
    AiModel("Qwen2.5 0.5B Instruct", "Qwen", 0.5, 0.4, 1, 1, 2, "Q4_K_M (approx.)", True, "Tiny Qwen."),
    AiModel("Qwen2.5 1.5B Instruct", "Qwen", 1.5, 1.0, 2, 1, 4, "Q4_K_M (approx.)", True, "Small Qwen."),
    AiModel("Qwen2.5 3B Instruct", "Qwen", 3, 1.9, 4, 2, 6, "Q4_K_M (approx.)", True, "Small Qwen."),
    AiModel("Qwen2.5 7B Instruct", "Qwen", 7, 4.4, 8, 5, 12, "Q4_K_M (approx.)", True, "Popular Qwen 7B."),
    AiModel("Qwen2.5 14B Instruct", "Qwen", 14, 8.5, 12, 8, 16, "Q4_K_M (approx.)", True, "Mid-size Qwen."),
    AiModel("Qwen2.5 32B Instruct", "Qwen", 32, 19, 24, 16, 32, "Q4_K_M (approx.)", True, "Large Qwen."),
    AiModel("Qwen2.5 72B Instruct", "Qwen", 72, 41, 48, 24, 64, "Q4_K_M (approx.)", True, "Very large Qwen."),
    # Gemma
    AiModel("Gemma 2 2B", "Gemma", 2, 1.5, 3, 1, 5, "Q4_K_M (approx.)", True, "Small Gemma 2."),
    AiModel("Gemma 2 9B", "Gemma", 9, 5.4, 10, 6, 14, "Q4_K_M (approx.)", True, "Gemma 2 9B."),
    AiModel("Gemma 2 27B", "Gemma", 27, 16, 20, 14, 32, "Q4_K_M (approx.)", True, "Large Gemma 2."),
    AiModel("Gemma 3 1B", "Gemma", 1, 0.8, 2, 1, 4, "Q4_K_M (approx.)", True, "Tiny Gemma 3."),
    AiModel("Gemma 3 4B", "Gemma", 4, 2.5, 5, 3, 8, "Q4_K_M (approx.)", True, "Gemma 3 4B."),
    AiModel("Gemma 3 12B", "Gemma", 12, 7.3, 10, 7, 16, "Q4_K_M (approx.)", True, "Gemma 3 12B."),
    AiModel("Gemma 3 27B", "Gemma", 27, 16, 20, 14, 32, "Q4_K_M (approx.)", True, "Large Gemma 3."),
    # Phi
    AiModel("Phi-3-mini-4k-instruct", "Phi", 3.8, 2.2, 4, 2, 6, "Q4_K_M (approx.)", True, "Microsoft Phi-3 mini."),
    AiModel("Phi-3.5-mini-instruct", "Phi", 3.8, 2.2, 4, 2, 6, "Q4_K_M (approx.)", True, "Microsoft Phi-3.5 mini."),
    AiModel("Phi-3-medium-14B", "Phi", 14, 8.5, 12, 8, 16, "Q4_K_M (approx.)", True, "Microsoft Phi-3 medium."),
    AiModel("Phi-4", "Phi", 14, 8.5, 12, 8, 16, "Q4_K_M (approx.)", True, "Microsoft Phi-4."),
]


def model_catalog() -> list[AiModel]:
    """Return SAMPLE catalog + quantization variants where sensible."""
    catalog: list[AiModel] = list(_BASE_CATALOG)
    # Add quantization-level variants for representative small models (approx.).
    extras: list[AiModel] = []
    for m in _BASE_CATALOG:
        if m.parameters_billion <= 8 and m.model_size_gb >= 1:
            for quant, size_mul, ram_mul in (("Q5_K_M (approx.)", 1.15, 1.12), ("Q8_0 (approx.)", 1.45, 1.35)):
                extras.append(
                    AiModel(
                        name=f"{m.name} [{quant.split(' ')[0]}]",
                        family=m.family,
                        parameters_billion=m.parameters_billion,
                        model_size_gb=round(m.model_size_gb * size_mul, 2),
                        required_ram_gb=round(m.required_ram_gb * ram_mul, 1),
                        required_vram_gb=round(m.required_vram_gb * ram_mul, 1),
                        recommended_ram_gb=round(m.recommended_ram_gb * ram_mul, 1),
                        quantization=quant,
                        sample=True,
                        description=m.description + " Quantization variant; approximate.",
                        license=m.license,
                    )
                )
    catalog.extend(extras)
    return catalog


def _gb(value: int | float | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value) / GB
    except (TypeError, ValueError):
        return None


def estimate_memory_gb(model: AiModel) -> float:
    """Estimated memory usage: weights + KV/context/runtime overhead. Not measured."""
    kv_overhead = max(0.5, model.model_size_gb * 0.12)
    runtime_overhead = 0.5
    return round(model.model_size_gb + kv_overhead + runtime_overhead, 1)


def estimate_compatibility(model: AiModel, snapshot: HardwareSnapshot | None) -> CompatibilityResult:
    """Estimate. Unknown hardware -> Unknown, not fake pass. Not guaranteed."""
    total_ram_gb = _gb(snapshot.ram.total_bytes) if snapshot else None
    available_ram_gb = _gb(snapshot.ram.available_bytes) if snapshot else None

    vram_gb: float | None = None
    if snapshot and snapshot.gpus:
        total_vram = 0
        known = False
        for g in snapshot.gpus:
            v = _gb(g.dedicated_vram_bytes or g.memory_total_bytes)
            if v is not None:
                total_vram += v
                known = True
        vram_gb = total_vram if known else None

    estimated_memory = estimate_memory_gb(model)
    reasons: list[str] = [CATALOG_DISCLAIMER]

    if total_ram_gb is None:
        reasons.append("Total RAM Unavailable; cannot estimate. Not recommended until hardware is known.")
        return CompatibilityResult(
            model=model,
            status=CompatibilityStatus.UNKNOWN,
            color=StatusColor.GRAY,
            required_ram_gb=model.required_ram_gb,
            required_vram_gb=model.required_vram_gb,
            estimated_memory_gb=estimated_memory,
            estimated_performance="Unknown",
            reasons=reasons,
            available_ram_gb=available_ram_gb,
            available_vram_gb=vram_gb,
            total_ram_gb=total_ram_gb,
            uses_gpu=False,
        )

    # Conservative pool: system RAM + VRAM (approximate GPU offload).
    vram = vram_gb or 0.0
    pool = total_ram_gb + vram
    ram = total_ram_gb
    gpu_can_offload = model.required_vram_gb > 0 and vram_gb is not None and vram_gb >= model.required_vram_gb

    if pool < model.required_ram_gb:
        status = CompatibilityStatus.NOT_RECOMMENDED
        color = StatusColor.RED
        performance = "Not recommended"
        reasons.append(
            f"Detected ~{ram:.1f} GB RAM" + (f" + ~{vram:.1f} GB VRAM" if vram > 0 else "")
            + f"; estimated need ~{model.required_ram_gb:.0f} GB RAM."
        )
    elif ram + vram < model.recommended_ram_gb or (available_ram_gb is not None and available_ram_gb < model.required_ram_gb * 0.5):
        status = CompatibilityStatus.MAY_RUN_SLOWLY
        color = StatusColor.YELLOW
        performance = "May run slowly / limited performance"
        reasons.append(f"Meets minimum ~{model.required_ram_gb:.0f} GB but below recommended ~{model.recommended_ram_gb:.0f} GB.")
    else:
        status = CompatibilityStatus.COMPATIBLE
        color = StatusColor.GREEN
        performance = "Likely compatible; speed not measured"
        reasons.append(f"Detected ~{ram:.1f} GB RAM; recommended ~{model.recommended_ram_gb:.0f} GB.")

    if gpu_can_offload and status != CompatibilityStatus.NOT_RECOMMENDED:
        performance = "GPU offload likely; speed not measured"
        reasons.append(f"GPU VRAM ~{vram:.1f} GB >= ~{model.required_vram_gb:.0f} GB.")
    elif model.required_vram_gb > 0:
        if vram_gb is None:
            reasons.append("VRAM Unavailable; assuming CPU-only.")
        else:
            reasons.append(f"VRAM ~{vram:.1f} GB < ~{model.required_vram_gb:.0f} GB; CPU-only likely.")
        if status == CompatibilityStatus.COMPATIBLE:
            status = CompatibilityStatus.MAY_RUN_SLOWLY
            color = StatusColor.YELLOW
            performance = "May run slowly on CPU"

    if model.parameters_billion >= 30 and status != CompatibilityStatus.NOT_RECOMMENDED:
        reasons.append("Large model; slower inference likely.")
        if status == CompatibilityStatus.COMPATIBLE:
            status = CompatibilityStatus.MAY_RUN_SLOWLY
            color = StatusColor.YELLOW
            performance = "Large model; slow inference likely"

    reasons.append(ACTUAL_PERFORMANCE_NOTE)

    return CompatibilityResult(
        model=model,
        status=status,
        color=color,
        required_ram_gb=model.required_ram_gb,
        required_vram_gb=model.required_vram_gb,
        estimated_memory_gb=estimated_memory,
        estimated_performance=performance,
        reasons=reasons,
        available_ram_gb=available_ram_gb,
        available_vram_gb=vram_gb,
        total_ram_gb=total_ram_gb,
        uses_gpu=gpu_can_offload,
    )


def compatible_models(snapshot: HardwareSnapshot | None) -> list[CompatibilityResult]:
    results = [estimate_compatibility(m, snapshot) for m in model_catalog()]
    order = {
        CompatibilityStatus.COMPATIBLE: 0,
        CompatibilityStatus.MAY_RUN_SLOWLY: 1,
        CompatibilityStatus.NOT_RECOMMENDED: 2,
        CompatibilityStatus.UNKNOWN: 3,
    }
    results.sort(key=lambda r: (order[r.status], r.model.parameters_billion))
    return results


def models_in_category(snapshot: HardwareSnapshot | None, category: CompatibilityStatus) -> list[CompatibilityResult]:
    return [r for r in compatible_models(snapshot) if r.status == category]


def _status_color(status: CompatibilityStatus) -> StatusColor:
    if status == CompatibilityStatus.COMPATIBLE:
        return StatusColor.GREEN
    if status == CompatibilityStatus.MAY_RUN_SLOWLY:
        return StatusColor.YELLOW
    if status == CompatibilityStatus.NOT_RECOMMENDED:
        return StatusColor.RED
    return StatusColor.GRAY


def assess_performance(snapshot: HardwareSnapshot | None) -> PerformanceAnalysis:
    """Overall AI hardware assessment. Not measured; no guarantee."""
    recommendations: list[str] = [ACTUAL_PERFORMANCE_NOTE]

    # CPU
    if snapshot is None or snapshot.cpu.cores is None:
        cpu_status = CompatibilityStatus.UNKNOWN
        cpu_text = "CPU details Unavailable."
    else:
        cores = snapshot.cpu.cores or 0
        threads = snapshot.cpu.threads or cores
        if cores >= 8 and threads >= 12:
            cpu_status = CompatibilityStatus.COMPATIBLE
            cpu_text = f"CPU suitable: {cores} cores / {threads} threads."
        elif cores >= 4:
            cpu_status = CompatibilityStatus.MAY_RUN_SLOWLY
            cpu_text = f"CPU limited: {cores} cores / {threads} threads."
        else:
            cpu_status = CompatibilityStatus.NOT_RECOMMENDED
            cpu_text = f"CPU weak for local AI: {cores} cores / {threads} threads."
    cpu_color = _status_color(cpu_status)

    # RAM
    total_ram_gb = _gb(snapshot.ram.total_bytes) if snapshot else None
    avail_gb = _gb(snapshot.ram.available_bytes) if snapshot else None
    if total_ram_gb is None:
        ram_status = CompatibilityStatus.UNKNOWN
        ram_text = "RAM Unavailable."
    elif total_ram_gb >= 32:
        ram_status = CompatibilityStatus.COMPATIBLE
        ram_text = f"RAM suitable: ~{total_ram_gb:.1f} GB total."
    elif total_ram_gb >= 16:
        ram_status = CompatibilityStatus.COMPATIBLE
        ram_text = f"RAM suitable for small/medium models: ~{total_ram_gb:.1f} GB."
    elif total_ram_gb >= 8:
        ram_status = CompatibilityStatus.MAY_RUN_SLOWLY
        ram_text = f"RAM limited: ~{total_ram_gb:.1f} GB; small models only."
    else:
        ram_status = CompatibilityStatus.NOT_RECOMMENDED
        ram_text = f"RAM insufficient for most local AI: ~{total_ram_gb:.1f} GB."
    if avail_gb is not None and avail_gb < 2 and ram_status == CompatibilityStatus.COMPATIBLE:
        ram_status = CompatibilityStatus.MAY_RUN_SLOWLY
        ram_text += f" Only ~{avail_gb:.1f} GB available now."
    ram_color = _status_color(ram_status)

    # GPU
    gpu = snapshot.primary_gpu() if snapshot else None
    if gpu is None:
        gpu_status = CompatibilityStatus.MAY_RUN_SLOWLY
        gpu_text = "No GPU detected; CPU-only inference may work for small models."
    else:
        vram_gb = _gb(gpu.dedicated_vram_bytes or gpu.memory_total_bytes)
        name = gpu.name or "Unknown GPU"
        if vram_gb is None:
            gpu_status = CompatibilityStatus.MAY_RUN_SLOWLY
            gpu_text = f"GPU {name}; VRAM Unavailable."
        elif vram_gb >= 12:
            gpu_status = CompatibilityStatus.COMPATIBLE
            gpu_text = f"GPU {name}; ~{vram_gb:.1f} GB VRAM."
        elif vram_gb >= 6:
            gpu_status = CompatibilityStatus.COMPATIBLE
            gpu_text = f"GPU {name}; ~{vram_gb:.1f} GB VRAM; small/medium models."
        elif vram_gb >= 4:
            gpu_status = CompatibilityStatus.MAY_RUN_SLOWLY
            gpu_text = f"GPU {name}; ~{vram_gb:.1f} GB VRAM; small models."
        else:
            gpu_status = CompatibilityStatus.MAY_RUN_SLOWLY
            gpu_text = f"GPU {name}; ~{vram_gb:.1f} GB VRAM; limited acceleration."
    gpu_color = _status_color(gpu_status)

    # Overall (no green if RAM unknown).
    if ram_status == CompatibilityStatus.NOT_RECOMMENDED or cpu_status == CompatibilityStatus.NOT_RECOMMENDED:
        overall = CompatibilityStatus.NOT_RECOMMENDED
    elif ram_status == CompatibilityStatus.UNKNOWN or cpu_status == CompatibilityStatus.UNKNOWN:
        overall = CompatibilityStatus.UNKNOWN
    elif any(s == CompatibilityStatus.MAY_RUN_SLOWLY for s in (cpu_status, ram_status, gpu_status)):
        overall = CompatibilityStatus.MAY_RUN_SLOWLY
    else:
        overall = CompatibilityStatus.COMPATIBLE

    # Recommendations from actual compatibility results.
    results = compatible_models(snapshot)
    compatible = [r for r in results if r.status == CompatibilityStatus.COMPATIBLE][:5]
    slow = [r for r in results if r.status == CompatibilityStatus.MAY_RUN_SLOWLY][:3]
    if compatible:
        recommendations.append("Compatible (estimated): " + ", ".join(r.model.name for r in compatible) + ".")
    else:
        recommendations.append("No model is clearly Compatible on detected hardware; consider smaller quantized models. Not guaranteed.")
    if slow:
        recommendations.append("May run slowly (estimated): " + ", ".join(r.model.name for r in slow) + ".")
    if gpu is None:
        recommendations.append("No GPU detected; small CPU-only models may work. No NVIDIA requirement.")
    recommendations.append("Prefer small models + strong quantization (e.g. Q4_K_M) when memory is limited. Not guaranteed.")

    return PerformanceAnalysis(
        overall_status=overall,
        overall_color=_status_color(overall),
        cpu_status=cpu_status,
        cpu_color=cpu_color,
        ram_status=ram_status,
        ram_color=ram_color,
        gpu_status=gpu_status,
        gpu_color=gpu_color,
        overall_text=f"Overall hardware assessment: {overall.value}. {ACTUAL_PERFORMANCE_NOTE}",
        cpu_text=cpu_text,
        ram_text=ram_text,
        gpu_text=gpu_text,
        recommendations=recommendations,
    )
