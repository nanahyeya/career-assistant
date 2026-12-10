"""Read-only MCP integration smoke test. Run against a LOCAL test container only."""
import concurrent.futures
import itertools
import json
import os
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import urlparse

URL = os.environ.get("MCP_TEST_URL", "http://127.0.0.1:8000/mcp")
KEY = os.environ.get("CAREER_MCP_API_KEY", "")
if urlparse(URL).hostname not in ("localhost", "127.0.0.1", "::1"):
    raise SystemExit("This test is restricted to local test containers.")
if not KEY:
    raise SystemExit("CAREER_MCP_API_KEY is required; do not print it.")
IDS = itertools.count(1)


def rpc(method, params=None, auth=True, modern=False):
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if auth:
        headers["x-career-api-key"] = KEY
    if modern:
        headers["MCP-Protocol-Version"] = "2026-07-28"
        headers["Mcp-Method"] = method
    payload = {"jsonrpc": "2.0", "id": next(IDS), "method": method, "params": params or {}}
    start = time.monotonic()
    try:
        req = Request(URL, data=json.dumps(payload).encode(), headers=headers, method="POST")
        with urlopen(req, timeout=25) as response:
            status, raw = response.status, response.read()
    except HTTPError as exc:
        status, raw = exc.code, exc.read()
    except Exception as exc:
        return 0, {"transport_error": type(exc).__name__}, time.monotonic() - start
    try:
        body = json.loads(raw)
    except ValueError:
        body = {"non_json_bytes": len(raw)}
    return status, body, time.monotonic() - start


def report(label, response):
    status, body, elapsed = response
    code = body.get("error", {}) if isinstance(body, dict) else {}
    code = code.get("code") if isinstance(code, dict) else None
    print(f"{label}: HTTP={status}, rpc_error={code}, elapsed={elapsed:.3f}s")
    return status == 200 and isinstance(body, dict) and "result" in body


def tool(name, args=None, auth=True):
    response = rpc("tools/call", {"name": name, "arguments": args or {}}, auth=auth)
    ok = report(name, response)
    result = response[1].get("result", {})
    if not ok or result.get("isError"):
        return False
    data = result.get("structuredContent")
    if not isinstance(data, dict):
        try:
            data = json.loads(result["content"][0]["text"])
        except (ValueError, KeyError, IndexError, TypeError):
            print("  tool payload could not be parsed")
            return False
    print("  status=", data.get("status", "not_specified"), "version=", data.get("version", "-"))
    return data.get("status") != "error"


def main():
    discover = rpc("server/discover", {"_meta": {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {},
        "io.modelcontextprotocol/clientInfo": {"name": "local-stability-test", "version": "1.0"},
    }}, modern=True)
    report("server/discover (diagnostic only)", discover)
    if discover[0] not in (0, 200):
        # Legacy server response details without echoing URLs or credentials.
        print("  response keys:", list(discover[1]))
    init = rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                              "clientInfo": {"name": "local-stability-test", "version": "1.0"}})
    if not report("initialize", init):
        return 1
    listed = rpc("tools/list")
    if not report("tools/list", listed):
        return 1
    tools = listed[1]["result"].get("tools", [])
    print("Tool count:", len(tools))
    if len(tools) != 22:
        return 1
    names = {t["name"]: t.get("inputSchema", {}) for t in tools}
    expected = {"get_my_profile": set(), "list_my_applications": {"application_status"},
                "search_work24_job_batch": {"page", "page_size", "offset", "exclude_public", "ongoing_only"},
                "get_jobalio_detail_chunk": {"job_id", "offset", "expected_revision"}}
    for name, fields in expected.items():
        if name not in names or set(names[name].get("properties", {})) != fields:
            print("Tool schema mismatch:", name)
            return 1
    unauth = rpc("tools/call", {"name": "get_my_profile", "arguments": {}}, auth=False)
    print("Unauthenticated profile HTTP:", unauth[0])
    if unauth[0] != 401:
        return 1
    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        jobs = [pool.submit(tool, "health_check") for _ in range(6)]
        results = [job.result() for job in jobs]
    print(f"Concurrent health: {sum(results)}/6, wall={time.monotonic()-started:.3f}s")
    if not all(results):
        return 1
    if "--live-reads" in sys.argv:
        # Uses configured test Google account and public Work24 API. No writes.
        started = time.monotonic()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            jobs = [pool.submit(tool, "get_my_profile"), pool.submit(tool, "list_my_applications"),
                    pool.submit(tool, "search_work24_job_batch", {"page":1,"page_size":10,"offset":0,"exclude_public":True,"ongoing_only":True}),
                    pool.submit(tool, "health_check")]
            results = [job.result() for job in jobs]
        print(f"Concurrent live reads: {sum(results)}/4, wall={time.monotonic()-started:.3f}s")
        if not all(results):
            return 1
    print("PASS: local smoke test (server/discover diagnostic is not a pass/fail condition).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
