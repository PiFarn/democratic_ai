# `democratic_ai` — Neuro-Symbolic AI Orchestrator, Code Architect & Git Guardrail

**Democratizing reliable AI coding and reasoning on everyday laptops (CPU / integrated GPU, no dedicated VRAM).**

Lightweight local LLMs (1.5B–7B) often struggle with ambiguous prompts, noisy web results, context amnesia, and architectural regressions. `democratic_ai` solves this without heavy hardware by wrapping any local or cloud LLM in a **zero-dependency categorical control plane** grounded in **Sketches, Frames (Trames), Patchworks, and Memory Evolutive Systems** (C. Ehresmann, A. Ehresmann, C. Lair, A. Molinier).

## Why `democratic_ai` Makes Small LLMs Perform Like Large Ones

1. **Minimalist User Clarification (`InteractiveConeClarifier`)**: Models user requests as a projective cone, extracts known slots from natural language, and asks *only* the missing discriminating question before calling the LLM.
2. **Local Docs & Noise-Free Web Synthesis (`PatchworkWebSynthesizer` & `web_researcher.py`)**: Indexes local `.md`/`.rst`/`.py` docs first (plus optional `SEARXNG_URL` or DuckDuckGo Lite), extracts factual triplets, and aligns sources via Patchwork C-connections—separating **verified consensus** from **explicit contradictions** while shrinking context size by 10x.
3. **Persistent Evolutive Memory (`MemoryEvolutiveSystem` — A. Ehresmann)**: Replaces flat vector RAG with time-indexed categories $\mathcal{K}_t$, concept colimits, structural analogy recall, and automatic disk persistence (`.democratic_ai_memory.json`).
4. **Constrained Decoding & Sandbox-Tested Code (`RelationalSchema.to_gbnf()`, `SketchGuidedCoder` & `FeatureOrchestrator`)**: Compiles categorical schemas into formal GBNF grammars for `llama.cpp`, injects full typed AST signatures + docstrings, runs generated code and test suites in an isolated multi-language sandbox (`pytest`, `g++`, `cargo test`, `go test`, `node --test`) before MES consolidation, and enforces a strict **Git `HEAD` Guardrail**.

## Quick Start (Zero External Dependencies)

```bash
pip install git+https://github.com/PiFarn/democratic_ai.git

python -m democratic_ai setup-llm   # Inspects RAM/CPU/GPU and recommends/downloads an optimal GGUF model
python -m democratic_ai ui          # Launches the 4-tab local Workbench (Auto System/Light/Dark theme)
```

### 4-Tab Web Workbench (`python -m democratic_ai ui`)
* **Tab 1 — Architecture & Git Guardrail**: Multi-language dependency audit (Python, C/C++, JS/TS, Rust, Go, Java), SVG dependency graph, diff against `git HEAD`, one-click rollback, and safe commit & push.
* **Tab 2 — AI Code Studio**: Step-by-step code generator (`SketchGuidedCoder`), multi-file `Module + Tests + MES` builder, pre-write patch simulator with auto-repair prompts, and one-click validated disk writer.
* **Tab 3 — Cognitive Assistants**: Natural-language Cone Clarifier, DuckDuckGo Patchwork Web Synthesizer, and persistent MES concept memory explorer.
* **Tab 4 — System & Local LLM**: Hardware diagnostic, active `/v1/models` server detector, and model switcher.

### IDE Integration (MCP Server) & Git Pre-Push Hook
* **Git Hook**: Run `python -m democratic_ai install-hook` to block any `git push` introducing circular dependencies or layer violations.
* **MCP Server (`stdio`)**: Add `{"mcpServers": {"democratic_ai": {"command": "python", "args": ["-m", "democratic_ai", "mcp"]}}}` to VS Code, Cline, Continue, or Claude Desktop to expose all 7 tools (`audit_architecture`, `simulate_patch`, `git_guard`, `clarify_request`, `synthesize_sources`, `guided_code_step`, `mes_recall`).

## Verification & C++17 Accelerator

```bash
pytest -v          # Unit tests covering sketches, trames, patchworks, MES, CQL, MCP & orchestrator
python demo.py     # 10-chapter mathematical & applied demonstration with SVG/HTML reports
```

![Preview](docs/screenshot.png)
