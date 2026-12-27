#!/usr/bin/env python3
"""Validates skills/ and channels/ in openwatt-market and rebuilds registry.json."""

from __future__ import annotations

import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
SECRET_PATTERNS = [
    re.compile(r"\bghp_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{32,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]
FORBIDDEN_CHANNEL_KEYS = {
    "eval",
    "script",
    "code",
    "password",
    "passwd",
    "secret",
    "cookie",
    "accesstoken",
    "tokenid",
    "authorization",
}


def parse_frontmatter(md_text: str) -> dict[str, object]:
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", md_text)
    if not m:
        return {}
    out: dict[str, object] = {}
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if not kv:
            continue
        key = kv.group(1)
        val = kv.group(2).strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            out[key] = [s.strip().strip('"').strip("'") for s in inner.split(",") if s.strip()]
        else:
            out[key] = val.strip('"').strip("'")
    return out


def scan_forbidden_keys(obj: object, path: str = "$") -> list[str]:
    if isinstance(obj, list):
        hits: list[str] = []
        for idx, item in enumerate(obj):
            hits.extend(scan_forbidden_keys(item, f"{path}[{idx}]"))
        return hits
    if isinstance(obj, dict):
        hits = []
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_CHANNEL_KEYS:
                hits.append(f"{path}.{k}")
            hits.extend(scan_forbidden_keys(v, f"{path}.{k}"))
        return hits
    return []


def main() -> int:
    errors: list[str] = []
    skills: list[dict[str, object]] = []
    channels: list[dict[str, object]] = []

    skills_dir = ROOT / "skills"
    if skills_dir.exists():
        for d in sorted(skills_dir.iterdir()):
            if not d.is_dir():
                continue
            if not SKILL_NAME_RE.match(d.name):
                errors.append(f"skills/{d.name}: folder name must match {SKILL_NAME_RE.pattern}")
            md_path = d / "SKILL.md"
            if not md_path.exists():
                errors.append(f"skills/{d.name}: missing SKILL.md")
                continue
            for f in d.rglob("*"):
                if f.is_file() and f.stat().st_size < 512 * 1024:
                    txt = f.read_text(encoding="utf-8", errors="ignore")
                    for pat in SECRET_PATTERNS:
                        if pat.search(txt):
                            errors.append(f"{f.relative_to(ROOT)}: potential secret detected")
            fm = parse_frontmatter(md_path.read_text(encoding="utf-8"))
            if fm.get("name") != d.name:
                errors.append(f"skills/{d.name}/SKILL.md: frontmatter name must match folder name")
            meta: dict[str, object] = {}
            if (d / "openwatt.json").exists():
                meta = json.loads((d / "openwatt.json").read_text(encoding="utf-8"))
            entry: dict[str, object] = {
                "name": d.name,
                "title": fm.get("title") or d.name,
                "description": fm.get("description") or "",
                "version": meta.get("version") or fm.get("version") or "1.0.0",
                "path": f"skills/{d.name}",
            }
            if fm.get("author"):
                entry["author"] = fm["author"]
            if fm.get("tags"):
                entry["tags"] = fm["tags"]
            if meta.get("authChannel"):
                entry["authChannel"] = meta["authChannel"]
            skills.append(entry)

    channels_dir = ROOT / "channels"
    if channels_dir.exists():
        for f in sorted(channels_dir.glob("*.json")):
            spec = json.loads(f.read_text(encoding="utf-8"))
            bad_keys = scan_forbidden_keys(spec)
            if bad_keys:
                errors.append(f"channels/{f.name}: forbidden keys {bad_keys}")
            hosts = spec.get("allowedHosts", [])
            if not hosts or any(
                "*" in h or h.startswith("127.") or h.startswith("169.254.") or h in {"localhost", "0.0.0.0", "::1"}
                for h in hosts
            ):
                errors.append(f"channels/{f.name}: forbidden wildcard, loopback, or metadata host")
            methods = spec.get("security", {}).get("allowedMethods", ["GET"])
            channels.append(
                {
                    "id": spec["id"],
                    "name": spec.get("name", spec["id"]),
                    "version": spec.get("version", "1.0.0"),
                    "authKind": spec.get("transport", {}).get("type", "cookie-relay"),
                    "allowedHosts": hosts,
                    "hasWrite": any(m != "GET" for m in methods),
                    "path": f"channels/{f.name}",
                }
            )

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    registry = {
        "schemaVersion": 1,
        "market": {
            "name": "OpenWatt Official Market",
            "description": "Official decentralized GitHub Skill & Channel Marketplace for OpenWatt",
        },
        "updatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "skills": skills,
        "channels": channels,
    }
    (ROOT / "registry.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Built registry.json ({len(skills)} skill(s), {len(channels)} channel(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
