from __future__ import annotations
import json
import sys
from typing import Any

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
        "inputSchema": {
            "type": "object",
            "properties": {"repo_dir": {"type": "string", "default": "."}},
        },
    },
    {
        "name": "simulate_patch",
        "description": "Simule un extrait de code avant écriture sur disque et vérifie qu'il ne crée ni cycle ni violation de couche.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_dir": {"type": "string", "default": "."},
                "filename": {"type": "string"},
                "code": {"type": "string"},
            },
            "required": ["filename", "code"],
        },
    },
    {
        "name": "git_guard",
        "description": "Compare l'architecture actuelle à git HEAD, liste les apports et vérifie si le push est sûr.",
        "inputSchema": {
            "type": "object",
            "properties": {"repo_dir": {"type": "string", "default": "."}},
        },
    },
]

def handle_mcp_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Traite une requête JSON-RPC 2.0 conforme au protocole MCP (stdio)."""
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "democratic_ai-mcp", "version": "1.0.0"},
        }
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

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
                if rep.is_valid:
                    text = f"OK: Patch valide ({len(rep.modules)} modules, 0 cycle)."
                else:
                    text = build_patch_repair_prompt(rep, args["filename"], args["code"])
            elif name == "git_guard":
                diff = compare_with_git_head(args.get("repo_dir", "."))
                text = f"Safe to push: {diff.is_safe_to_push} | Branch: {diff.branch} | Added APIs: {diff.added_apis}\n{diff.repair_prompt}".strip()
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Outil inconnu: {name}"}}
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": text}]}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": f"Erreur: {exc}"}], "isError": True}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Méthode non supportée: {method}"}}

def serve_mcp_stdio() -> None:
    """Boucle principale du serveur MCP sur entrée/sortie standard."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = handle_mcp_request(json.loads(line))
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
