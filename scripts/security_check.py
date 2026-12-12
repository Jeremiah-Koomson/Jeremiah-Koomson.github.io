#!/usr/bin/env python3
"""Dependency-free source checks for this static portfolio.

These checks are guardrails, not a substitute for a professional security test.
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HTML_FILES = sorted(path.relative_to(ROOT) for path in ROOT.rglob("*.html") if ".git" not in path.parts)
TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".md", ".py", ".yml", ".yaml", ".toml", ".txt"}
REQUIRED_CSP = [
    "default-src 'self'", "base-uri 'none'", "connect-src 'none'",
    "form-action 'none'", "frame-src 'none'", "object-src 'none'",
    "font-src 'self'", "img-src 'self'", "script-src 'self'",
    "style-src 'self'", "worker-src 'none'", "upgrade-insecure-requests",
]
SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "private-key material"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access-key identifier"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "GitHub token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b"), "GitHub fine-grained token"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"), "Slack token"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"), "Google API key"),
]
errors = []

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []
        self.csp_values = []
        self.referrer_policy = None
        self.inline_handlers = []
        self.inline_script = False
        self.inline_style = False
        self.script_depth = 0
        self.style_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                errors.append(f"Duplicate id: {attrs['id']}")
            self.ids.add(attrs["id"])
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "content-security-policy":
            self.csp_values.append(attrs.get("content", ""))
        if tag == "meta" and attrs.get("name", "").lower() == "referrer":
            self.referrer_policy = attrs.get("content", "")
        for key in attrs:
            if key.lower().startswith("on"):
                self.inline_handlers.append(key)
        if "style" in attrs:
            self.inline_style = True
        if tag == "script":
            self.script_depth += 1
            if not attrs.get("src"):
                self.inline_script = True
        if tag == "style":
            self.style_depth += 1
            self.inline_style = True
        for key in ("href", "src"):
            if attrs.get(key):
                self.links.append((tag, key, attrs[key], attrs.get("target"), attrs.get("rel", "")))

    def handle_endtag(self, tag):
        if tag == "script" and self.script_depth:
            self.script_depth -= 1
        if tag == "style" and self.style_depth:
            self.style_depth -= 1

    def handle_data(self, data):
        if self.script_depth and data.strip():
            self.inline_script = True
        if self.style_depth and data.strip():
            self.inline_style = True

def check(condition, message):
    if not condition:
        errors.append(message)

def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""

# Validate every HTML page and its local references.
check(bool(HTML_FILES), "No HTML pages found to validate.")
for relpath in HTML_FILES:
    file = ROOT / relpath
    check(file.is_file(), f"Missing HTML page: {relpath}")
    if not file.is_file():
        continue
    parser = PageParser()
    parser.feed(file.read_text(encoding="utf-8"))
    parser.close()
    check(len(parser.csp_values) == 1, f"{relpath}: expected exactly one CSP meta tag.")
    if parser.csp_values:
        csp = parser.csp_values[0]
        for directive in REQUIRED_CSP:
            check(directive in csp, f"{relpath}: CSP missing {directive}.")
        check("'unsafe-inline'" not in csp and "'unsafe-eval'" not in csp,
              f"{relpath}: unsafe CSP source expression found.")
    check(parser.referrer_policy == "strict-origin-when-cross-origin",
          f"{relpath}: strict referrer policy meta tag missing or incorrect.")
    check(not parser.inline_handlers, f"{relpath}: inline event handler(s): {parser.inline_handlers}")
    check(not parser.inline_script, f"{relpath}: inline script detected; keep JavaScript in local files.")
    check(not parser.inline_style, f"{relpath}: inline style detected; keep CSS in local files.")

    page_dir = (ROOT / relpath).parent
    for tag, key, raw_url, target, rel in parser.links:
        parsed = urlsplit(raw_url)
        if parsed.scheme.lower() == "javascript":
            errors.append(f"{relpath}: javascript: URL found.")
            continue
        if raw_url.startswith("#"):
            fragment = unquote(raw_url[1:])
            check(not fragment or fragment in parser.ids,
                  f"{relpath}: missing in-page anchor #{fragment}")
            continue
        if parsed.scheme.lower() in ("mailto", "tel"):
            continue
        if parsed.scheme or parsed.netloc:
            if target == "_blank":
                rel_tokens = set(rel.lower().split())
                check({"noopener", "noreferrer"}.issubset(rel_tokens),
                      f"{relpath}: external _blank link lacks noopener noreferrer: {raw_url}")
            continue
        path = unquote(parsed.path)
        if not path:
            target_path = ROOT / relpath
        elif path.startswith("/"):
            target_path = ROOT / path.lstrip("/")
        else:
            target_path = (page_dir / path).resolve()
        try:
            target_path.relative_to(ROOT.resolve())
        except ValueError:
            errors.append(f"{relpath}: local path escapes repository: {raw_url}")
            continue
        if target_path.is_dir():
            target_path = target_path / "index.html"
        check(target_path.is_file(), f"{relpath}: missing local {key} target: {raw_url}")
        if parsed.fragment and target_path.suffix.lower() == ".html" and target_path.is_file():
            target_parser = PageParser()
            target_parser.feed(target_path.read_text(encoding="utf-8"))
            check(unquote(parsed.fragment) in target_parser.ids,
                  f"{relpath}: missing target anchor in {raw_url}")

# Check local JavaScript for common unsafe DOM/code-execution sinks.
for js in (ROOT / "assets/js").rglob("*.js"):
    source = read_text(js)
    for pattern, label in [
        (r"\beval\s*\(", "eval()"),
        (r"\binnerHTML\b", "innerHTML"),
        (r"\bouterHTML\b", "outerHTML"),
        (r"\binsertAdjacentHTML\s*\(", "insertAdjacentHTML()"),
        (r"\bdocument\s*\.\s*write\s*\(", "document.write()"),
        (r"\bnew\s+Function\s*\(", "Function constructor"),
    ]:
        check(not re.search(pattern, source), f"{js.relative_to(ROOT)}: {label} found.")

# Local stylesheets must not silently introduce remote imports or resources.
for css in (ROOT / "assets/css").rglob("*.css"):
    source = read_text(css)
    check(not re.search(r"@import\s+(?:url\()?\s*['\"]?https?://", source, re.I),
          f"{css.relative_to(ROOT)}: remote CSS @import found.")
    for resource in re.findall(r"url\(\s*['\"]?([^'\"\)]+)", source, re.I):
        parsed = urlsplit(resource.strip())
        check(not parsed.scheme and not parsed.netloc and not resource.strip().startswith("//"),
              f"{css.relative_to(ROOT)}: remote CSS resource found: {resource.strip()}")

# Scan text source/configuration files for common high-confidence credential formats.
# PDFs and image assets are intentionally excluded from this text scan.
for path in ROOT.rglob("*"):
    if not path.is_file() or ".git" in path.parts or path.suffix.lower() not in TEXT_SUFFIXES:
        continue
    source = read_text(path)
    if not source:
        continue
    for pattern, label in SECRET_PATTERNS:
        check(not pattern.search(source), f"{path.relative_to(ROOT)}: possible {label} detected.")

check((ROOT / "assets/docs/Jeremiah_Koomson_CV.pdf").is_file(),
      "Downloadable CV file is missing.")

if errors:
    print("Portfolio security checks FAILED:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print("Portfolio security checks passed.")
print("Checks include CSP/referrer policy, inline code, local links, JavaScript sinks, remote CSS resources and common secret formats.")
print("Note: source checks are not a live-hosting audit, comprehensive secret scanner or penetration test.")
