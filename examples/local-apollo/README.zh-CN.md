# 端到端实战示例：用 OpenWatt 将本地 Apollo 控制台暴露给本地 AI Agent

> [English](./README.md) | **简体中文**

本示例完整演示 **OpenWatt 的核心价值**：如何在**不改造老系统一行后端代码、不导出明文 Cookie**的前提下，把 AI 时代之前的存量 Web 系统（以 Apache Apollo 配置中心为例）以极低成本封装成「声明式通道 + Agent Skill」，并暴露给本机所有 Coding Agent。

> **企业使用提示**：`openwatt-ai/openwatt-market` 仅作为官方示例与模板仓库。企业团队应 Fork 或新建**自己的私有 GitHub 市场仓库**（`openwatt market add https://github.com/<your-org>/<your-market> --id corp --private`），将内部系统的通道与 Skill 托管在企业自己的仓库中。

---

## 第 0 步：一键启动本地 Apollo 演示服务

支持两种启动模式——**默认零依赖秒启模式**（仅需 Python 3，0.2 秒启动，含登录页与真实 Apollo Portal 接口）以及 **官方 Apache Apollo Docker 模式**：

```bash
# 模式 1（推荐体验）：零依赖秒启本地 Apollo Portal（http://apollo.localhost:8070）
./examples/local-apollo/start-apollo.sh

# 模式 2（可选）：通过 Docker Compose 启动官方 Apache Apollo QuickStart
./examples/local-apollo/start-apollo.sh --docker
```

启动后在 Chrome 打开 **`http://apollo.localhost:8070/signin`**，使用演示账号 **`apollo` / `admin`** 登录。

> **为什么使用 `apollo.localhost:8070` 而不是 `127.0.0.1:8070`？**
> 依据 RFC 6761，`*.localhost` 无需修改 `/etc/hosts` 即可在 macOS/Linux/Windows/Chrome 本地直接解析到 `127.0.0.1`（且不受 Clash 等代理 Fake-IP 干扰），同时不破坏 OpenWatt 严禁通道访问裸 `127.0.0.1` / `localhost` / `169.254.*` 的防 SSRF 安全红线。

---

## 方式 A：直接从示例市场安装体验（1 分钟跑通）

```bash
# 1. 确保 OpenWatt 本地回环中继正在运行（默认 127.0.0.1:27431）
openwatt start

# 2. 从官方示例市场安装 apollo-config-demo
#    OpenWatt 会自动联动拉取同仓的 channels/local-apollo.json 并置为 pending_confirm 待确认态
openwatt market search --refresh
openwatt market install apollo-config-demo --market official
```

3. 打开 Chrome 扩展 **OpenWatt →「连接」Tab**，点击 `Local Apollo Portal (Demo)` 旁的「**核准权限**」，确认仅放行 `apollo.localhost:8070` 的 `GET` 只读方法并完成 Chrome 站点动态授权。
4. 现在可以直接在终端或任意本地 Coding Agent（Claude Code / Codex / Cursor / Antigravity 等）中查询本地 Apollo：

```bash
python3 ~/.openwatt/markets/official/apollo-config-demo/scripts/apollo_demo.py whoami
python3 ~/.openwatt/markets/official/apollo-config-demo/scripts/apollo_demo.py apps
python3 ~/.openwatt/markets/official/apollo-config-demo/scripts/apollo_demo.py configs order-service --env DEV
```

你会看到：`db.password` 等敏感配置项自动脱敏为 `<redacted:len=...:sha=...>`（需显式加 `--show-secrets` 才展示原文）；且因通道仅核准 `GET`，任何写请求都会被 OpenWatt 中继拦截返回 `403 FORBIDDEN`。

---

## 方式 B：从零开始录制 → 提炼 Channel → 编写 Skill → 发布到企业私有市场

当你准备接入**公司自己的存量内部后台**时，按以下 6 步复刻即可：

1. **接入企业私有 GitHub 市场仓库**（Fork 本仓库并设为 Private）：
   ```bash
   openwatt market add https://github.com/<your-org>/<your-market> --id corp --private
   ```
2. **用 Chrome 插件录制老系统操作**：
   - 在 `http://apollo.localhost:8070` 先退出登录，打开 OpenWatt 扩展 →「**录制**」Tab，勾选该标签页并点击「**开始录制**」。
   - 登录（`apollo` / `admin`），依次点选 `order-service` 与 `DEV` 环境，完成后点击「**停止录制**」。
3. **三层渐进读取脱敏录制，并自动提炼零凭据通道草案**：
   ```bash
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py summary latest
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py endpoints latest
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py draft-channel latest \
     --id local-apollo --methods GET -o /tmp/local-apollo.json
   ```
4. **导入本地中继并在插件确认权限**：
   ```bash
   python3 ~/.openwatt/skills/openwatt-recorder/scripts/recorder.py import-channel /tmp/local-apollo.json
   ```
   打开扩展「连接」Tab 核准域名与方法权限。
5. **编写配套 Skill**（可直接参考 [`skills/apollo-config-demo`](../../skills/apollo-config-demo)：根目录放 `SKILL.md` + `openwatt.json` 声明 `"authChannel": "local-apollo"` + `scripts/` 调用 `POST http://127.0.0.1:27431/api/channels/local-apollo/request` + `__tests__/` 离线单测）。
6. **一键发布 Skill + 关联 Channel 到企业私有 GitHub 市场**：
   ```bash
   openwatt market publish ./skills/apollo-config-demo --to corp --channel local-apollo
   ```
   有仓库写权限时自动 Direct Push，无写权限时自动 Fork + 创建 PR；合并后全团队只需一条 `openwatt market install` 即可开箱即用！

---

## 停止本地演示服务

```bash
./examples/local-apollo/start-apollo.sh --stop
```
