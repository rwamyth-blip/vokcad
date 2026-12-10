"""Call one MCP tool on the running CADCraft app and save an image result.

Usage: python bridge_call.py <tool> <json-args> <out-image-or-"-">
"""

import base64
import json
import subprocess
import sys
import threading
import time

tool = sys.argv[1]
if len(sys.argv) > 2:
    raw = sys.argv[2]
    args = json.load(open(raw[5:], encoding="utf-8-sig")) if raw.startswith("file:") else json.loads(raw)
else:
    args = {}
out = sys.argv[3] if len(sys.argv) > 3 else "-"

proc = subprocess.Popen(
    ["cadcraft-cli", "mcp", "--connect", "127.0.0.1:7979"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    encoding="utf-8",
    bufsize=1,
)
threading.Thread(target=lambda: [sys.stderr.write("[bridge] " + l) for l in proc.stderr], daemon=True).start()


def rpc(method, params=None, want=None, timeout=90.0):
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": want, "method": method, "params": params or {}}) + "\n")
    proc.stdin.flush()
    deadline = time.time() + timeout
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("closed")
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg.get("id") == want:
            if "error" in msg:
                raise RuntimeError(msg["error"])
            return msg.get("result", {})
    raise TimeoutError(method)


rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "dsh", "version": "1"}}, want=1)
proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}) + "\n")
proc.stdin.flush()

res = rpc("tools/call", {"name": tool, "arguments": args}, want=2)
saved = 0
for item in res.get("content", []):
    if item.get("type") == "image":
        raw = base64.b64decode(item["data"])
        if out != "-":
            open(out, "wb").write(raw)
            saved = len(raw)
            print("saved %s (%d bytes, %s)" % (out, saved, item.get("mimeType")))
        else:
            print("image (%d bytes, %s)" % (len(raw), item.get("mimeType")))
    elif item.get("type") == "text":
        print(item.get("text", "")[:600])
proc.kill()
