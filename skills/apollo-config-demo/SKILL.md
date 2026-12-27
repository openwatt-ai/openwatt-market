---
name: apollo-config-demo
description: Example OpenWatt skill querying a local Apollo Config Portal via the declarative `local-apollo` browser-session channel (read-only, auto-redacts secret values). Demonstrates how to bridge legacy web portals to local Coding Agents.
version: 0.1.0
author: openwatt-ai
tags: [apollo, config, example, channel, demo]
---

# apollo-config-demo

Reference example skill demonstrating how OpenWatt exposes a pre-AI web portal (Apache Apollo) to local Coding Agents **without modifying the backend or exporting browser cookies**.

> **Enterprise Note**: `openwatt-ai/openwatt-market` is a public showcase & starter repository. Enterprise teams should fork/create their own private GitHub repository (`openwatt market add https://github.com/<your-org>/<your-market> --private`) and publish internal channels & skills there.

## Prerequisites

1. Start the local Apollo demo portal (from `openwatt-market`):
   ```bash
   ./examples/local-apollo/start-apollo.sh
   ```
2. Open `http://apollo.localhost:8070/signin` in Chrome and log in (`apollo` / `admin`).
3. Confirm the linked `local-apollo` channel permissions inside the OpenWatt Chrome extension (**Channels** tab → **Approve**).

## Commands

```bash
# Check browser session identity through OpenWatt local relay
python3 scripts/apollo_demo.py whoami

# List all Apollo applications
python3 scripts/apollo_demo.py apps

# List available environments & clusters for an app
python3 scripts/apollo_demo.py envs order-service

# Read namespaces & config items (secret keys like password/secret/token are redacted by default)
python3 scripts/apollo_demo.py configs order-service --env DEV --cluster default

# Explicitly unmask sensitive values when required
python3 scripts/apollo_demo.py configs order-service --env DEV --cluster default --show-secrets
```

## Security Guarantees

- **Read-only channel**: `channels/local-apollo.json` approves `GET` on `/user` and `/apps` only; write attempts (`POST`/`PUT`/`DELETE`) are rejected by OpenWatt Relay with `403 FORBIDDEN`.
- **Zero credentials in skill**: The script never reads, stores, or prints `APOLLO_SESSION` cookies; the OpenWatt Chrome extension injects the browser session strictly inside Chrome.
- **Secret masking**: Keys matching `password`, `secret`, `token`, `apikey`, or `private_key` are redacted by default.
