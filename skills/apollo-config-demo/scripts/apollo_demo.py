#!/usr/bin/env python3
"""Example OpenWatt skill CLI querying local Apollo Portal through the `local-apollo` custom channel."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_RELAY_PORT = 27431
RELAY_HOST = "127.0.0.1"
AGENT_HEADER = "X-OpenWatt-Agent"
CHANNEL_ID = "local-apollo"

SENSITIVE_KEY_RE = re.compile(
    r"(?:password|passwd|secret|token|apikey|api_key|private_?key|credential)",
    re.IGNORECASE,
)


def resolve_relay_port(config_dir: str | None = None) -> int:
    env_port = os.environ.get("OPENWATT_PORT", "").strip()
    if env_port.isdigit():
        val = int(env_port)
        if 1024 <= val <= 65535:
            return val

    base = Path(config_dir or os.environ.get("OPENWATT_CONFIG_DIR") or (Path.home() / ".openwatt"))
    cfg_path = base / "config.json"
    if cfg_path.exists():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            port = data.get("relay", {}).get("port")
            if isinstance(port, int) and 1024 <= port <= 65535:
                return port
        except (OSError, ValueError):
            pass

    return DEFAULT_RELAY_PORT


def mask_value(value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:8]
    return f"<redacted:len={len(value)}:sha={digest}>"


def redact_apollo_namespaces(namespaces: list[dict[str, Any]], show_secrets: bool = False) -> list[dict[str, Any]]:
    if show_secrets:
        return namespaces
    out: list[dict[str, Any]] = []
    for ns in namespaces:
        ns_copy = dict(ns)
        items = ns.get("items")
        if isinstance(items, list):
            safe_items = []
            for entry in items:
                entry_copy = dict(entry)
                item = entry_copy.get("item")
                if isinstance(item, dict):
                    item_copy = dict(item)
                    key = str(item_copy.get("key", ""))
                    val = item_copy.get("value")
                    if SENSITIVE_KEY_RE.search(key) and isinstance(val, str) and val:
                        item_copy["value"] = mask_value(val)
                    entry_copy["item"] = item_copy
                safe_items.append(entry_copy)
            ns_copy["items"] = safe_items
        out.append(ns_copy)
    return out


def call_apollo_channel(path: str, port: int | None = None) -> tuple[int, dict[str, Any]]:
    target_port = port or resolve_relay_port()
    url = f"http://{RELAY_HOST}:{target_port}/api/channels/{CHANNEL_ID}/request"
    payload = json.dumps({"method": "GET", "path": path}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={AGENT_HEADER: "1", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = {"success": False, "error": {"code": "HTTP_ERROR", "message": raw}}
        return err.code, parsed
    except urllib.error.URLError as err:
        return 0, {
            "success": False,
            "error": {
                "code": "PROXY_DOWN",
                "message": f"Cannot reach OpenWatt relay at http://{RELAY_HOST}:{target_port}: {err.reason}",
                "hint": "Run `openwatt start` first.",
            },
        }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="apollo_demo.py",
        description="Read-only Apollo Portal CLI backed by OpenWatt `local-apollo` custom channel",
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("whoami", help="Verify current Apollo Portal browser login")
    sub.add_parser("apps", help="List applications in local Apollo Portal")

    envs_p = sub.add_parser("envs", help="List environments and clusters for an application")
    envs_p.add_argument("app_id", help="Apollo AppId, e.g. order-service")

    cfg_p = sub.add_parser("configs", help="Read namespaces and config items for an app/env/cluster")
    cfg_p.add_argument("app_id", help="Apollo AppId, e.g. order-service")
    cfg_p.add_argument("--env", default="DEV", help="Environment name (default: DEV)")
    cfg_p.add_argument("--cluster", default="default", help="Cluster name (default: default)")
    cfg_p.add_argument("--show-secrets", action="store_true", help="Do not redact sensitive keys")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cmd == "whoami":
        api_path = "/user"
    elif args.cmd == "apps":
        api_path = "/apps"
    elif args.cmd == "envs":
        app_id = urllib.parse.quote(args.app_id, safe="")
        api_path = f"/apps/{app_id}/navtree"
    elif args.cmd == "configs":
        app_id = urllib.parse.quote(args.app_id, safe="")
        env = urllib.parse.quote(args.env.upper(), safe="")
        cluster = urllib.parse.quote(args.cluster, safe="")
        api_path = f"/apps/{app_id}/envs/{env}/clusters/{cluster}/namespaces"
    else:
        return 2

    status, res = call_apollo_channel(api_path)
    if status == 0 or not res.get("success"):
        err = res.get("error", {}) if isinstance(res, dict) else {}
        code = err.get("code", "ERROR")
        msg = err.get("message", "Unknown error")
        hint = err.get("hint", "")
        if code == "CHANNEL_PENDING_CONFIRM":
            hint = "Open the OpenWatt Chrome extension -> Channels tab -> approve `local-apollo` host permissions."
        elif code == "LOGIN_EXPIRED":
            hint = "Open http://apollo.localhost:8070/signin in Chrome and sign in (apollo / admin), then retry."
        print(json.dumps({"ok": False, "code": code, "message": msg, "hint": hint}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    body = res.get("data", {}).get("body")
    if args.cmd == "configs" and isinstance(body, list):
        body = redact_apollo_namespaces(body, show_secrets=args.show_secrets)

    print(json.dumps(body, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
