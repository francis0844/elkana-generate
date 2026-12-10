"""Expose Elkana's new-project command alongside the upstream Layerling MCP tools."""
import json
import subprocess
import sys
import threading

from layerling_app import new_project


NEW_PROJECT = {
    "name": "layerling_new_project",
    "description": (
        "Open a dedicated local editor for this conversation. Pass editorNumber only to reuse this chat's own window. "
        "Returns its editorNumber "
        "and projectId for subsequent tools. Use only after approval for a new design. "
        "For revisions, target the existing project."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {"editorNumber": {"type": "integer", "description": "Existing editor window to reuse."}},
        "additionalProperties": False,
    },
}


def serve(upstream_command):
    upstream = subprocess.Popen(
        upstream_command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8"
    )
    lock = threading.Lock()
    tool_lists = set()
    targeted_tools = set()
    launch_lock = threading.Lock()

    def send(message):
        with lock:
            print(json.dumps(message), flush=True)

    def relay():
        for line in upstream.stdout:
            response = json.loads(line)
            request_id = response.get("id")
            with lock:
                add_tool = request_id in tool_lists
                tool_lists.discard(request_id)
            if add_tool and "tools" in response.get("result", {}):
                tools = response["result"]["tools"]
                with lock:
                    targeted_tools.update(tool["name"] for tool in tools
                                          if "editorNumber" in tool.get("inputSchema", {}).get("properties", {}))
                if not any(tool["name"] == NEW_PROJECT["name"] for tool in tools):
                    tools.append(NEW_PROJECT)
            send(response)

    def launch(request_id, arguments):
        try:
            arguments = {} if arguments is None else arguments
            if not isinstance(arguments, dict) or arguments.keys() - {"editorNumber"}:
                raise ValueError("layerling_new_project only accepts an optional editorNumber.")
            editor_number = arguments.get("editorNumber")
            if "editorNumber" in arguments and type(editor_number) is not int:
                raise ValueError("editorNumber must be an integer.")
            if not launch_lock.acquire(blocking=False):
                raise RuntimeError("Layerling is already opening a new project. Wait for the first call.")
            try:
                editor = new_project(editor_number=editor_number)
            finally:
                launch_lock.release()
            content = {"editor": editor, "editorNumber": editor["editorNumber"], "projectId": editor["projectId"]}
            result = {"content": [{"type": "text", "text": json.dumps(content)}]}
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            result = {"content": [{"type": "text", "text": str(error)}], "isError": True}
        send({"jsonrpc": "2.0", "id": request_id, "result": result})

    reader = threading.Thread(target=relay, daemon=True)
    reader.start()
    try:
        for line in sys.stdin:
            request = json.loads(line)
            method = request.get("method")
            params = request.get("params") or {}
            if method == "tools/call" and params.get("name") == NEW_PROJECT["name"] and "id" in request:
                threading.Thread(
                    target=launch, args=(request["id"], params.get("arguments")), daemon=True
                ).start()
                continue
            if (method == "tools/call" and params.get("name") in targeted_tools
                    and params.get("name") != "layerling_list_editors"
                    and not (params.get("arguments") or {}).get("editorNumber")):
                send({"jsonrpc": "2.0", "id": request.get("id"), "result": {"isError": True,
                      "content": [{"type": "text", "text": "Pass this chat's verified editorNumber."}]}})
                continue
            if method == "tools/list" and "id" in request:
                with lock:
                    tool_lists.add(request["id"])
            upstream.stdin.write(line)
            upstream.stdin.flush()
    finally:
        upstream.stdin.close()
        try:
            upstream.wait(timeout=2)
        except subprocess.TimeoutExpired:
            upstream.kill()
            upstream.wait()
        reader.join(timeout=2)


if __name__ == "__main__":
    serve(sys.argv[1:])
