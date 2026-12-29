from democratic_ai.mcp_server import handle_mcp_request

def test_mcp_server_protocol_and_tools():
    init_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp is not None and init_resp["result"]["serverInfo"]["name"] == "democratic_ai-mcp"

    list_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tool_names = [t["name"] for t in list_resp["result"]["tools"]]
    assert {"audit_architecture", "simulate_patch", "git_guard"} <= set(tool_names)

    call_resp = handle_mcp_request({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "audit_architecture", "arguments": {"repo_dir": "democratic_ai"}},
    })
    assert "Valid: True" in call_resp["result"]["content"][0]["text"]
