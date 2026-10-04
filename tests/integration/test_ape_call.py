import json
import subprocess
import sys


def run_test():
    proc = subprocess.Popen(
        [sys.executable, "-m", "advanced_prompting_engine"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    # Initialize
    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1.0"},
        },
    }
    proc.stdin.write(json.dumps(init_req) + "\n")
    proc.stdin.flush()
    proc.stdout.readline()  # Read init response

    # Notified initialized
    init_notif = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    proc.stdin.write(json.dumps(init_notif) + "\n")
    proc.stdin.flush()

    # Call tool
    tool_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "create_prompt_basis",
            "arguments": {"intent": "Write a funny bedtime story", "compact": True},
        },
    }
    proc.stdin.write(json.dumps(tool_req) + "\n")
    proc.stdin.flush()

    # It might take a moment to compute
    tool_res = proc.stdout.readline()
    print("Tool Response:", tool_res.strip())

    proc.terminate()


if __name__ == "__main__":
    run_test()
