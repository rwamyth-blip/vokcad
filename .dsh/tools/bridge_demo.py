"""Drive the running CADCraft desktop app over its MCP bridge.

Usage: python bridge_demo.py <out.png>
"""

import base64
import json
import subprocess
import sys
import threading
import time

OUT = sys.argv[1] if len(sys.argv) > 1 else "bridge_render.png"

proc = subprocess.Popen(
    ["cadcraft-cli", "mcp", "--connect", "127.0.0.1:7979"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    encoding="utf-8",
    bufsize=1,
)


def drain():
    for line in proc.stderr:
        sys.stderr.write("[bridge] " + line)


threading.Thread(target=drain, daemon=True).start()

_id = 0


def rpc(method, params=None, timeout=30.0):
    global _id
    _id += 1
    want = _id
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": want, "method": method, "params": params or {}}) + "\n")
    proc.stdin.flush()
    deadline = time.time() + timeout
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("server closed the connection")
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        if msg.get("id") == want:
            if "error" in msg:
                raise RuntimeError("%s -> %s" % (method, msg["error"]))
            return msg.get("result", {})
    raise TimeoutError(method)


def call(tool, args=None, timeout=120.0):
    return rpc("tools/call", {"name": tool, "arguments": args or {}}, timeout=timeout)


def text_of(result):
    out = []
    for item in result.get("content", []):
        if item.get("type") == "text":
            out.append(item.get("text", ""))
    return "\n".join(out)


def main():
    init = rpc(
        "initialize",
        {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "dsh-bridge-demo", "version": "1.0"},
        },
    )
    print("server :", (init.get("serverInfo") or {}).get("name"), (init.get("serverInfo") or {}).get("version"))
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}) + "\n")
    proc.stdin.flush()

    tools = rpc("tools/list").get("tools", [])
    print("tools  :", ", ".join(t["name"] for t in tools))

    before = json.loads(text_of(call("inspect_drawing", {"entities": False})))
    print("\nBEFORE  title=%s entities=%s counts=%s"
          % (before.get("title"), before.get("entityCount"), before.get("counts")))

    # Draw into the live window with AutoCAD-style input.
    print("\nDRAW    rectang + circle + line (command_line)")
    for line in ["rectang 10,10 130,90", "circle 70,50 25", "line 10,50 130,50"]:
        res = call("command_line", {"text": line})
        print("   ", line, "->", res.get("prompt"), res.get("error") or "")

    after = json.loads(text_of(call("inspect_drawing", {"entities": False})))
    print("\nAFTER   entities=%s counts=%s" % (after.get("entityCount"), after.get("counts")))
    print("        extents=%s" % (after.get("extents"),))

    res = call("render", {"width": 1400})
    saved = 0
    for item in res.get("content", []):
        if item.get("type") == "image":
            raw = base64.b64decode(item["data"])
            with open(OUT, "wb") as fh:
                fh.write(raw)
            saved = len(raw)
            print("\nRENDER  saved %s (%d bytes, %s)" % (OUT, saved, item.get("mimeType")))
        elif item.get("type") == "text":
            print("RENDER  ", item.get("text", "")[:200])
    proc.kill()
    return 0 if saved else 1


if __name__ == "__main__":
    sys.exit(main())
