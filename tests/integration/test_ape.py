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

    init_res = proc.stdout.readline()
    print("Init Response:", init_res.strip())

    # Notified initialized
    init_notif = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    proc.stdin.write(json.dumps(init_notif) + "\n")
    proc.stdin.flush()

    # List tools
    tools_req = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
    proc.stdin.write(json.dumps(tools_req) + "\n")
    proc.stdin.flush()

    tools_res = proc.stdout.readline()
    print("Tools Response:", tools_res.strip())

    proc.terminate()


if __name__ == "__main__":
    run_test()
