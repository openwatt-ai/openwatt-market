# End-to-End Example: Expose Local Apollo Portal to Local AI Agents via OpenWatt

> **English** | [简体中文](./README.zh-CN.md)

This walkthrough demonstrates the core mission of **OpenWatt**: taking a pre-AI web portal (Apache Apollo Config Portal) that only has browser cookie auth and exposing its capabilities to your local Coding Agents **without modifying backend code or exporting raw cookies**.

> **Enterprise Note**: `openwatt-ai/openwatt-market` is a public showcase & starter template. Enterprise teams should create their own private GitHub repository (`openwatt market add https://github.com/<your-org>/<your-market> --private`) and publish internal channels & skills there.

---

## Step 0: Start the Local Apollo Portal

Choose either the **zero-dependency instant portal** (Python 3, starts in <1s) or real **Apache Apollo Docker QuickStart**:

```bash
# Instant mode (recommended for quick tryout, requires Python 3 only)
./examples/local-apollo/start-apollo.sh

# Or real Apache Apollo QuickStart via Docker Compose
./examples/local-apollo/start-apollo.sh --docker
```

Open **`http://apollo.localhost:8070/signin`** in Chrome and sign in with `apollo` / `admin`.

> Why `apollo.localhost:8070` instead of `127.0.0.1:8070`?
> Per RFC 6761, `*.localhost` resolves locally to `127.0.0.1` with zero `/etc/hosts` edits (and works even under Clash/Fake-IP proxies), while keeping OpenWatt's SSRF guard strictly blocking bare `127.0.0.1` / `localhost` / `169.254.*` hosts.

---

## Path A: Try the Pre-Built Example Directly from Market

```bash
# 1. Make sure OpenWatt local relay is running on 127.0.0.1:27431
openwatt start

# 2. Install `apollo-config-demo` from the official showcase market
#    OpenWatt automatically fetches the linked `channels/local-apollo.json` as `pending_confirm`
openwatt market search --refresh
openwatt market install apollo-config-demo --market official
```

3. Open the **OpenWatt Chrome extension** → **Channels** tab → click **Approve (`核准权限`)** on `Local Apollo Portal (Demo)` to verify `apollo.localhost:8070` (`GET` only) and grant Chrome `optional_host_permissions`.
4. Query Apollo from your terminal or any local Coding Agent (Claude Code / Codex / Cursor / Antigravity / etc.):

```bash
python3 ~/.openwatt/markets/official/apollo-config-demo/scripts/apollo_demo.py whoami
python3 ~/.openwatt/markets/official/apollo-config-demo/scripts/apollo_demo.py apps
python3 ~/.openwatt/markets/official/apollo-config-demo/scripts/apollo_demo.py configs order-service --env DEV
```

Notice that `db.password` is automatically masked as `<redacted:len=...:sha=...>` unless `--show-secrets` is passed, and any write attempt (`POST`/`PUT`/`DELETE`) is blocked by the `GET`-only channel!

---

## Path B: Build Your Own Channel & Skill from Scratch (Record → Draft → Publish)

Use this exact workflow to onboard **any internal enterprise web system** into your company's private GitHub Market:

1. **Create your enterprise private market repo** (fork or copy `openwatt-ai/openwatt-market`), then connect it:
   ```bash
   openwatt market add https://github.com/<your-org>/<your-market> --id corp --private
   ```
2. **Record the legacy portal in Chrome**:
   - Sign out of `http://apollo.localhost:8070`, open the **OpenWatt Chrome extension → Recorder** tab, select the tab, and click **Start Recording**.
   - Sign in (`apollo` / `admin`), click `order-service` and `DEV` to trigger real API calls, then click **Stop**.
3. **Inspect the 3-layer redacted recording & draft a zero-credential channel**:
   ```bash
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py summary latest
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py endpoints latest
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py draft-channel latest \
     --id local-apollo --methods GET -o /tmp/local-apollo.json
   ```
4. **Import & approve the drafted channel**:
   ```bash
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py import-channel /tmp/local-apollo.json
   ```
   Approve `local-apollo` in the extension **Channels** tab.
5. **Create your Skill** (using [`skills/apollo-config-demo`](../../skills/apollo-config-demo) as reference — `SKILL.md` + `openwatt.json` with `"authChannel": "local-apollo"` + `scripts/` + `__tests__/`).
6. **Publish both the Skill and Channel to your enterprise GitHub Market**:
   ```bash
   openwatt market publish ./skills/apollo-config-demo --to corp --channel local-apollo
   ```
   Teammates can now install both with a single command (`openwatt market install apollo-config-demo --market corp`)!

---

## Clean Up

```bash
./examples/local-apollo/start-apollo.sh --stop
```
