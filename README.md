# Computer AI Checker v1.0

**Windows 10 / Windows 11 64-bit** desktop app. Real hardware scan + AI model compatibility estimates. No faked data. No AI model pretended tested. No measured benchmark invented.

## Technology
- Python 3.11+
- **PySide6** Qt GUI
- **psutil** live monitoring
- **WMI / Windows CIM** read-only hardware detection + `pywin32`
- **NVIDIA NVML** (`nvidia-ml-py`) optional; works without NVIDIA
- **PyInstaller** standalone Windows EXE (`Computer AI Checker.exe`)
- PyInstaller-ready `Computer AI Checker.spec`

## Run from source (Windows)
```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

## Test
```powershell
python -m unittest discover -s tests -v
```

## Build standalone EXE locally
```powershell
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean "Computer AI Checker.spec"
```
Output:
```
dist\Computer AI Checker.exe
```
Onefile, windowed, no Python needed for end users. Upload `dist\Computer AI Checker.exe` (or `dist\`) to GitHub Releases. `PyInstaller` bundles `assets/`.

## GitHub: automatic EXE
`.github/workflows/build-windows.yml`

1. Create GitHub repo; push this folder contents.
2. `windows-latest` runner installs Python + requirements.
3. `python -m unittest discover -s tests -v`.
4. `python -m PyInstaller --noconfirm --clean "Computer AI Checker.spec"`.
5. Artifact **Computer AI Checker v1.0 Windows EXE**: `dist/Computer AI Checker.exe`.
6. **GitHub Releases:** push tag `v1.0.0`; workflow publishes `Computer AI Checker.exe`. Users download without installing Python.

Manual `workflow_dispatch` also available.

## Features
- Windows 10/11 64-bit.
- Dark futuristic UI, black + blue, modern AI chip, smooth navigation, cards, clean icons.
- Pages: **Dashboard, Hardware Information, AI Model Checker, Performance Analysis, Settings, About**.
- CPU: name, manufacturer, cores, threads, usage, frequency.
- RAM: total, used, available, percentage.
- GPU: name, manufacturer, dedicated VRAM, shared memory when available, usage when supported.
- Storage: available, total, usage.
- Live refresh where supported.
- **AI Model Checker:** Compatible / May run slowly / Not recommended; required RAM/VRAM; estimated memory; estimated performance; **SAMPLE** catalog.
- Families: **Llama, Mistral, Qwen, Gemma, Phi**; sizes; quantization variants (`Q4_K_M`, `Q5_K_M`, `Q8_0`, etc.) where practical.
- Performance Analysis: overall, CPU, RAM, GPU, recommendations; green/yellow/red.
- Settings: dark theme, app info, refresh, language if practical; saved locally.
- Unknown hardware -> **Unavailable**; no crash; works without NVIDIA; unsupported sensors safe.

## Honesty
Compatibility estimates are **not guaranteed**. Actual performance depends on **quantization, context length, software backend, model quality, available memory, OS, drivers, background load**. No AI model is claimed tested. No measured benchmarks invented. Catalog is SAMPLE/reference. Unknown = Unavailable.

## Scanning safety
Read-only. No commands modify or delete user data. `Get-CimInstance`/WMI read; `psutil` read; NVML read. No network scanning of your machine. No data sent anywhere by app.

## Project structure
```
app.py
Computer AI Checker.spec
version_info.txt
requirements.txt
assets/                 # app_icon.svg/.ico, ai_chip.svg, app.qss
src/
  core/                 # config, formatting, theme
  hardware/             # read-only Windows detection
  ai/                   # SAMPLE catalog + compatibility engine
  ui/                   # main window, pages, components
tests/
translations/
.github/workflows/build-windows.yml
README.md
LICENSE
```

## License
MIT. See `LICENSE`.
