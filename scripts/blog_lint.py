#!/usr/bin/env python3
"""Content, formatting, security, and asset linter for D:\\blog.

Zero third-party dependencies (Python 3.12 stdlib only).
Scans all Markdown files under content/ and exits with code 1 on errors.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import NamedTuple


class Finding(NamedTuple):
    level: str  # "ERROR" | "WARN"
    rule: str
    path: str
    line: int
    message: str


KNOWN_CATEGORIES = {
    "AI & Deep Learning",
    "Java & Spring",
    "JavaScript",
    "DevOps & Infra",
    "Software Engineering",
    "Web & Network",
    "English",
}

DEPRECATED_CATEGORIES = {"dev"}

REQUIRED_POST_KEYS = ("title", "date", "categories", "summary")

# Patterns
WIKILINK_RE = re.compile(r"\[\[[^\]]+\]\]")
HIGHLIGHT_RE = re.compile(r"==[^=\n]+==")
MARK_TAG_RE = re.compile(r"<mark\b", re.IGNORECASE)
BOLD_KO_TRAP_RE = re.compile(r"\*\*[^*\n]+[)\]\'\"%]\*\*[가-힣]")
SCRIPT_TAG_RE = re.compile(r"<script\b", re.IGNORECASE)
INLINE_HANDLER_RE = re.compile(
    r"<[^>]*\bon(?:error|load|click|mouseover|focus)\s*=", re.IGNORECASE
)
MD_IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")
FILE_URI_RE = re.compile(r"file:///", re.IGNORECASE)
DATAVIEW_FENCE_RE = re.compile(r"^(?:`{3,}|~{3,})\s*dataview(?:js)?\b", re.IGNORECASE)

# Math detection (carefully avoids shell vars like $env:FOO or prices like $100)
BLOCK_MATH_RE = re.compile(r"\$\$|\\\[[\s\S]*?\\\]")
INLINE_PAREN_MATH_RE = re.compile(r"\\\([^)\n]+\\\)")
INLINE_DOLLAR_MATH_RE = re.compile(
    r"(?<!\\|\$)\$(?!\s|\$)([^\$\n]*?(?:[\\^_{}=<>]|(?<![A-Za-z0-9])[A-Za-z](?![A-Za-z0-9:]))[^\$\n]*?)(?<!\s)\$(?!\$|\d)"
)

# Generic sensitive paths & secret patterns (no personal/company identifiers hardcoded).
# Load private terms via BLOG_LINT_FORBIDDEN_TERMS env var (comma-separated)
# or a gitignored .blog_lint.local file in the repository root (one term per line).
SENSITIVE_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("local-obsidian-path", re.compile(r"[A-Za-z]:\\+obsidian", re.IGNORECASE), "Local vault path detected"),
    ("local-user-path", re.compile(r"[A-Za-z]:\\+Users\\+(?!<)[^\\/\s<>\"'`]+", re.IGNORECASE), "Local Windows user path detected"),
    ("secret-github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "Possible GitHub token detected"),
    ("secret-openai-key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "Possible API secret key detected"),
    ("secret-google-key", re.compile(r"\bAIza[A-Za-z0-9_-]{30,}\b"), "Possible Google API key detected"),
]


def load_custom_sensitive_patterns(
    repo_root: Path,
) -> list[tuple[str, re.Pattern[str], str]]:
    """Load private forbidden terms from env var and optional local ignore file."""
    raw_terms: list[str] = []

    env_val = os.environ.get("BLOG_LINT_FORBIDDEN_TERMS", "")
    if env_val.strip():
        raw_terms.extend(t.strip() for t in env_val.split(",") if t.strip())

    local_file = repo_root / ".blog_lint.local"
    if local_file.is_file():
        for line in local_file.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                raw_terms.append(stripped)

    patterns: list[tuple[str, re.Pattern[str], str]] = []
    seen: set[str] = set()
    for term in raw_terms:
        if term in seen:
            continue
        seen.add(term)
        if term.startswith("re:"):
            expr = term[3:].strip()
            if not expr:
                continue
            patterns.append(
                ("custom-forbidden-term", re.compile(expr), "Forbidden term matched (custom rule)")
            )
        else:
            # Allow blog title suffix ("<id>'s journal") while blocking bare identifier leaks.
            expr = rf"\b{re.escape(term)}\b(?!'s\s+journal)"
            patterns.append(
                (
                    "custom-forbidden-term",
                    re.compile(expr, re.IGNORECASE),
                    "Forbidden term matched (custom rule)",
                )
            )
    return patterns


def split_frontmatter(text: str) -> tuple[dict[str, str], str, int]:
    """Return (simple_frontmatter_map, body_text, body_start_line_1indexed)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, 1

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, text, 1

    fm_lines = lines[1:end_idx]
    fm: dict[str, str] = {}
    current_key: str | None = None
    for line in fm_lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$", line)
        if m:
            current_key = m.group(1).strip()
            fm[current_key] = m.group(2).strip()
        elif current_key and line.startswith((" ", "\t", "-")):
            fm[current_key] = (fm[current_key] + " " + line.strip()).strip()

    body = "\n".join(lines[end_idx + 1 :])
    return fm, body, end_idx + 2


def parse_yaml_list(raw: str) -> list[str]:
    """Parse simple inline `[a, b]` or dash-prefixed YAML list text."""
    raw = raw.strip()
    if not raw:
        return []
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [item.strip().strip("\"'") for item in inner.split(",") if item.strip()]
    if raw.startswith("-"):
        items = re.split(r"(?:^|\s)-\s+", raw)
        return [item.strip().strip("\"'") for item in items if item.strip()]
    return [raw.strip("\"'")]


def mask_code_segments(body: str) -> tuple[str, list[tuple[int, str]]]:
    """Mask fenced code blocks and inline code spans while preserving line numbers.

    Returns (masked_body, list_of_(line_no, fence_line)_for_dataview_checks).
    """
    out_lines: list[str] = []
    dataview_hits: list[tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for idx, line in enumerate(body.splitlines(), start=1):
        stripped = line.lstrip()
        fence_match = re.match(r"^(`{3,}|~{3,})", stripped)
        if not in_fence:
            if fence_match:
                if DATAVIEW_FENCE_RE.match(stripped):
                    dataview_hits.append((idx, stripped))
                in_fence = True
                fence_char = fence_match.group(1)[0]
                fence_len = len(fence_match.group(1))
                out_lines.append("")
                continue
            # Mask inline code spans `...` (preserve length safely with spaces)
            masked = re.sub(
                r"(`+)(?!`)(.+?)(?<!`)\1(?!`)",
                lambda m: " " * len(m.group(0)),
                line,
            )
            out_lines.append(masked)
        else:
            close_re = re.compile(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$")
            if close_re.match(stripped):
                in_fence = False
                fence_char = ""
                fence_len = 0
            out_lines.append("")

    return "\n".join(out_lines), dataview_hits


def has_math_syntax(masked_body: str) -> bool:
    if BLOCK_MATH_RE.search(masked_body):
        return True
    if INLINE_PAREN_MATH_RE.search(masked_body):
        return True
    for line in masked_body.splitlines():
        if INLINE_DOLLAR_MATH_RE.search(line):
            return True
    return False


def lint_file(
    path: Path,
    repo_root: Path,
    forbid_dev_category: bool,
    sensitive_patterns: list[tuple[str, re.Pattern[str], str]],
) -> list[Finding]:
    findings: list[Finding] = []
    rel = path.relative_to(repo_root).as_posix()
    text = path.read_text(encoding="utf-8")
    fm, body, body_start = split_frontmatter(text)
    is_post = rel.startswith("content/posts/") and not rel.endswith("_index.md")
    is_special = path.name in {"archives.md", "search.md", "_index.md"}

    # 1. Frontmatter schema checks for posts
    if is_post:
        for key in REQUIRED_POST_KEYS:
            val = fm.get(key, "").strip().strip("\"'")
            if not val or val in {"[]"}:
                findings.append(
                    Finding("ERROR", "frontmatter-missing", rel, 1, f"Missing required frontmatter field '{key}'")
                )

        categories = parse_yaml_list(fm.get("categories", ""))
        for cat in categories:
            if forbid_dev_category and cat.lower() in DEPRECATED_CATEGORIES:
                findings.append(
                    Finding(
                        "ERROR",
                        "deprecated-category",
                        rel,
                        1,
                        f"Deprecated category '{cat}' is forbidden; move to a standard category",
                    )
                )
            elif cat not in KNOWN_CATEGORIES and cat.lower() not in DEPRECATED_CATEGORIES:
                findings.append(
                    Finding(
                        "WARN",
                        "custom-category",
                        rel,
                        1,
                        f"New/custom category '{cat}' (allowed; verify spelling if unintended)",
                    )
                )

    masked_body, dataview_hits = mask_code_segments(body)

    # 2. Dataview blocks (even inside code fences)
    for rel_line, fence_line in dataview_hits:
        findings.append(
            Finding(
                "ERROR",
                "obsidian-dataview",
                rel,
                body_start + rel_line - 1,
                f"Obsidian dataview block left behind: {fence_line}",
            )
        )

    # 3. Duplicate H1, Obsidian syntax, bold-Korean trap, security HTML (outside code)
    first_nonempty_checked = False
    for idx, line in enumerate(masked_body.splitlines(), start=1):
        lineno = body_start + idx - 1
        stripped = line.strip()

        if is_post and not first_nonempty_checked and stripped:
            first_nonempty_checked = True
            if re.match(r"^#\s+\S", stripped):
                findings.append(
                    Finding(
                        "ERROR",
                        "duplicate-h1",
                        rel,
                        lineno,
                        "Body starts with H1 ('# ...'); remove duplicate title (already rendered from frontmatter)",
                    )
                )

        if WIKILINK_RE.search(line):
            findings.append(
                Finding("ERROR", "obsidian-wikilink", rel, lineno, f"Residual wikilink: {line.strip()[:90]}")
            )
        if HIGHLIGHT_RE.search(line):
            findings.append(
                Finding("ERROR", "obsidian-highlight", rel, lineno, f"Residual ==highlight==: {line.strip()[:90]}")
            )
        if MARK_TAG_RE.search(line):
            findings.append(
                Finding("ERROR", "obsidian-mark-tag", rel, lineno, f"Residual <mark> tag: {line.strip()[:90]}")
            )
        if BOLD_KO_TRAP_RE.search(line):
            match = BOLD_KO_TRAP_RE.search(line)
            snippet = match.group(0) if match else ""
            findings.append(
                Finding(
                    "ERROR",
                    "bold-korean-trap",
                    rel,
                    lineno,
                    f"CommonMark bold + Korean particle trap ({snippet}); use <strong>...</strong>",
                )
            )
        if SCRIPT_TAG_RE.search(line):
            findings.append(
                Finding("ERROR", "unsafe-script-tag", rel, lineno, "Raw <script> tag inside Markdown content")
            )
        if INLINE_HANDLER_RE.search(line):
            findings.append(
                Finding("ERROR", "unsafe-inline-handler", rel, lineno, "Inline HTML event handler inside Markdown content")
            )
        if FILE_URI_RE.search(line):
            findings.append(
                Finding("ERROR", "local-file-uri", rel, lineno, "Local file:/// URI left in Markdown content")
            )

        # 4. Local image integrity
        for img_match in MD_IMAGE_RE.finditer(line):
            dest = img_match.group(1).strip()
            if dest.startswith(("http://", "https://", "data:", "#")):
                continue
            clean_dest = dest.split("#", 1)[0].split("?", 1)[0]
            candidates = [
                path.parent / clean_dest.lstrip("./"),
                repo_root / "static" / clean_dest.lstrip("/"),
                repo_root / "content" / clean_dest.lstrip("/"),
            ]
            if not any(c.is_file() for c in candidates):
                findings.append(
                    Finding(
                        "ERROR",
                        "broken-local-image",
                        rel,
                        lineno,
                        f"Local image not found: '{dest}'",
                    )
                )

    # 5. Math frontmatter consistency
    if not is_special:
        math_enabled = fm.get("math", "").strip().lower() == "true"
        if has_math_syntax(masked_body) and not math_enabled:
            findings.append(
                Finding(
                    "ERROR",
                    "math-flag-missing",
                    rel,
                    1,
                    "Math expression detected in body, but 'math: true' is missing in frontmatter",
                )
            )

    # 6. Sensitive info / local path leak check across FULL body (including code blocks)
    for idx, line in enumerate(body.splitlines(), start=1):
        lineno = body_start + idx - 1
        for rule, pat, msg in sensitive_patterns:
            m = pat.search(line)
            if m:
                findings.append(Finding("ERROR", rule, rel, lineno, f"{msg}: '{m.group(0)}'"))

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint Hugo blog Markdown content.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Blog repository root (default: parent of scripts/)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Enable strict CI mode (errors always exit 1)",
    )
    parser.add_argument(
        "--forbid-dev-category",
        action="store_true",
        help="Fail if any post uses the deprecated 'Dev' category",
    )
    args = parser.parse_args()

    repo_root = args.root.resolve()
    content_dir = repo_root / "content"
    if not content_dir.is_dir():
        print(f"[FATAL] content directory not found: {content_dir}", file=sys.stderr)
        return 2

    custom_patterns = load_custom_sensitive_patterns(repo_root)
    sensitive_patterns = SENSITIVE_PATTERNS + custom_patterns

    md_files = sorted(content_dir.rglob("*.md"))
    all_findings: list[Finding] = []
    for md in md_files:
        all_findings.extend(
            lint_file(md, repo_root, args.forbid_dev_category, sensitive_patterns)
        )

    errors = [f for f in all_findings if f.level == "ERROR"]
    warnings = [f for f in all_findings if f.level == "WARN"]

    for f in all_findings:
        print(f"[{f.level}] {f.rule} | {f.path}:{f.line} | {f.message}")

    print(
        f"\nScanned {len(md_files)} markdown file(s) "
        f"(custom rules: {len(custom_patterns)}): "
        f"{len(errors)} error(s), {len(warnings)} warning(s)."
    )

    if errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
