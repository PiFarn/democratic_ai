from democratic_ai.mcp_server import handle_mcp_request

def test_mcp_server_protocol_and_all_six_tools():
    list_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    names = {t["name"] for t in list_resp["result"]["tools"]}
    assert {"audit_architecture", "simulate_patch", "git_guard", "clarify_request", "synthesize_sources", "guided_code_step"} <= names

    r_clar = handle_mcp_request({
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "clarify_request", "arguments": {"required_projections": {"lang": "Language?"}, "known_values": {}}},
    })
    assert "NEXT_QUESTION: Language?" in r_clar["result"]["content"][0]["text"]

    r_syn = handle_mcp_request({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "synthesize_sources", "arguments": {"sources_facts": {"s1": [["A", "v", "1"]], "s2": [["A", "v", "1"]]}}},
    })
    assert "consensus" in r_syn["result"]["content"][0]["text"]
