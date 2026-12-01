#!/usr/bin/env python3
"""Validate Shadowrocket .sgmodule files for syntax, policy safety, MITM hygiene,
cross-module conflicts, and 302 URL rewrite loop safety.
"""

from __future__ import annotations

import dataclasses
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MODULES_DIR = ROOT_DIR / "modules"
BASE_CONFIG_PATH = ROOT_DIR / "configs" / "base-personal.conf"

REQUIRED_HEADERS = ("name", "desc", "category")
VALID_SECTIONS = {
    "General",
    "Rule",
    "URL Rewrite",
    "Header Rewrite",
    "MITM",
    "Script",
    "Host",
}
VALID_RULE_TYPES = {
    "DOMAIN",
    "DOMAIN-SUFFIX",
    "DOMAIN-KEYWORD",
    "IP-CIDR",
    "IP-CIDR6",
    "GEOIP",
    "USER-AGENT",
    "URL-REGEX",
    "DEST-PORT",
    "PROCESS-NAME",
}
BUILTIN_POLICIES = {
    "DIRECT",
    "PROXY",
    "REJECT",
    "REJECT-200",
    "REJECT-TINYGIF",
    "REJECT-DROP",
    "REJECT-NO-DROP",
    "REJECT-DICT",
    "REJECT-ARRAY",
    "REJECT-IMG",
}
VALID_REWRITE_ACTIONS = {
    "302",
    "307",
    "header",
    "reject",
    "reject-200",
    "reject-img",
    "reject-dict",
    "reject-array",
    "reject-tinygif",
}

# High-risk domains that must never be MITM-decrypted:
# banking/payment, Apple system/iCloud, high-bandwidth video CDNs, SSL-pinned apps, auth/SSO.
BANNED_MITM_EXACT_OR_SUFFIX = {
    # Banking & payment
    "paypal.com",
    "stripe.com",
    "alipay.com",
    "visa.com",
    "mastercard.com",
    "jkos.com",
    "esunbank.com.tw",
    "cathaybk.com.tw",
    "ctbcbank.com",
    "fubon.com",
    "taishinbank.com.tw",
    "sinopac.com",
    # Apple system & iCloud
    "apple.com",
    "icloud.com",
    "mzstatic.com",
    # High-bandwidth video/media CDNs
    "googlevideo.com",
    "nflxvideo.net",
    "bilivideo.com",
    "bilivideo.cn",
    "akamaized.net",
    "v.redd.it",
    "i.redd.it",
    "video.twimg.com",
    "pbs.twimg.com",
    # SSL-pinned native social/chat APIs
    "api.x.com",
    "api.twitter.com",
    "dcard.tw",
    "line.me",
    "whatsapp.net",
    "telegram.org",
    "instagram.com",
    "facebook.com",
    "messenger.com",
    "discord.com",
    # Auth / SSO / password managers
    "accounts.google.com",
    "login.microsoftonline.com",
    "auth0.com",
    "okta.com",
    "1password.com",
    "bitwarden.com",
}
BANNED_MITM_KEYWORDS = ("bank", "pay", "wallet", "auth", "login", "sso", "oauth")

DOMAIN_RE = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$"
)
MITM_HOST_RE = re.compile(
    r"^-?(?:\*\.)?[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+(?::\d+)?$"
)
BACKREF_RE = re.compile(r"\$(\d+)")

MAX_REDIRECT_HOPS = 10


@dataclasses.dataclass(frozen=True)
class RuleEntry:
    module: str
    line_no: int
    rule_type: str
    target: str
    policy: str


@dataclasses.dataclass(frozen=True)
class RewriteEntry:
    module: str
    line_no: int
    pattern: str
    compiled: re.Pattern[str]
    replacement: str
    action: str


@dataclasses.dataclass
class ParsedModule:
    path: Path
    name: str
    headers: dict[str, str] = dataclasses.field(default_factory=dict)
    rules: list[RuleEntry] = dataclasses.field(default_factory=list)
    rewrites: list[RewriteEntry] = dataclasses.field(default_factory=list)
    mitm_hosts: list[str] = dataclasses.field(default_factory=list)
    has_mitm_section: bool = False


def is_banned_mitm_host(raw_host: str) -> str | None:
    """Return a reason if raw_host is a disallowed MITM target, else None."""
    host = raw_host.lstrip("-").split(":", 1)[0].lower()
    if host in ("*", "*.*", "*.*.*") or host.endswith(".*"):
        return f"wildcard catch-all MITM host '{raw_host}' is forbidden"

    bare = host.removeprefix("*.")
    for banned in BANNED_MITM_EXACT_OR_SUFFIX:
        if bare == banned or bare.endswith("." + banned):
            return f"high-risk MITM domain '{raw_host}' matches banned domain '{banned}'"

    labels = bare.split(".")
    for kw in BANNED_MITM_KEYWORDS:
        if any(kw in label for label in labels):
            return f"high-risk MITM domain '{raw_host}' contains sensitive keyword '{kw}'"

    return None


def parse_module(path: Path, errors: list[str]) -> ParsedModule:
    """Parse a single .sgmodule file and collect syntax/policy/MITM errors."""
    mod = ParsedModule(path=path, name=path.name)
    text = path.read_text(encoding="utf-8")
    current_section: str | None = None
    seen_rules: set[tuple[str, str]] = set()
    seen_mitm_hosts: set[str] = set()
    mitm_hostname_found = False

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("#!"):
            if "=" not in line:
                errors.append(f"{path.name}:{line_no}: malformed metadata header '{line}'")
                continue
            key, value = line[2:].split("=", 1)
            key = key.strip()
            value = value.strip()
            if not value:
                errors.append(f"{path.name}:{line_no}: empty metadata header '#!{key}='")
            mod.headers[key] = value
            continue

        if line.startswith(("#", ";")):
            continue

        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1].strip()
            if sec not in VALID_SECTIONS:
                errors.append(f"{path.name}:{line_no}: unsupported section '[{sec}]'")
                current_section = None
            else:
                current_section = sec
                if sec == "MITM":
                    mod.has_mitm_section = True
            continue

        if current_section is None:
            errors.append(f"{path.name}:{line_no}: content outside any section: '{line}'")
            continue

        if current_section == "Rule":
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 3:
                errors.append(f"{path.name}:{line_no}: invalid [Rule] entry '{line}'")
                continue
            rule_type, target, policy = parts[0], parts[1].lower(), parts[2]
            if rule_type not in VALID_RULE_TYPES:
                errors.append(f"{path.name}:{line_no}: unknown rule type '{rule_type}'")
                continue
            if rule_type in ("DOMAIN", "DOMAIN-SUFFIX") and not DOMAIN_RE.match(target):
                errors.append(f"{path.name}:{line_no}: invalid domain '{target}'")
                continue
            if policy not in BUILTIN_POLICIES:
                errors.append(
                    f"{path.name}:{line_no}: non-builtin policy '{policy}' "
                    f"(allowed: {', '.join(sorted(BUILTIN_POLICIES))})"
                )
                continue
            key = (rule_type, target)
            if key in seen_rules:
                errors.append(f"{path.name}:{line_no}: duplicate rule '{rule_type},{target}'")
                continue
            seen_rules.add(key)
            mod.rules.append(
                RuleEntry(
                    module=path.name,
                    line_no=line_no,
                    rule_type=rule_type,
                    target=target,
                    policy=policy,
                )
            )

        elif current_section == "URL Rewrite":
            tokens = line.split()
            if len(tokens) != 3:
                errors.append(
                    f"{path.name}:{line_no}: [URL Rewrite] must have 3 tokens "
                    f"(<regex> <replacement> <action>), got: '{line}'"
                )
                continue
            pattern, replacement, action = tokens
            if action not in VALID_REWRITE_ACTIONS:
                errors.append(f"{path.name}:{line_no}: invalid rewrite action '{action}'")
                continue
            try:
                compiled = re.compile(pattern)
            except re.error as exc:
                errors.append(f"{path.name}:{line_no}: invalid regex '{pattern}': {exc}")
                continue
            if action in ("302", "307"):
                for match in BACKREF_RE.finditer(replacement):
                    group_idx = int(match.group(1))
                    if group_idx < 1 or group_idx > compiled.groups:
                        errors.append(
                            f"{path.name}:{line_no}: replacement '${group_idx}' out of range "
                            f"(pattern has {compiled.groups} capture groups)"
                        )
            mod.rewrites.append(
                RewriteEntry(
                    module=path.name,
                    line_no=line_no,
                    pattern=pattern,
                    compiled=compiled,
                    replacement=replacement,
                    action=action,
                )
            )

        elif current_section == "MITM":
            if "=" not in line:
                errors.append(f"{path.name}:{line_no}: malformed [MITM] entry '{line}'")
                continue
            key, value = (p.strip() for p in line.split("=", 1))
            if key != "hostname":
                errors.append(f"{path.name}:{line_no}: unexpected [MITM] key '{key}'")
                continue
            mitm_hostname_found = True
            if not value.startswith("%APPEND%"):
                errors.append(
                    f"{path.name}:{line_no}: [MITM] hostname must start with '%APPEND%' "
                    "to avoid overwriting user hostnames"
                )
                continue
            host_csv = value[len("%APPEND%") :].strip()
            if not host_csv:
                errors.append(f"{path.name}:{line_no}: [MITM] hostname list is empty")
                continue
            for raw_host in host_csv.split(","):
                host = raw_host.strip().lower()
                if not host:
                    errors.append(f"{path.name}:{line_no}: empty hostname entry in [MITM]")
                    continue
                ban_reason = is_banned_mitm_host(host)
                if ban_reason:
                    errors.append(f"{path.name}:{line_no}: {ban_reason}")
                    continue
                if not MITM_HOST_RE.match(host):
                    errors.append(f"{path.name}:{line_no}: invalid MITM hostname '{host}'")
                    continue
                if host in seen_mitm_hosts:
                    errors.append(f"{path.name}:{line_no}: duplicate MITM hostname '{host}'")
                    continue
                seen_mitm_hosts.add(host)
                mod.mitm_hosts.append(host)

    for req in REQUIRED_HEADERS:
        if req not in mod.headers:
            errors.append(f"{path.name}: missing required metadata header '#!{req}='")

    if mod.has_mitm_section and not mitm_hostname_found:
        errors.append(f"{path.name}: [MITM] section declared without a 'hostname =' line")

    if mod.rewrites and not mod.mitm_hosts:
        errors.append(f"{path.name}: defines [URL Rewrite] rules without [MITM] hostnames")

    if mod.mitm_hosts and not mod.rewrites:
        errors.append(f"{path.name}: declares [MITM] hostnames without any [URL Rewrite] rules")

    return mod


def check_cross_module_conflicts(
    modules: list[ParsedModule], errors: list[str], notes: list[str]
) -> None:
    """Detect duplicate/conflicting rules and broad-before-specific shadowing across modules."""
    seen_exact: dict[tuple[str, str], RuleEntry] = {}
    all_rules: list[tuple[int, RuleEntry]] = []

    for mod_idx, mod in enumerate(modules):
        for rule in mod.rules:
            key = (rule.rule_type, rule.target)
            if key in seen_exact:
                prev = seen_exact[key]
                if prev.policy != rule.policy:
                    errors.append(
                        f"Cross-module policy conflict on {rule.rule_type},{rule.target}: "
                        f"{prev.module}:{prev.line_no} ({prev.policy}) vs "
                        f"{rule.module}:{rule.line_no} ({rule.policy})"
                    )
                else:
                    errors.append(
                        f"Cross-module duplicate rule {rule.rule_type},{rule.target}: "
                        f"{prev.module}:{prev.line_no} and {rule.module}:{rule.line_no}"
                    )
            else:
                seen_exact[key] = rule
            all_rules.append((mod_idx, rule))

    # Check domain hierarchy shadowing:
    # A broad DOMAIN-SUFFIX in an earlier module shadowing a specific subdomain in a later module
    # with a different policy is an ordering bug.
    for i, (idx_a, rule_a) in enumerate(all_rules):
        if rule_a.rule_type != "DOMAIN-SUFFIX":
            continue
        suffix = "." + rule_a.target
        for j, (idx_b, rule_b) in enumerate(all_rules):
            if i == j or rule_b.rule_type not in ("DOMAIN", "DOMAIN-SUFFIX"):
                continue
            if not rule_b.target.endswith(suffix):
                continue
            if rule_a.policy == rule_b.policy:
                continue
            if idx_a < idx_b:
                errors.append(
                    f"Rule shadowing conflict: broad {rule_a.module}:{rule_a.line_no} "
                    f"({rule_a.rule_type},{rule_a.target},{rule_a.policy}) precedes specific "
                    f"{rule_b.module}:{rule_b.line_no} "
                    f"({rule_b.rule_type},{rule_b.target},{rule_b.policy})"
                )
            elif idx_a > idx_b:
                notes.append(
                    f"Expected precedence OK: specific {rule_b.module} "
                    f"({rule_b.target} -> {rule_b.policy}) precedes broad {rule_a.module} "
                    f"({rule_a.target} -> {rule_a.policy})"
                )

    seen_patterns: dict[str, RewriteEntry] = {}
    for mod in modules:
        for rw in mod.rewrites:
            if rw.pattern in seen_patterns:
                prev = seen_patterns[rw.pattern]
                errors.append(
                    f"Duplicate [URL Rewrite] pattern across modules: "
                    f"{prev.module}:{prev.line_no} and {rw.module}:{rw.line_no}"
                )
            else:
                seen_patterns[rw.pattern] = rw


def simulate_rewrites(
    url: str, rewrites: list[RewriteEntry]
) -> tuple[str, list[tuple[str, str, str]], bool]:
    """Simulate iterative Shadowrocket URL Rewrite execution.

    Returns (final_url_or_action, trace, looped).
    """
    current = url
    visited = {current}
    trace: list[tuple[str, str, str]] = []

    for _ in range(MAX_REDIRECT_HOPS):
        matched_any = False
        for rw in rewrites:
            match = rw.compiled.search(current)
            if not match:
                continue
            matched_any = True
            if rw.action.startswith("reject"):
                trace.append((rw.module, rw.action, current))
                return rw.action, trace, False
            py_repl = BACKREF_RE.sub(r"\\g<\1>", rw.replacement)
            next_url = rw.compiled.sub(py_repl, current, count=1)
            trace.append((rw.module, rw.action, next_url))
            if next_url == current or next_url in visited:
                return next_url, trace, True
            visited.add(next_url)
            current = next_url
            break
        if not matched_any:
            return current, trace, False

    return current, trace, True


def run_rewrite_loop_tests(modules: list[ParsedModule], errors: list[str]) -> int:
    """Run deterministic 302 rewrite & anti-loop tests across all modules."""
    all_rewrites = [rw for mod in modules for rw in mod.rewrites]

    # (input_url, expected_final_url_or_action)
    test_cases: list[tuple[str, str]] = [
        # Generic tracking params: first, only, middle, end, chained
        (
            "https://www.reddit.com/r/ios/comments/abc123/?utm_source=share&utm_medium=ios_app&sort=top",
            "https://www.reddit.com/r/ios/comments/abc123/?sort=top",
        ),
        (
            "https://www.ptt.cc/bbs/iOS/M.123456.A.html?fbclid=IwAR0123456789",
            "https://www.ptt.cc/bbs/iOS/M.123456.A.html",
        ),
        (
            "https://forum.gamer.com.tw/C.php?bsn=60076&snA=12345&gclid=abc&mc_cid=1&mc_eid=2",
            "https://forum.gamer.com.tw/C.php?bsn=60076&snA=12345",
        ),
        (
            "https://gnn.gamer.com.tw/detail.php?sn=250000&igsh=xyz123&igshid=old456",
            "https://gnn.gamer.com.tw/detail.php?sn=250000",
        ),
        # YouTube & Spotify si= stripping
        (
            "https://youtu.be/dQw4w9WgXcQ?si=AbCdEfGhIjKlMnOp",
            "https://youtu.be/dQw4w9WgXcQ",
        ),
        (
            "https://youtu.be/dQw4w9WgXcQ?si=AbCdEfGhIjKlMnOp&t=42",
            "https://youtu.be/dQw4w9WgXcQ?t=42",
        ),
        (
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&si=AbCdEf&utm_source=share&t=10s",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10s",
        ),
        (
            "https://m.youtube.com/shorts/abcdef12345?si=sharetoken123",
            "https://m.youtube.com/shorts/abcdef12345",
        ),
        (
            "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT?si=1234567890abcdef",
            "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT",
        ),
        # Bilibili /video/ share trackers
        (
            "https://www.bilibili.com/video/BV1xx411c7mD/?spm_id_from=333.1007&vd_source=deadbeef&p=2",
            "https://www.bilibili.com/video/BV1xx411c7mD/?p=2",
        ),
        (
            "https://m.bilibili.com/video/BV1xx411c7mD?share_source=copy_web&share_medium=iphone&bbid=XY123&ts=1700000000",
            "https://m.bilibili.com/video/BV1xx411c7mD",
        ),
        # Cross-module: Module 03 Reddit AMP redirect + Module 02 utm stripping
        (
            "https://amp.reddit.com/r/iphone/comments/xyz/post/?utm_source=google&fbclid=123",
            "https://www.reddit.com/r/iphone/comments/xyz/post/",
        ),
        # Cross-module: Module 02 utm stripping + Module 03 Bahamut ad path reject-200
        (
            "https://forum.gamer.com.tw/ajax/ad_banner.php?utm_source=test",
            "reject-200",
        ),
        (
            "https://m.gamer.com.tw/ajax/ad_slot.php?id=1",
            "reject-200",
        ),
        # Negative tests: clean URLs and non-matching paths must remain untouched
        (
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s",
        ),
        (
            "https://www.youtube.com/youtubei/v1/player?si=should_stay",
            "https://www.youtube.com/youtubei/v1/player?si=should_stay",
        ),
        (
            "https://www.bilibili.com/space/12345?vd_source=non_video_path",
            "https://www.bilibili.com/space/12345?vd_source=non_video_path",
        ),
        (
            "https://www.reddit.com/r/ios/comments/abc/?my_utm_source=keep&custom=1",
            "https://www.reddit.com/r/ios/comments/abc/?my_utm_source=keep&custom=1",
        ),
        (
            "https://forum.gamer.com.tw/C.php?bsn=60076&snA=12345",
            "https://forum.gamer.com.tw/C.php?bsn=60076&snA=12345",
        ),
    ]

    for input_url, expected in test_cases:
        actual, trace, looped = simulate_rewrites(input_url, all_rewrites)
        if looped:
            errors.append(
                f"302 redirect loop detected for '{input_url}' after {len(trace)} hops: {trace}"
            )
        elif actual != expected:
            errors.append(
                f"URL rewrite mismatch for '{input_url}': expected '{expected}', got '{actual}'"
            )

    return len(test_cases)


def validate_base_config(path: Path, errors: list[str]) -> int:
    """Validate the public base .conf template for safety, built-in policies, and zero secrets."""
    if not path.is_file():
        errors.append(f"Base config template not found: {path}")
        return 0

    current_section: str | None = None
    general_kv: dict[str, str] = {}
    rule_count = 0
    final_count = 0
    forbidden_sections = {"Proxy", "Proxy Group"}
    forbidden_mitm_keys = {"ca-passphrase", "ca-p12"}

    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith(("#", ";")):
            continue

        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1].strip()
            if sec in forbidden_sections:
                errors.append(
                    f"{path.name}:{line_no}: forbidden section '[{sec}]' in public base config"
                )
                current_section = None
            elif sec not in VALID_SECTIONS:
                errors.append(f"{path.name}:{line_no}: unsupported section '[{sec}]'")
                current_section = None
            else:
                current_section = sec
            continue

        if current_section == "General":
            if "=" not in line:
                errors.append(f"{path.name}:{line_no}: malformed [General] line '{line}'")
                continue
            k, v = (p.strip() for p in line.split("=", 1))
            general_kv[k] = v

        elif current_section == "Rule":
            parts = [p.strip() for p in line.split(",")]
            rule_type = parts[0]
            if rule_type == "FINAL":
                if len(parts) < 2 or parts[1] not in BUILTIN_POLICIES:
                    errors.append(f"{path.name}:{line_no}: invalid FINAL rule '{line}'")
                else:
                    final_count += 1
                    rule_count += 1
                continue
            if len(parts) < 3:
                errors.append(f"{path.name}:{line_no}: invalid [Rule] entry '{line}'")
                continue
            target, policy = parts[1].lower(), parts[2]
            if rule_type not in VALID_RULE_TYPES:
                errors.append(f"{path.name}:{line_no}: unknown rule type '{rule_type}'")
                continue
            if rule_type in ("DOMAIN", "DOMAIN-SUFFIX") and not DOMAIN_RE.match(target):
                errors.append(f"{path.name}:{line_no}: invalid domain '{target}'")
                continue
            if policy not in BUILTIN_POLICIES:
                errors.append(f"{path.name}:{line_no}: non-builtin policy '{policy}'")
                continue
            if rule_type in ("IP-CIDR", "IP-CIDR6", "GEOIP") and "no-resolve" not in parts[3:]:
                errors.append(
                    f"{path.name}:{line_no}: {rule_type} rule should include 'no-resolve' "
                    "to avoid unnecessary local DNS lookups"
                )
            rule_count += 1

        elif current_section == "MITM":
            if "=" not in line:
                errors.append(f"{path.name}:{line_no}: malformed [MITM] line '{line}'")
                continue
            k, v = (p.strip() for p in line.split("=", 1))
            if k in forbidden_mitm_keys:
                errors.append(
                    f"{path.name}:{line_no}: sensitive CA key '{k}' must never be committed"
                )
            elif k == "hostname" and v:
                for raw_host in v.removeprefix("%APPEND%").split(","):
                    host = raw_host.strip().lower()
                    if host:
                        ban = is_banned_mitm_host(host)
                        if ban:
                            errors.append(f"{path.name}:{line_no}: {ban}")

    if general_kv.get("always-reject-url-rewrite", "").lower() != "true":
        errors.append(f"{path.name}: [General] must set 'always-reject-url-rewrite = true'")
    if final_count != 1:
        errors.append(f"{path.name}: expected exactly 1 FINAL rule, found {final_count}")

    return rule_count


def main() -> int:
    if not MODULES_DIR.is_dir():
        print(f"ERROR: modules directory not found at {MODULES_DIR}", file=sys.stderr)
        return 1

    module_paths = sorted(MODULES_DIR.glob("*.sgmodule"))
    if not module_paths:
        print(f"ERROR: no .sgmodule files found in {MODULES_DIR}", file=sys.stderr)
        return 1

    errors: list[str] = []
    notes: list[str] = []
    modules = [parse_module(path, errors) for path in module_paths]

    check_cross_module_conflicts(modules, errors, notes)
    rewrite_test_count = run_rewrite_loop_tests(modules, errors)
    base_rule_count = validate_base_config(BASE_CONFIG_PATH, errors)

    total_rules = sum(len(m.rules) for m in modules)
    total_rewrites = sum(len(m.rewrites) for m in modules)
    total_mitm = len({h for m in modules for h in m.mitm_hosts})

    print(f"Validated {len(modules)} modules + 1 base config:")
    for mod in modules:
        print(
            f"  - {mod.name}: {len(mod.rules)} rules, "
            f"{len(mod.rewrites)} rewrites, {len(mod.mitm_hosts)} MITM hosts"
        )
    print(f"  - {BASE_CONFIG_PATH.name}: {base_rule_count} rules (clean template, zero secrets)")
    print(
        f"Summary: {total_rules} module rules, {base_rule_count} base rules, "
        f"{total_rewrites} URL rewrites, {total_mitm} unique MITM hosts, "
        f"{rewrite_test_count} rewrite/loop tests."
    )
    if notes:
        print(
            f"Cross-module precedence checks verified: {len(notes)} safe specific-over-broad pairs."
        )

    if errors:
        print(f"\nFAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  [ERROR] {err}", file=sys.stderr)
        return 1

    print("\nALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
