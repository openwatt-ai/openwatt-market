<div align="center">

# 🏪 OpenWatt 官方技能与通道市场

**[OpenWatt](https://github.com/openwatt-ai/openwatt) 官方默认去中心化 GitHub Skill & 声明式通道市场仓库**

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL--3.0-blue.svg)](./LICENSE)
[![OpenWatt](https://img.shields.io/badge/OpenWatt-openwatt--ai%2Fopenwatt-2563eb.svg)](https://github.com/openwatt-ai/openwatt)

[English](./README.md) | **简体中文**

</div>

![OpenWatt 整体架构图](./docs/assets/architecture.zh-CN.jpg)

---

## 简介

`openwatt-ai/openwatt-market` 是 OpenWatt 开箱默认预置的**官方示例与模板市场仓库**（别名 `official`）。

> **企业使用说明**：本仓库仅用于展示 OpenWatt 市场规范与实战示例。**企业团队应当 Fork 本仓库或新建自己的私有 GitHub / GitHub Enterprise 仓库**，通过 `openwatt market add https://github.com/<your-org>/<your-market> --id corp --private` 接入，用于沉淀和管理企业内部专属的自定义通道与业务 Skill。

### 精选端到端示例：本地 Apollo 配置中心接入实战

想亲手体验「如何用 OpenWatt 零后端改造创建一个自定义 Channel + Apollo Skill」？直接按示例跑一遍即可：

- **完整图文教程与一键启动脚本**：[`examples/local-apollo/README.zh-CN.md`](./examples/local-apollo/README.zh-CN.md)（提供 `./examples/local-apollo/start-apollo.sh` 零依赖秒启模式与可选 Docker 模式）
- **声明式通道示例**：[`channels/local-apollo.json`](./channels/local-apollo.json)（针对 `apollo.localhost:8070` 的只读 `cookie-relay` 规范，零明文凭据）
- **配套技能示例**：[`skills/apollo-config-demo/`](./skills/apollo-config-demo/SKILL.md)（查询应用、环境与配置项，自动脱敏密码/密钥字段）

## 目录规范

```text
.
├─ registry.json                        # 自动构建的市场索引（技能 + 通道）
├─ skills/<skill-name>/
│   ├─ SKILL.md                         # 必含 YAML frontmatter：name、description、version
│   ├─ openwatt.json                    # 可选元数据：{ "version": "1.0.0", "authChannel": "<channel-id>" }
│   └─ scripts/                         # 可选脚本与 __tests__/ 单测
├─ channels/<channel-id>.json           # 可选零凭据 AuthChannelSpec v1 通道声明
├─ scripts/build-registry.py            # 本地与 CI 校验 + registry.json 构建脚本
└─ .github/workflows/build-registry.yml # PR 自动安检 + 合并回 main 后自动更新索引
```

## 搜索与安装技能

```bash
openwatt market search --refresh
openwatt market install openwatt-hello --market official
```

## 贡献与发布技能（自动 Fork + Pull Request）

```bash
# 首次使用 GitHub CLI 完成本机登录
gh auth login

# 自动执行本地安全门禁校验，并一键 Fork + 创建 PR
openwatt market publish ./my-skill --to official

# 若技能依赖自定义浏览器会话通道，可一并附带零凭据通道声明
openwatt market publish ./my-skill --to official --channel my-channel
```

### 安全与质量门禁（CI 强制拦截）

1. **严禁携带任何凭据**：禁止提交 Token、Cookie、密码、`.env` 或私钥。
2. **严格域名白名单**：`channels/*.json` 严禁包含通配符（`*`）、`localhost`、回环地址（`127.*`）及元数据 IP（`169.254.*`）。
3. **目录名严格一致**：`SKILL.md` frontmatter 中的 `name` 必须与所在目录名完全一致（`^[a-z0-9][a-z0-9-]{1,62}$`）。

## 开源协议

本仓库采用 **GNU Affero General Public License v3.0 (AGPL-3.0)** 协议，详见 [LICENSE](./LICENSE)。如需闭源商业授权，请联系维护者。
