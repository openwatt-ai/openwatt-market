# OpenWatt Official Skill & Channel Market

Official default GitHub marketplace repository for [OpenWatt](https://github.com/openwatt-ai/openwatt) (`openwatt-ai/openwatt-market`).

This repository is pre-configured as the `official` market source in OpenWatt out of the box.

## Directory Layout

```text
.
├─ registry.json                        # Auto-built index of all skills & channels
├─ skills/<skill-name>/
│   ├─ SKILL.md                         # Required YAML frontmatter: name, description, version
│   ├─ openwatt.json                    # Optional: { "version": "1.0.0", "authChannel": "<channel-id>" }
│   └─ scripts/                         # Optional CLI scripts + __tests__/
├─ channels/<channel-id>.json           # Zero-credential AuthChannelSpec v1 declarations
├─ scripts/build-registry.py            # Local & CI validator + registry.json generator
└─ .github/workflows/build-registry.yml # Validates PRs and updates registry.json on merge
```

## Browse & Install Skills

```bash
openwatt market search --refresh
openwatt market install openwatt-hello --market official
```

## Publish a Skill (Fork + Pull Request)

```bash
# Authenticate once with GitHub CLI
gh auth login

# Validate locally and open a PR automatically
openwatt market publish ./my-skill --to official
```

### Contribution Security Rules

1. **Zero secrets or credentials**: Never commit tokens, cookies, passwords, `.env`, or private keys.
2. **Concrete channel hosts only**: Declarative channels under `channels/` MUST NOT contain wildcard hosts (`*`), `localhost`, loopback (`127.*`), or metadata IPs (`169.254.*`).
3. **Exact naming**: `SKILL.md` frontmatter `name` MUST match the folder name (`^[a-z0-9][a-z0-9-]{1,62}$`).

## License

Licensed under the **MIT Non-Commercial License (MITNC)** — see [LICENSE](./LICENSE).
