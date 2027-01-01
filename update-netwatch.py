#!/usr/bin/env python3
"""Collect basic macOS networking & security metrics for RunCat Neo."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess

# Where RunCat Neo watches for the JSON "sticky note"
OUTPUT_PATH = Path(__file__).resolve().parent / "netwatch.json"
PING_HOST = "1.1.1.1"
PING_MAX_MS = 200.0   # 200 ms maps to the top (1.0) of the mini line graph
MAX_HISTORY = 30      # How many recent ping points to keep on the graph
PORT_BAR_MAX = 20.0   # Progress bar fills up at 20 listening ports


def run_cmd(args: list[str], timeout: int = 5) -> str:
    """Run a system command safely (no shell=True) and return its text output."""
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return result.stdout
    except (subprocess.SubprocessError, OSError):
        return ""


def get_ping_ms() -> float | None:
    """Ping 1.1.1.1 once and pull out the round-trip time in milliseconds."""
    output = run_cmd(["ping", "-c", "1", "-W", "2000", PING_HOST], timeout=4)
    match = re.search(r"time=([\d.]+)\s*ms", output)
    if not match:
        return None
    return float(match.group(1))


def get_listening_ports_count() -> int:
    """Count unique TCP ports currently listening (owned by your user)."""
    output = run_cmd(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"])
    ports: set[str] = set()
    for line in output.splitlines()[1:]:  # Skip header row
        match = re.search(r":(\d+)\s+\(LISTEN\)$", line)
        if match:
            ports.add(match.group(1))
    return len(ports)


def get_active_connections_count() -> int:
    """Count active ESTABLISHED TCP connections (owned by your user)."""
    output = run_cmd(["lsof", "-nP", "-iTCP", "-sTCP:ESTABLISHED"])
    lines = output.splitlines()[1:]  # Skip header row
    return len(lines)


def get_firewall_state() -> str:
    """Check whether macOS Application Firewall is ON or OFF."""
    output = run_cmd(
        ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getglobalstate"]
    ).lower()
    if "enabled" in output:
        return "ON"
    if "disabled" in output:
        return "OFF"
    return "Unknown"


def load_ping_history() -> list[float]:
    """Read the previous line-graph points from netwatch.json so the graph grows."""
    try:
        existing = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        for item in existing.get("metrics", []):
            if item.get("title", "").startswith("Ping"):
                values = item.get("normalizedValues", [])
                if isinstance(values, list):
                    return [float(v) for v in values if isinstance(v, (int, float))]
    except (OSError, ValueError, TypeError):
        pass
    return []


def clamp01(value: float) -> float:
    """Keep graph/bar values strictly between 0.0 and 1.0 as RunCat requires."""
    return round(min(max(value, 0.0), 1.0), 3)


def main() -> None:
    ping_ms = get_ping_ms()
    listening_ports = get_listening_ports_count()
    active_conns = get_active_connections_count()
    firewall = get_firewall_state()

    history = load_ping_history()
    if ping_ms is not None:
        ping_text = f"{round(ping_ms)} ms"
        bar_text = f"{round(ping_ms)}ms"
        history.append(clamp01(ping_ms / PING_MAX_MS))
    else:
        ping_text = "Offline"
        bar_text = "--"
        history.append(0.0)
    history = history[-MAX_HISTORY:]

    snapshot = {
        "title": "NetWatch",
        "symbol": "network",
        "metricsBarValue": bar_text,
        "metrics": [
            {
                "title": f"Ping ({PING_HOST})",
                "formattedValue": ping_text,
                "normalizedValues": history,
            },
            {
                "title": "Listening Ports",
                "formattedValue": str(listening_ports),
                "normalizedValue": clamp01(listening_ports / PORT_BAR_MAX),
            },
            {
                "title": "Active Connections",
                "formattedValue": str(active_conns),
            },
            {
                "title": "Firewall",
                "formattedValue": firewall,
            },
        ],
        "lastUpdatedDate": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }

    # Atomic write: save to a temp file first, then swap it in cleanly
    tmp_path = OUTPUT_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_path, OUTPUT_PATH)


if __name__ == "__main__":
    main()
