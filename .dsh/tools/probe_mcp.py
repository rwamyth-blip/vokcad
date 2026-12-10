"""Probe a stdio MCP server: initialize -> tools/list -> report.

Usage: python probe_mcp.py <command> [args...]
"""

import json
import subprocess
import sys
import threading
import time


def send(proc, payload):
    proc.stdin.write(json.dumps(payload) + "\n")
    proc.stdin.flush()


def main():
    cmd = sys.argv[1:]
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1,
    )

    def drain_err():
        for line in proc.stderr:
            sys.stderr.write("[server stderr] " + line)

    threading.Thread(target=drain_err, daemon=True).start()

    def read_reply(want_id, timeout=20.0):
        deadline = time.time() + timeout
        while time.time() < deadline:
            line = proc.stdout.readline()
            if not line:
                return None
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                print("[non-json]", line[:200])
                continue
            if msg.get("id") == want_id:
                return msg
        return None

    send(
        proc,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "dsh-probe", "version": "1.0"},
            },
        },
    )
    reply = read_reply(1)
    if reply is None:
        print("RESULT: no initialize reply (server exited with %r)" % proc.poll())
        proc.kill()
        return 1
    print("initialize ->", json.dumps(reply.get("result", reply))[:400])

    send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
    send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    reply = read_reply(2)
    if reply is None:
        print("RESULT: no tools/list reply")
        proc.kill()
        return 1

    tools = reply.get("result", {}).get("tools", [])
    print("tools (%d):" % len(tools))
    for tool in tools:
        desc = (tool.get("description") or "").replace("\n", " ")[:90]
        print("  - %-22s %s" % (tool.get("name"), desc))

    proc.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
