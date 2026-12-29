# `democratic_ai` — AI Code Architect, Git Guardrail & Sketch Theory

`democratic_ai` is a Python library designed to let developers code with **lightweight local LLMs (CPU / integrated GPU without dedicated VRAM)** or **online LLMs** (Claude, ChatGPT, Gemini) **without breaking project architecture**, grounded in **sketches, frames (trames), and patchworks** (C. Ehresmann, C. Lair, A. Molinier).

## Quick Start for Developers (Laptops / No GPU)

1. **Install in one line**: `pip install git+https://github.com/PiFarn/democratic_ai.git`
2. **Launch the Web UI**: `python -m democratic_ai ui`
   * **Before coding**: Copy the exact AST **Architectural Contract** to guide your LLM.
   * **Before saving files**: Test LLM code in the **Patch Simulator** to block import cycles and get instant repair prompts.
   * **After editing**: Compare against `git HEAD`, generate `pytest` scaffolds, rollback, or commit & push safely.
3. **CLI & Git Hook**: Run `python -m democratic_ai install-hook` to block broken pushes automatically, or `python -m democratic_ai guard` in CI.

## Daily Workflow Guide

1. **One-time Setup**: Run `python -m democratic_ai setup-llm` to inspect RAM/CPU/GPU and install an optimal lightweight local LLM.
2. **Browser LLMs (ChatGPT, Claude, Gemini)**: Use `python -m democratic_ai ui` to copy the architectural contract, simulate patches before writing, and verify diffs against `git HEAD`.
3. **IDE Agents (VS Code, Cline, Continue, Claude Desktop)**: Configure the stdio MCP server (`python -m democratic_ai mcp`) so your agent automatically calls `audit_architecture`, `simulate_patch`, `git_guard`, `clarify_request`, `synthesize_sources`, and `guided_code_step`.

## Core Architecture (v1.0.0)

* **Multi-Language Audit & C++17 Accelerator**: Supports Python, C/C++, JS/TS, Rust, Go, and Java, with automatic `g++`/`clang++` compilation (`libgraph_sat.so`) for fast path-congruence saturation.
* **Active Agent Orchestrator (`agent_orchestrator.py`)**: Cone-guided user clarification (`InteractiveConeClarifier`), multi-source Patchwork synthesis (`PatchworkWebSynthesizer`), and step-by-step sketch-driven coding (`SketchGuidedCoder`).
* **Memory Evolutive Systems (`mes.py`)**: Implements A. Ehresmann's evolutive categories $\mathcal{K}_t$, multiplicity principle (concept colimits), and complexification.
* **Anti-Hallucination & Open-World Reasoning**: Guided examples in `examples/` (`1_extracteur_emails_contrats.py` through `4_architecte_code_ia.py`) and 38 unit tests (`pytest -v`).

![Preview](docs/screenshot.png)
