# AGENTS.md

Personal iOS Shadowrocket `.sgmodule` repository (online/personal mode, non-work).

## Repository Layout

- `modules/` — Modular Shadowrocket `.sgmodule` files (`01` through `05`), ordered by intended evaluation precedence.
- `scripts/validate_modules.py` — Zero-dependency Python 3 validator for module syntax, policy portability, MITM safety, cross-module conflicts, and 302 rewrite loop prevention.
- `README.md` — Traditional Chinese end-user documentation, Raw import links, iOS CA cert setup, upstream media module references, and troubleshooting.

## Commands

Run before every commit or PR:

```bash
# Validate all .sgmodule files (syntax, policies, MITM hygiene, conflicts, 302 loop tests)
python3 scripts/validate_modules.py

# Lint validator script
ruff check scripts/validate_modules.py
```

## Hard Rules

1. **Built-in policies only**: `[Rule]` entries must only use Shadowrocket built-in policies (`DIRECT`, `PROXY`, `REJECT`, `REJECT-200`, `REJECT-DICT`, `REJECT-ARRAY`, `REJECT-IMG`, `REJECT-TINYGIF`, `REJECT-DROP`, `REJECT-NO-DROP`). Never hardcode custom proxy group names.
2. **Safe MITM append**: Every `[MITM]` `hostname` line must start with `%APPEND%`. Never overwrite existing user hostnames.
3. **Banned MITM targets**: Never add wildcard catch-alls (`*`), banking/payment domains, Apple system/iCloud domains, high-bandwidth video CDNs (`googlevideo.com`, `nflxvideo.net`, `bilivideo.*`, etc.), or SSL-pinned native app APIs (`api.x.com`, `dcard.tw`, `line.me`, etc.) to `[MITM]`.
4. **Module precedence**: Keep specific ad-block modules (`01`, `03`) numbered ahead of broad routing modules (`05`) so specific `REJECT*` subdomains are never shadowed by broad `DIRECT`/`PROXY` parent suffixes.
5. **No redirect loops**: Every `[URL Rewrite]` 302/307 change must be covered by a test case in `scripts/validate_modules.py` confirming convergence without loops.
6. **Secrets hygiene**: Never commit personal `.conf` files, proxy server nodes, subscriptions, or CA private keys/certificates (enforced by `.gitignore`).
