"""Call a UE MCP tool over the streamable HTTP endpoint, with the JSON built by json, not by string.

The PowerShell version of this client concatenated JSON by hand and cut base64 images out of the raw
response text, which is why a quote or a newline in an argument could break it silently. This keeps
the same command line so every existing caller works unchanged:

    Tools/mcp.py --toolset "EditorToolset.LogsToolset" --tool "GetLogEntries" \
        --args-file Saved/mcp_args.json --out-file Saved/log.txt
    Tools/mcp.py --top list_toolsets

Session handling matches the old script: the id is cached in Saved/ue_mcp_session.txt and a stale id
triggers one re-initialisation. Images in the result are written next to --out-file.

Keep this file ASCII-only; it runs on the engine's bundled Python (Tools/env.sh exports LXJ_PY).
"""

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8000/mcp"
PROTOCOL = "2025-06-18"
ACCEPT = "application/json, text/event-stream"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSION_FILE = os.path.join(ROOT, "Saved", "ue_mcp_session.txt")

LAST_SESSION = None


def post(body, session=None, timeout=900):
    """POST one JSON-RPC message; remember any Mcp-Session-Id the server hands back."""
    global LAST_SESSION
    payload = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": ACCEPT}
    if session:
        headers["Mcp-Session-Id"] = session
    request = urllib.request.Request(URL, data=payload, headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        LAST_SESSION = response.headers.get("Mcp-Session-Id") or LAST_SESSION
        return response.read().decode("utf-8", errors="replace")


def read_session():
    try:
        with open(SESSION_FILE, encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def write_session(session):
    os.makedirs(os.path.dirname(SESSION_FILE), exist_ok=True)
    with open(SESSION_FILE, "w", encoding="utf-8") as handle:
        handle.write(session)


def new_session():
    post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": PROTOCOL, "capabilities": {},
                     "clientInfo": {"name": "lingxujie-tools", "version": "2.0"}}}, timeout=60)
    if not LAST_SESSION:
        raise SystemExit("no Mcp-Session-Id from initialize")
    write_session(LAST_SESSION)
    try:
        post({"jsonrpc": "2.0", "method": "notifications/initialized"}, LAST_SESSION, timeout=30)
    except urllib.error.URLError:
        pass
    return LAST_SESSION


def call(body, session):
    """Send tools/call, re-initialising once when the server no longer knows the session."""
    if not session:
        session = new_session()
    try:
        return post(body, session)
    except urllib.error.HTTPError as error:
        if error.code not in (400, 404):
            raise
        return post(body, new_session())


def unwrap(text):
    """Return the JSON object from either a plain body or a text/event-stream body."""
    stripped = text.lstrip()
    if stripped.startswith("event:") or stripped.startswith("data:"):
        chunks = []
        for line in text.splitlines():
            if line.startswith("data:"):
                chunks.append(line[len("data:"):].strip())
        stripped = "".join(chunks).strip()
    if not stripped:
        return None
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        return None


def find_image(node):
    """Find a base64 image anywhere in a decoded result: {"image": {"data": ..., "mimeType": ...}}.

    Some tools return the picture as an MCP image content item, others (CaptureViewport among them)
    return it as text holding JSON. The PowerShell client handled only the second shape by slicing
    the raw response for '"data"', which broke as soon as an argument contained one. Walking the
    structure handles both without string surgery.
    """
    if isinstance(node, dict):
        mime = node.get("mimeType") or node.get("mime_type") or ""
        data = node.get("data")
        if isinstance(data, str) and len(data) > 256 and (mime.startswith("image/") or "image" in mime):
            return data
        for value in node.values():
            found = find_image(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = find_image(item)
            if found:
                return found
    return None


def main(argv=None):
    # The console on this machine is not always UTF-8 (a GBK console turned a result containing a
    # BOM character into UnicodeEncodeError and swallowed the real error). Force UTF-8 with
    # replacement so printing a result can never fail the call.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

    parser = argparse.ArgumentParser(description="Call a UE MCP tool.")
    parser.add_argument("--toolset", default="")
    parser.add_argument("--tool", default="")
    parser.add_argument("--top", default="")
    parser.add_argument("--args-file", default="")
    parser.add_argument("--out-file", default="")
    # Wrap a Python file as {"code": "<file text>"} for the run_python tool. Doing this here means
    # the code reaches JSON through json.dumps: no shell escaping, no quote games (Tools/uepy.sh).
    parser.add_argument("--code-file", default="")
    arguments = parser.parse_args(argv)

    call_args = {}
    if arguments.code_file:
        path = arguments.code_file
        if not os.path.isabs(path):
            path = os.path.join(ROOT, path)
        # utf-8-sig: files written by PowerShell (Set-Content -Encoding UTF8) carry a BOM, and a BOM
        # at the top of `exec` code is a SyntaxError, not a whitespace character.
        with open(path, encoding="utf-8-sig") as handle:
            call_args = {"code": handle.read()}
    elif arguments.args_file and os.path.exists(arguments.args_file):
        raw = open(arguments.args_file, encoding="utf-8-sig").read().strip()
        if raw:
            try:
                call_args = json.loads(raw)
            except json.JSONDecodeError as error:
                raise SystemExit("args file is not JSON: %s" % error)

    if arguments.top:
        tool_arguments = {"tool_name": arguments.top, "arguments": call_args}
    else:
        if not arguments.toolset or not arguments.tool:
            raise SystemExit("give --toolset and --tool, or --top")
        tool_arguments = {"toolset_name": arguments.toolset, "tool_name": arguments.tool,
                          "arguments": call_args}

    body = {"jsonrpc": "2.0", "id": 42, "method": "tools/call",
            "params": {"name": "call_tool", "arguments": tool_arguments}}

    document = unwrap(call(body, read_session()))
    if document is None:
        print("unparsable response")
        return 1
    if document.get("error"):
        print("MCP error: %s" % json.dumps(document["error"], ensure_ascii=False))
        return 1

    result = document.get("result") or {}
    content = result.get("content") or []
    output = "\n".join(item.get("text", "") for item in content if item.get("type") == "text")

    image = next((item for item in content if item.get("type") == "image"), None)
    payload = None
    if image and image.get("data"):
        payload = image["data"]
    elif arguments.out_file:
        # The tool returned text; it may still hold a base64 picture (CaptureViewport does).
        for candidate in (unwrap(output), None):
            if candidate is None:
                continue
            payload = find_image(candidate)
            if payload:
                break

    if payload and arguments.out_file:
        png = os.path.splitext(arguments.out_file)[0] + ".png"
        target = png if os.path.isabs(png) else os.path.join(ROOT, png)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(base64.b64decode(payload))
        print("image saved: %s" % png)

    if not output:
        output = "(empty result)"
    if arguments.out_file:
        target = arguments.out_file if os.path.isabs(arguments.out_file) \
            else os.path.join(ROOT, arguments.out_file)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(output)
        print("wrote %d chars -> %s" % (len(output), arguments.out_file))
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

