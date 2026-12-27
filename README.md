<div align="center">

# 🏪 OpenWatt Official Market

**Official default GitHub Skill & Declarative Channel Marketplace for [OpenWatt](https://github.com/openwatt-ai/openwatt)**

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL--3.0-blue.svg)](./LICENSE)
[![OpenWatt](https://img.shields.io/badge/OpenWatt-openwatt--ai%2Fopenwatt-2563eb.svg)](https://github.com/openwatt-ai/openwatt)

**English** | [简体中文](./README.zh-CN.md)

</div>

![OpenWatt Architecture](./docs/assets/architecture.jpg)

---

## Overview

`openwatt-ai/openwatt-market` is the official **showcase & starter template marketplace** pre-configured as `official` in OpenWatt.

> **For Enterprise Teams**: Treat this repository as a reference example and template. Organizations should fork or create their own **private GitHub / GitHub Enterprise repository** (`openwatt market add https://github.com/<your-org>/<your-market> --id corp --private`) to host internal custom channels and business skills privately.

### Featured End-to-End Example: Local Apache Apollo Portal

Want to see how OpenWatt turns a pre-AI web console into a local Agent skill with zero backend changes?

- **Walkthrough & Local Launcher**: [`examples/local-apollo/README.md`](./examples/local-apollo/README.md) (`./examples/local-apollo/start-apollo.sh`, zero-dependency Python mode + optional Docker mode)
- **Declarative Channel**: [`channels/local-apollo.json`](./channels/local-apollo.json) (read-only `cookie-relay` for `apollo.localhost:8070`, zero credentials)
- **Companion Skill**: [`skills/apollo-config-demo/`](./skills/apollo-config-demo/SKILL.md) (queries apps, envs & configs with automatic secret redaction)

## Repository Layout

```text
.
├─ registry.json                        # Auto-generated index of all skills & channels
├─ skills/<skill-name>/
│   ├─ SKILL.md                         # Required YAML frontmatter: name, description, version
│   ├─ openwatt.json                    # Optional: { "version": "1.0.0", "authChannel": "<channel-id>" }
│   └─ scripts/                         # Optional CLI scripts + __tests__/
├─ channels/<channel-id>.json           # Optional zero-credential AuthChannelSpec v1 JSON
├─ scripts/build-registry.py            # Local & CI validator + registry.json builder
└─ .github/workflows/build-registry.yml # Validates PRs & updates registry.json on merge
```

## Browse & Install

```bash
openwatt market search --refresh
openwatt market install openwatt-hello --market official
```

## Contribute a Skill or Channel (Fork + Pull Request)

```bash
# Authenticate once with GitHub CLI
gh auth login

# Validate locally and open a Pull Request automatically
openwatt market publish ./my-skill --to official

# Include a local zero-credential declarative channel spec alongside your skill
openwatt market publish ./my-skill --to official --channel my-channel
```

### Security & Quality Gate (Enforced by CI)

1. **Zero secrets**: Never commit tokens, cookies, passwords, `.env` files, or private keys.
2. **Concrete hosts only**: Declarative channels under `channels/` MUST NOT contain wildcard hosts (`*`), `localhost`, loopback (`127.*`), or cloud metadata IPs (`169.254.*`).
3. **Strict naming**: `SKILL.md` frontmatter `name` MUST match its directory name (`^[a-z0-9][a-z0-9-]{1,62}$`).

## License

Licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see [LICENSE](./LICENSE). For closed-source commercial licensing inquiries, please contact the maintainers.
