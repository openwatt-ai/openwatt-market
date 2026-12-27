#!/usr/bin/env python3
"""Zero-dependency local Apache Apollo Portal demo server for OpenWatt.

Runs on 127.0.0.1:8070 (visit http://apollo.localhost:8070 in Chrome).
Implements:
- HttpOnly cookie session login (/signin, POST /api/login, POST /api/logout)
  Default demo credentials: apollo / admin
- Authentic Apollo Portal REST endpoints:
  - GET /user
  - GET /apps
  - GET /apps/<appId>/navtree
  - GET /apps/<appId>/envs/<env>/clusters/<cluster>/namespaces
- Interactive Web UI making real fetch() calls so OpenWatt Chrome CDP Recorder
  can capture the full login + browse workflow end-to-end.
"""

from __future__ import annotations

import argparse
import http.cookies
import json
import secrets
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

DEMO_USER = "apollo"
DEMO_PASS = "admin"
SESSION_COOKIE = "APOLLO_SESSION"

ACTIVE_SESSIONS: dict[str, dict[str, str]] = {}

DEMO_APPS: list[dict[str, Any]] = [
    {
        "appId": "order-service",
        "name": "Order Service",
        "orgId": "commerce",
        "orgName": "Commerce Platform",
        "ownerName": "apollo",
        "ownerEmail": "apollo@example.com",
    },
    {
        "appId": "payment-gateway",
        "name": "Payment Gateway",
        "orgId": "fintech",
        "orgName": "Payments",
        "ownerName": "apollo",
        "ownerEmail": "apollo@example.com",
    },
    {
        "appId": "sample-app",
        "name": "Sample App",
        "orgId": "demo",
        "orgName": "Demo Org",
        "ownerName": "apollo",
        "ownerEmail": "apollo@example.com",
    },
]

DEMO_CONFIGS: dict[str, dict[str, list[dict[str, Any]]]] = {
    "order-service": {
        "DEV": [
            {
                "baseInfo": {"appId": "order-service", "clusterName": "default", "namespaceName": "application"},
                "items": [
                    {"item": {"key": "http.timeout.ms", "value": "3000", "comment": "Upstream timeout"}},
                    {"item": {"key": "feature.checkout.v2", "value": "true", "comment": "Enable new checkout flow"}},
                    {"item": {"key": "db.host", "value": "mysql-dev.internal:3306", "comment": "Dev database"}},
                    {"item": {"key": "db.password", "value": "demo_dev_password_2026", "comment": "Redacted by default in skill"}},
                ],
            }
        ],
        "PRO": [
            {
                "baseInfo": {"appId": "order-service", "clusterName": "default", "namespaceName": "application"},
                "items": [
                    {"item": {"key": "http.timeout.ms", "value": "1500", "comment": "Strict prod timeout"}},
                    {"item": {"key": "feature.checkout.v2", "value": "false", "comment": "Gradual rollout"}},
                    {"item": {"key": "db.password", "value": "demo_prod_password_9999", "comment": "Redacted by default"}},
                ],
            }
        ],
    },
    "payment-gateway": {
        "DEV": [
            {
                "baseInfo": {"appId": "payment-gateway", "clusterName": "default", "namespaceName": "application"},
                "items": [
                    {"item": {"key": "retry.maxAttempts", "value": "3", "comment": "Max payment retries"}},
                    {"item": {"key": "webhook.api_secret", "value": "demo_webhook_secret_abc", "comment": "Redacted by default"}},
                ],
            }
        ],
    },
    "sample-app": {
        "DEV": [
            {
                "baseInfo": {"appId": "sample-app", "clusterName": "default", "namespaceName": "application"},
                "items": [
                    {"item": {"key": "greeting.message", "value": "Hello from local Apollo + OpenWatt!", "comment": "Demo key"}},
                    {"item": {"key": "cache.ttl.seconds", "value": "120", "comment": "Cache TTL"}},
                ],
            }
        ],
    },
}

SIGNIN_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Local Apollo Portal - Sign In</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #f1f5f9; display: grid; place-items: center; min-height: 100vh; margin: 0; color: #0f172a; }
    .card { background: #fff; padding: 28px; border-radius: 16px; border: 1px solid #e2e8f0; width: 340px; box-shadow: 0 10px 25px rgba(15,23,42,.06); }
    h1 { font-size: 18px; margin: 0 0 6px; }
    p { font-size: 13px; color: #64748b; margin: 0 0 18px; }
    label { display: block; font-size: 12px; font-weight: 600; margin-bottom: 4px; }
    input { width: 100%; box-sizing: border-box; padding: 9px 10px; border: 1px solid #cbd5e1; border-radius: 8px; margin-bottom: 12px; font-size: 13px; }
    button { width: 100%; padding: 10px; border: none; border-radius: 8px; background: #2563eb; color: #fff; font-weight: 600; cursor: pointer; font-size: 13px; }
    .err { color: #dc2626; font-size: 12px; margin-top: 10px; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Local Apollo Portal (Demo)</h1>
    <p>Demo account: <code>apollo</code> / <code>admin</code></p>
    <form id="loginForm">
      <label>Username</label>
      <input id="username" value="apollo" required />
      <label>Password</label>
      <input id="password" type="password" value="admin" required />
      <button type="submit">Sign In</button>
      <div id="err" class="err"></div>
    </form>
  </div>
  <script>
    document.getElementById("loginForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const res = await fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: document.getElementById("username").value,
          password: document.getElementById("password").value
        })
      });
      if (res.ok) location.href = "/";
      else document.getElementById("err").textContent = "Invalid credentials (use apollo / admin)";
    });
  </script>
</body>
</html>
"""

DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Local Apollo Portal (OpenWatt Demo)</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #f8fafc; margin: 0; color: #0f172a; }
    header { background: #fff; border-bottom: 1px solid #e2e8f0; padding: 14px 24px; display: flex; align-items: center; justify-content: space-between; }
    main { max-width: 960px; margin: 24px auto; padding: 0 20px; display: grid; grid-template-columns: 260px 1fr; gap: 16px; }
    .panel { background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 16px; }
    .app-btn { display: block; width: 100%; text-align: left; padding: 9px 12px; margin-bottom: 8px; border: 1px solid #e2e8f0; border-radius: 10px; background: #f8fafc; cursor: pointer; font-weight: 600; }
    .app-btn.active { border-color: #2563eb; background: #eff6ff; color: #1d4ed8; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
    th, td { text-align: left; padding: 8px; border-bottom: 1px solid #e2e8f0; }
    code { font-family: ui-monospace, Menlo, monospace; }
    .pill { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 12px; border: 1px solid #cbd5e1; background: #fff; cursor: pointer; margin-right: 6px; }
    .pill.active { background: #2563eb; color: #fff; border-color: #2563eb; }
  </style>
</head>
<body>
  <header>
    <div><strong>Local Apollo Config Portal</strong> · <span id="userLabel">loading...</span></div>
    <button id="logoutBtn" class="pill">Sign Out</button>
  </header>
  <main>
    <section class="panel">
      <h3 style="margin-top:0">Applications</h3>
      <div id="appsList"></div>
    </section>
    <section class="panel">
      <div id="envBar"></div>
      <div id="configTable">Select an application to inspect namespaces.</div>
    </section>
  </main>
  <script>
    let currentApp = null;
    let currentEnv = "DEV";

    async function loadUser() {
      const res = await fetch("/user");
      if (res.status === 401) { location.href = "/signin"; return false; }
      const u = await res.json();
      document.getElementById("userLabel").textContent = `${u.name} (${u.userId})`;
      return true;
    }

    async function loadApps() {
      const apps = await (await fetch("/apps")).json();
      const box = document.getElementById("appsList");
      box.innerHTML = "";
      apps.forEach((a, idx) => {
        const btn = document.createElement("button");
        btn.className = "app-btn";
        btn.textContent = `${a.appId} (${a.orgName})`;
        btn.onclick = () => selectApp(a.appId, btn);
        box.appendChild(btn);
        if (idx === 0) selectApp(a.appId, btn);
      });
    }

    async function selectApp(appId, btnEl) {
      currentApp = appId;
      document.querySelectorAll(".app-btn").forEach((b) => b.classList.remove("active"));
      btnEl.classList.add("active");
      const nav = await (await fetch(`/apps/${encodeURIComponent(appId)}/navtree`)).json();
      const envs = nav.map((n) => n.env);
      currentEnv = envs[0] || "DEV";
      renderEnvBar(envs);
      await loadConfigs();
    }

    function renderEnvBar(envs) {
      const bar = document.getElementById("envBar");
      bar.innerHTML = "";
      envs.forEach((env) => {
        const b = document.createElement("button");
        b.className = `pill ${env === currentEnv ? "active" : ""}`;
        b.textContent = env;
        b.onclick = () => { currentEnv = env; renderEnvBar(envs); loadConfigs(); };
        bar.appendChild(b);
      });
    }

    async function loadConfigs() {
      const data = await (await fetch(`/apps/${encodeURIComponent(currentApp)}/envs/${encodeURIComponent(currentEnv)}/clusters/default/namespaces`)).json();
      const items = (data[0] && data[0].items) || [];
      document.getElementById("configTable").innerHTML = `
        <table>
          <thead><tr><th>Key</th><th>Value</th><th>Comment</th></tr></thead>
          <tbody>
            ${items.map((x) => `<tr><td><code>${x.item.key}</code></td><td><code>${x.item.value}</code></td><td>${x.item.comment || ""}</td></tr>`).join("")}
          </tbody>
        </table>`;
    }

    document.getElementById("logoutBtn").onclick = async () => {
      await fetch("/api/logout", { method: "POST" });
      location.href = "/signin";
    };

    loadUser().then((ok) => { if (ok) loadApps(); });
  </script>
</body>
</html>
"""


class ApolloDemoHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        pass  # Keep stdout clean

    def _send_json(self, status: int, body: Any, extra_headers: dict[str, str] | None = None) -> None:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, status: int, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _get_session_user(self) -> dict[str, str] | None:
        cookie_hdr = self.headers.get("Cookie", "")
        jar = http.cookies.SimpleCookie()
        jar.load(cookie_hdr)
        morsel = jar.get(SESSION_COOKIE)
        if not morsel:
            return None
        return ACTIVE_SESSIONS.get(morsel.value)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/health":
            self._send_json(200, {"status": "UP", "service": "local-apollo-demo"})
            return
        if path == "/signin":
            self._send_html(200, SIGNIN_HTML)
            return
        if path == "/":
            if not self._get_session_user():
                self.send_response(302)
                self.send_header("Location", "/signin")
                self.end_headers()
                return
            self._send_html(200, DASHBOARD_HTML)
            return

        user = self._get_session_user()
        if not user:
            self._send_json(401, {"error": "UNAUTHORIZED", "message": "Please sign in at /signin"})
            return

        if path == "/user":
            self._send_json(200, user)
            return
        if path == "/apps":
            self._send_json(200, DEMO_APPS)
            return

        parts = [urllib.parse.unquote(p) for p in path.strip("/").split("/")]
        if len(parts) == 3 and parts[0] == "apps" and parts[2] == "navtree":
            app_id = parts[1]
            envs = list(DEMO_CONFIGS.get(app_id, {"DEV": []}).keys())
            self._send_json(
                200,
                [{"env": env, "clusters": [{"name": "default"}]} for env in envs],
            )
            return

        if (
            len(parts) == 7
            and parts[0] == "apps"
            and parts[2] == "envs"
            and parts[4] == "clusters"
            and parts[6] == "namespaces"
        ):
            app_id, env = parts[1], parts[3].upper()
            namespaces = DEMO_CONFIGS.get(app_id, {}).get(env, [])
            self._send_json(200, namespaces)
            return

        self._send_json(404, {"error": "NOT_FOUND", "path": path})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"

        if path == "/api/login":
            try:
                body = json.loads(raw)
            except ValueError:
                self._send_json(400, {"error": "BAD_JSON"})
                return
            if body.get("username") == DEMO_USER and body.get("password") == DEMO_PASS:
                sid = secrets.token_hex(16)
                ACTIVE_SESSIONS[sid] = {"userId": DEMO_USER, "name": "Apollo Demo Admin"}
                cookie = f"{SESSION_COOKIE}={sid}; Path=/; HttpOnly; SameSite=Lax"
                self._send_json(200, {"ok": True, "userId": DEMO_USER}, {"Set-Cookie": cookie})
                return
            self._send_json(401, {"ok": False, "error": "INVALID_CREDENTIALS"})
            return

        if path == "/api/logout":
            cookie_hdr = self.headers.get("Cookie", "")
            jar = http.cookies.SimpleCookie()
            jar.load(cookie_hdr)
            morsel = jar.get(SESSION_COOKIE)
            if morsel:
                ACTIVE_SESSIONS.pop(morsel.value, None)
            expired = f"{SESSION_COOKIE}=; Path=/; HttpOnly; Max-Age=0"
            self._send_json(200, {"ok": True}, {"Set-Cookie": expired})
            return

        self._send_json(405, {"error": "METHOD_NOT_ALLOWED"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Apollo Portal demo server for OpenWatt")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8070)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ApolloDemoHandler)
    print(f"Local Apollo Portal demo running at http://apollo.localhost:{args.port} (credentials: {DEMO_USER} / {DEMO_PASS})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
