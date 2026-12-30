from __future__ import annotations
import json
import os
import platform
import shutil
import subprocess
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

@dataclass(frozen=True, slots=True)
class HardwareProfile:
    os_name: str
    cpu_cores: int
    ram_gb: float
    gpu_backend: str
    gpu_name: str
    tier: str
    recommended_model_name: str
    recommended_hf_repo: str
    recommended_hf_file: str
    install_commands: list[str]
    active_server_url: str | None
    local_gguf_files: list[str]
    loaded_models: list[str]

def _detect_ram_gb() -> float:
    try:
        if hasattr(os, "sysconf") and "SC_PAGE_SIZE" in os.sysconf_names and "SC_PHYS_PAGES" in os.sysconf_names:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            return round((pages * page_size) / (1024**3), 1)
    except Exception:
        pass
    return 8.0

def _detect_gpu() -> tuple[str, str]:
    # 1. NVIDIA CUDA
    if shutil.which("nvidia-smi"):
        res = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True)
        if res.returncode == 0 and res.stdout.strip():
            return "CUDA (GPU dédié NVIDIA)", res.stdout.strip().splitlines()[0]
    # 2. Apple Silicon Metal
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        return "Metal (Apple Silicon)", "Apple M-Series Unified Memory"
    # 3. Intel / AMD Vulkan ou iGPU sous Linux
    if shutil.which("vulkaninfo"):
        res = subprocess.run(["vulkaninfo", "--summary"], capture_output=True, text=True)
        if res.returncode == 0 and "deviceName" in res.stdout:
            for line in res.stdout.splitlines():
                if "deviceName" in line:
                    return "Vulkan (iGPU / GPU intégré)", line.split("=")[-1].strip()
    if shutil.which("lspci"):
        res = subprocess.run(["lspci"], capture_output=True, text=True)
        for line in res.stdout.splitlines():
            if "VGA" in line or "Display" in line:
                return "CPU / iGPU léger", line.split(":")[-1].strip()
    return "CPU seul", platform.processor() or "Processeur standard"

def _probe_local_servers() -> tuple[str | None, list[str]]:
    h = "127.0.0.1"
    for port in ("8080", "11434"):
        base = "http://" + h + ":" + port
        try:
            with urllib.request.urlopen(base + "/v1/models", timeout=2.5) as resp:
                if resp.status == 200:
                    payload = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("id", "") for m in payload.get("data", []) if m.get("id")]
                    return base + "/v1", models
        except Exception:
            pass
        try:
            with urllib.request.urlopen(base + "/health", timeout=2.0) as resp:
                if resp.status in (200, 503):
                    return base + "/v1", []
        except Exception:
            continue
    return None, []

def _find_local_gguf() -> list[str]:
    found: list[str] = []
    for base in (Path("."), Path("models"), Path("../isi_ia/models"), Path("../isi_ia/isi_lair/models"), Path.home() / "models"):
        if base.exists() and base.is_dir():
            for f in sorted(base.glob("*.gguf")):
                found.append(str(f))
    return found

def inspect_hardware_and_llm() -> HardwareProfile:
    """Analyse la machine et recommande la configuration LLM locale optimale."""
    ram_gb = _detect_ram_gb()
    cores = os.cpu_count() or 4
    gpu_backend, gpu_name = _detect_gpu()
    active_url, loaded_models = _probe_local_servers()
    local_ggufs = _find_local_gguf()

    if "CUDA" in gpu_backend or ram_gb >= 24.0:
        tier = "Confort (GPU dédié ou >= 24 Go RAM)"
        rec_name = "Qwen2.5-Coder-7B-Instruct (Q4_K_M — ~4.7 Go)"
        hf_repo = "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF"
        hf_file = "qwen2.5-coder-7b-instruct-q4_k_m.gguf"
    elif ram_gb >= 12.0:
        tier = "Équilibré (PC portable 16 Go RAM / iGPU Vulkan ou Metal)"
        rec_name = "Qwen2.5-Coder-3B-Instruct (Q4_K_M — ~2.0 Go)"
        hf_repo = "Qwen/Qwen2.5-Coder-3B-Instruct-GGUF"
        hf_file = "qwen2.5-coder-3b-instruct-q4_k_m.gguf"
    else:
        tier = "Ultra-léger (PC <= 8 Go RAM / CPU seul)"
        rec_name = "Qwen2.5-Coder-1.5B-Instruct (Q4_K_M — ~1.1 Go)"
        hf_repo = "Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF"
        hf_file = "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"

    cmds = [
        "# Option A (Recommandée, 1 clic via Ollama) :",
        f"ollama run {hf_file.split('-q4')[0].replace('-instruct', ':instruct')}",
        "",
        "# Option B (Python pur avec llama-cpp-python, sans serveur externe) :",
        "pip install llama-cpp-python",
        f"python -m democratic_ai setup-llm --download --dir ./models",
    ]

    return HardwareProfile(
        os_name=f"{platform.system()} ({platform.machine()})",
        cpu_cores=cores,
        ram_gb=ram_gb,
        gpu_backend=gpu_backend,
        gpu_name=gpu_name,
        tier=tier,
        recommended_model_name=rec_name,
        recommended_hf_repo=hf_repo,
        recommended_hf_file=hf_file,
        install_commands=cmds,
        active_server_url=active_url,
        local_gguf_files=local_ggufs,
        loaded_models=loaded_models,
    )

def download_recommended_gguf(target_dir: str = "models") -> str:
    """Télécharge automatiquement le modèle GGUF recommandé depuis Hugging Face."""
    prof = inspect_hardware_and_llm()
    out_dir = Path(target_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / prof.recommended_hf_file
    if dest.exists():
        return str(dest)

    url = f"https://huggingface.co/{prof.recommended_hf_repo}/resolve/main/{prof.recommended_hf_file}"
    print(f"Téléchargement de {prof.recommended_hf_file} depuis Hugging Face...")
    urllib.request.urlretrieve(url, dest)
    return str(dest)
