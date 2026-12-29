from __future__ import annotations
import json
import sys
from typing import Any

from .mes import MemoryEvolutiveSystem, Object, Pattern
from .agent_orchestrator import InteractiveConeClarifier, PatchworkWebSynthesizer
from .code_architect import (
    audit_python_package,
    build_patch_repair_prompt,
    compare_with_git_head,
    simulate_patch_on_package,
)

MCP_TOOLS = [
    {
        "name": "audit_architecture",
        "description": "Audite l'architecture multi-langage (Python, C/C++, JS/TS, Rust, Go, Java) et génère le contrat des dépendances.",
        "inputSchema": {"type": "object", "properties": {"repo_dir": {"type": "string", "default": "."}}},
    },
    {
        "name": "simulate_patch",
        "description": "Simule un extrait de code avant écriture sur disque et vérifie qu'il ne crée ni cycle ni violation de couche.",
        "inputSchema": {
            "type": "object",
            "properties": {"repo_dir": {"type": "string", "default": "."}, "filename": {"type": "string"}, "code": {"type": "string"}},
            "required": ["filename", "code"],
        },
    },
    {
        "name": "git_guard",
        "description": "Compare l'architecture actuelle à git HEAD, liste les apports et vérifie si le push est sûr.",
        "inputSchema": {"type": "object", "properties": {"repo_dir": {"type": "string", "default": "."}}},
    },
    {
        "name": "clarify_request",
        "description": "Évalue les projections connues d'une demande utilisateur (cône projectif) et retourne la question minimale manquante.",
        "inputSchema": {
            "type": "object",
            "properties": {"required_projections": {"type": "object"}, "known_values": {"type": "object"}},
            "required": ["required_projections", "known_values"],
        },
    },
    {
        "name": "synthesize_sources",
        "description": "Fusionne des triplets (Entité, Relation, Valeur) multi-sources par Patchwork, isolant consensus et conflits.",
        "inputSchema": {
            "type": "object",
            "properties": {"sources_facts": {"type": "object"}},
            "required": ["sources_facts"],
        },
    },
    {
        "name": "guided_code_step",
        "description": "Prépare ou vérifie une micro-étape de génération de code cadrée par le contrat architectural du dépôt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_dir": {"type": "string", "default": "."},
                "step_name": {"type": "string"},
                "target_file": {"type": "string"},
                "specification": {"type": "string"},
                "proposed_code": {"type": "string", "default": ""},
            },
            "required": ["step_name", "target_file", "specification"],
        },
    },
    {
        "name": "mes_recall",
        "description": "Enregistre ou rappelle un pattern analogue dans le Système Évolutif à Mémoire (MES).",
        "inputSchema": {
            "type": "object",
            "properties": {"concept": {"type": "string"}, "pattern_name": {"type": "string"}, "nodes": {"type": "array", "items": {"type": "string"}}},
            "required": ["concept", "pattern_name", "nodes"],
        },
    },
]

_GLOBAL_MES = MemoryEvolutiveSystem()

def handle_mcp_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0", "id": req_id,
            "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "democratic_ai-mcp", "version": "1.1.0"}},
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        try:
            if name == "audit_architecture":
                rep = audit_python_package(args.get("repo_dir", "."))
                text = f"Valid: {rep.is_valid} | Languages: {rep.languages} | Modules: {len(rep.modules)}\n\n{rep.to_llm_context_prompt()}"
            elif name == "simulate_patch":
                rep = simulate_patch_on_package(args.get("repo_dir", "."), args["filename"], args["code"])
                text = f"OK: Patch valide ({len(rep.modules)} modules, 0 cycle)." if rep.is_valid else build_patch_repair_prompt(rep, args["filename"], args["code"])
            elif name == "git_guard":
                diff = compare_with_git_head(args.get("repo_dir", "."))
                text = f"Safe to push: {diff.is_safe_to_push} | Branch: {diff.branch} | Added APIs: {diff.added_apis}\n{diff.repair_prompt}".strip()
            elif name == "clarify_request":
                step = InteractiveConeClarifier(args["required_projections"]).evaluate(args["known_values"])
                text = step.compiled_brief if step.is_complete else f"MISSING: {list(step.missing_slots)} | NEXT_QUESTION: {step.next_question}"
            elif name == "synthesize_sources":
                raw_sources = {k: [tuple(t) for t in v] for k, v in args["sources_facts"].items()}
                text = PatchworkWebSynthesizer().synthesize(raw_sources).compact_llm_context
            elif name == "mes_recall":
                _GLOBAL_MES.consolidate_new_observations(args["nodes"], [])
                pat = Pattern(args["pattern_name"], 0, tuple(Object(n) for n in args["nodes"]))
                _GLOBAL_MES.bind_pattern_to_concept(args["concept"], pat)
                analogues = [p.name for p in _GLOBAL_MES.find_analogous_patterns(args["pattern_name"])]
                text = f"Concept '{args['concept']}' consolidé. Patterns analogues : {analogues}"
            elif name == "guided_code_step":
                repo = args.get("repo_dir", ".")
                pcode = args.get("proposed_code", "").strip()
                if not pcode:
                    arch = audit_python_package(repo)
                    text = f"{arch.to_llm_context_prompt()}\n\nStep: {args['step_name']} -> `{args['target_file']}`\nSpec: {args['specification']}"
                else:
                    sim = simulate_patch_on_package(repo, args["target_file"], pcode)
                    text = f"OK: Micro-step `{args['step_name']}` valid." if sim.is_valid else build_patch_repair_prompt(sim, args["target_file"], pcode)
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Outil inconnu: {name}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": text}]}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": f"Erreur: {exc}"}], "isError": True}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Méthode non supportée: {method}"}}

def serve_mcp_stdio() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_mcp_request(json.loads(line))
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
