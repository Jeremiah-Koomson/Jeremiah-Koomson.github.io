#!/usr/bin/env python3
"""Dependency-free source checks for this static portfolio."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HTML_FILES = [Path("index.html"), Path("projects/jehsl.html")]
REQUIRED_CSP = [
    "default-src 'self'", "base-uri 'none'", "connect-src 'none'",
    "form-action 'none'", "frame-src 'none'", "object-src 'none'",
    "script-src 'self'", "style-src 'self'", "upgrade-insecure-requests",
]
errors = []

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []
        self.scripts = []
        self.csp = None
        self.inline_handlers = []
        self.inline_script = False
        self.script_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                errors.append(f"Duplicate id: {attrs['id']}")
            self.ids.add(attrs["id"])
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "content-security-policy":
            self.csp = attrs.get("content", "")
        if tag == "meta" and attrs.get("name", "").lower() == "referrer":
            if attrs.get("content") != "strict-origin-when-cross-origin":
                errors.append("Referrer policy meta tag is missing or too permissive.")
        for key in attrs:
            if key.lower().startswith("on"):
                self.inline_handlers.append(key)
        if tag == "script":
            self.script_depth += 1
            if attrs.get("src"):
                self.scripts.append(attrs["src"])
            else:
                self.inline_script = True
        for key in ("href", "src"):
            if attrs.get(key):
                self.links.append((tag, key, attrs[key], attrs.get("target"), attrs.get("rel", "")))

    def handle_endtag(self, tag):
        if tag == "script" and self.script_depth:
            self.script_depth -= 1

    def handle_data(self, data):
        if self.script_depth and data.strip():
            self.inline_script = True

def check(condition, message):
    if not condition:
        errors.append(message)

for relpath in HTML_FILES:
    file = ROOT / relpath
    check(file.is_file(), f"Missing HTML page: {relpath}")
    if not file.is_file():
        continue
    parser = PageParser()
    parser.feed(file.read_text(encoding="utf-8"))
    parser.close()
    check(bool(parser.csp), f"{relpath}: CSP meta tag missing.")
    if parser.csp:
        for directive in REQUIRED_CSP:
            check(directive in parser.csp, f"{relpath}: CSP missing {directive}.")
        check("'unsafe-inline'" not in parser.csp and "'unsafe-eval'" not in parser.csp,
              f"{relpath}: unsafe CSP source expression found.")
    check(not parser.inline_handlers, f"{relpath}: inline event handler(s): {parser.inline_handlers}")
    check(not parser.inline_script, f"{relpath}: inline script detected; keep JavaScript in local files.")
    page_dir = (ROOT / relpath).parent
    for tag, key, raw_url, target, rel in parser.links:
        if raw_url.startswith("#"):
            fragment = raw_url[1:]
            check(not fragment or fragment in parser.ids,
                  f"{relpath}: missing in-page anchor #{fragment}")
            continue
        parsed = urlsplit(raw_url)
        if parsed.scheme.lower() == "javascript":
            errors.append(f"{relpath}: javascript: URL found: {raw_url}")
            continue
        if parsed.scheme.lower() in ("mailto", "tel", "data"):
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

for js in (ROOT / "assets/js").glob("*.js"):
    content = js.read_text(encoding="utf-8")
    check(not re.search(r"\beval\s*\(", content), f"{js.relative_to(ROOT)}: eval() found.")
    check(not re.search(r"\binnerHTML\b", content), f"{js.relative_to(ROOT)}: innerHTML found.")

check((ROOT / "assets/docs/Jeremiah_Koomson_CV.pdf").is_file(),
      "Downloadable CV file is missing.")

if errors:
    print("Portfolio security checks FAILED:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print("Portfolio security checks passed.")
print("Note: source checks are not a live-hosting audit or penetration test.")
