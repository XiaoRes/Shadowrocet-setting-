# AGENTS.md

Personal iOS Shadowrocket configuration & `.sgmodule` repository (online/personal mode, non-work).

## Repository Layout

- `configs/base-personal.conf` — Clean, zero-secrets Mainland China (Shenzhen) Shadowrocket base configuration template ready to pair with modules `01`–`05`.
- `modules/` — Modular Shadowrocket `.sgmodule` files (`01` through `05`), ordered by intended evaluation precedence.
- `scripts/validate_modules.py` — Zero-dependency Python 3 validator for module & base config syntax, policy portability, MITM safety, cross-module conflicts, 302 rewrite loop prevention, and zero-secrets checks.
- `README.md` — Traditional Chinese end-user documentation (matching Shadowrocket's actual `配置` / `設定` UI labels), Raw import links, iOS CA cert setup, upstream media module references, and troubleshooting.

## Commands

Run before every commit or PR:

```bash
# Validate all .sgmodule files and configs/base-personal.conf
python3 scripts/validate_modules.py

# Lint validator script
ruff check scripts/validate_modules.py
```

## Hard Rules

1. **Built-in policies only**: `[Rule]` entries must only use Shadowrocket built-in policies (`DIRECT`, `PROXY`, `REJECT`, `REJECT-200`, `REJECT-DICT`, `REJECT-ARRAY`, `REJECT-IMG`, `REJECT-TINYGIF`, `REJECT-DROP`, `REJECT-NO-DROP`). Never hardcode custom proxy group names.
2. **Safe MITM append**: Every module `[MITM]` `hostname` line must start with `%APPEND%`. Never overwrite existing user hostnames.
3. **Banned MITM targets**: Never add wildcard catch-alls (`*`), banking/payment domains, Apple system/iCloud domains, high-bandwidth video CDNs (`googlevideo.com`, `nflxvideo.net`, `bilivideo.*`, etc.), or SSL-pinned native app APIs (`api.x.com`, `dcard.tw`, `line.me`, etc.) to `[MITM]`.
4. **Module precedence**: Keep specific ad-block modules (`01`, `03`) numbered ahead of broad routing modules (`05`) so specific `REJECT*` subdomains are never shadowed by broad `DIRECT`/`PROXY` parent suffixes.
5. **No redirect loops**: Every `[URL Rewrite]` 302/307 change must be covered by a test case in `scripts/validate_modules.py` confirming convergence without loops.
6. **Secrets hygiene**: Never commit personal `.conf` files, `[Proxy]`/`[Proxy Group]` server nodes, subscriptions, or CA private keys/certificates (`ca-p12`/`ca-passphrase`). Only the vetted template `configs/base-personal.conf` is whitelisted in `.gitignore`.
