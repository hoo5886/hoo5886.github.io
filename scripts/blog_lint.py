#!/usr/bin/env python3
"""Content, formatting, security, and asset linter for D:\\blog.

Zero third-party dependencies (Python 3.12 stdlib only).
Scans all Markdown files under content/ and exits with code 1 on errors.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
from pathlib import Path
from typing import NamedTuple


# 린트 검사 결과(심각도, 규칙명, 파일 경로, 줄 번호, 메시지)를 담는 데이터 구조
class Finding(NamedTuple):
    level: str  # "ERROR" | "WARN"
    rule: str
    path: str
    line: int
    message: str


# 마크다운 본문에서 파싱한 펜스 코드 블록의 위치·들여쓰기·언어·내부 줄 정보를 담는 데이터 구조
class CodeFence(NamedTuple):
    open_line: int  # 본문 기준 1-indexed 시작 줄
    close_line: int | None  # 본문 기준 1-indexed 종료 줄 (미종료 시 None)
    open_indent: int  # 탭 4칸 기준 여는 펜스 들여쓰기 칸 수
    close_indent: int | None  # 탭 4칸 기준 닫는 펜스 들여쓰기 칸 수
    lang: str  # 정보 문자열 첫 토큰(소문자)
    fence_marker: str  # 여는 펜스 기호(예: "```", "~~~")
    body_lines: list[str]  # 여는 펜스와 닫는 펜스 사이의 원본 줄 목록
    effective_body_lines: list[str]  # CommonMark 기준 펜스가 유효하게 유지된 구간의 줄 목록
    less_indented_lines: list[tuple[int, int]]  # (본문 상대 줄 번호, 들여쓰기) — open_indent 미만인 비어 있지 않은 본문 줄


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
FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")
FOOTNOTE_DEF_RE = re.compile(r"^\s{0,3}\[\^([^\s\]]+)\]:")
FOOTNOTE_REF_RE = re.compile(r"(?<!\\)\[\^([^\s\]]+)\](?!:|\()")
EMPTY_LIST_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s*$")
DISPLAY_MATH_IN_LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(?:\$\$|\\\[)")
UNESCAPED_DD_RE = re.compile(r"(?<!\\)(?:\\\\)*(\$\$)")
UNESCAPED_BRACKET_OPEN_RE = re.compile(r"(?<!\\)(?:\\\\)*(\\\[)")
UNESCAPED_BRACKET_CLOSE_RE = re.compile(r"(?<!\\)(?:\\\\)*(\\\])")
RAW_LATEX_RE = re.compile(
    r"(?<![A-Za-z0-9\\:])\\(?:"
    r"rightarrow|leftarrow|Rightarrow|Leftarrow|leftrightarrow|Leftrightarrow|"
    r"frac|sum|prod|int|infty|approx|times|cdot|"
    r"alpha|beta|gamma|delta|theta|lambda|sigma|omega|"
    r"partial|nabla|log|exp|sqrt|"
    r"leq|geq|neq|equiv|propto|forall|exists|in|notin|subset|subseteq|cup|cap|"
    r"mathbb|mathcal|mathbf|mathrm|text|overline|hat|tilde"
    r")\b(?![\\/])"
)
HTML_ARTICLE_RE = re.compile(
    r"<article\b[^>]*class=[\"']?(?:[^\"'>]*\s)?post-single(?:\s[^\"'>]*)?[\"']?[^>]*>([\s\S]*?)</article>",
    re.IGNORECASE,
)
HTML_BODY_RE = re.compile(r"<body\b[^>]*>([\s\S]*?)</body>", re.IGNORECASE)
HTML_MERMAID_RE = re.compile(
    r"<pre\b[^>]*class=[\"']?(?:[^\"'>]*\s)?mermaid(?:\s[^\"'>]*)?[\"']?[^>]*>([\s\S]*?)</pre>",
    re.IGNORECASE,
)
HTML_STRIP_NON_PROSE_RE = re.compile(
    r"<!--[\s\S]*?-->|<script\b[\s\S]*?</script>|<style\b[\s\S]*?</style>|"
    r"<pre\b[\s\S]*?</pre>|<code\b[\s\S]*?</code>",
    re.IGNORECASE,
)
HTML_STRIP_SCRIPT_STYLE_RE = re.compile(
    r"<!--[\s\S]*?-->|<script\b[\s\S]*?</script>|<style\b[\s\S]*?</style>",
    re.IGNORECASE,
)
HTML_TAG_RE = re.compile(r"<[^>]+>")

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


# 환경변수(BLOG_LINT_FORBIDDEN_TERMS)와 .blog_lint.local에서 사용자 정의 금지어 정규식 목록을 로드한다.
# 're:' 접두사는 정규식 그대로, 일반 단어는 블로그 제목 접미사("<id>'s journal")만 예외로 두고 단어 경계 매칭한다.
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


# 마크다운 원문에서 YAML 프론트매터('---' 블록)를 분리해 (키-값 딕셔너리, 본문, 본문 시작 줄 번호)를 반환한다.
# 프론트매터가 없거나 닫히지 않았으면 빈 딕셔너리와 전체 원문, 시작 줄 번호 1을 돌려준다.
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


# 프론트매터의 단순 YAML 리스트 문자열('[a, b]' 또는 '- a' 형식)을 파싱해 문자열 리스트로 반환한다.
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


# 탭을 4칸 기준으로 펼쳐 줄 앞의 들여쓰기 칸 수를 반환한다.
def expand_indent(line: str) -> int:
    expanded = line.expandtabs(4)
    return len(expanded) - len(expanded.lstrip(" "))


# 줄 번호를 유지한 채 펜스 코드 블록(```, ~~~)과 인라인 코드(`...`)를 비우거나 공백으로 마스킹한다.
# 동시에 코드 펜스의 들여쓰기·종료 여부·유효 본문을 기록해 구조 오류 검사에 활용한다.
# 반환값은 (마스킹된 본문, dataview/dataviewjs 펜스 목록, 파싱된 CodeFence 목록)이다.
def mask_code_segments(
    body: str,
) -> tuple[str, list[tuple[int, str]], list[CodeFence]]:
    """Mask fenced code blocks and inline code spans while preserving line numbers.

    Returns (masked_body, dataview_hits, code_fences).
    """
    out_lines: list[str] = []
    dataview_hits: list[tuple[int, str]] = []
    code_fences: list[CodeFence] = []

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_marker = ""
    open_line = 0
    open_indent = 0
    lang = ""
    body_lines: list[str] = []
    effective_body_lines: list[str] = []
    less_indented_lines: list[tuple[int, int]] = []
    broken_by_indent = False

    for idx, line in enumerate(body.splitlines(), start=1):
        stripped = line.lstrip(" \t")
        indent = expand_indent(line)
        if not in_fence:
            fence_match = FENCE_OPEN_RE.match(stripped)
            if fence_match:
                marker = fence_match.group(1)
                info = fence_match.group(2).strip()
                # CommonMark: 백틱 펜스의 정보 문자열에는 백틱이 올 수 없으므로 인라인 코드로 취급한다.
                if marker[0] != "`" or "`" not in info:
                    if DATAVIEW_FENCE_RE.match(stripped):
                        dataview_hits.append((idx, stripped))
                    in_fence = True
                    fence_char = marker[0]
                    fence_len = len(marker)
                    fence_marker = marker
                    open_line = idx
                    open_indent = indent
                    lang = info.split()[0].lower() if info else ""
                    body_lines = []
                    effective_body_lines = []
                    less_indented_lines = []
                    broken_by_indent = False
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
            # CommonMark: 여는 블록 기준 4칸 이상 들여쓴 닫는 펜스는 코드 본문으로 취급된다.
            is_closing = bool(close_re.match(stripped)) and indent < open_indent + 4
            if is_closing:
                code_fences.append(
                    CodeFence(
                        open_line=open_line,
                        close_line=idx,
                        open_indent=open_indent,
                        close_indent=indent,
                        lang=lang,
                        fence_marker=fence_marker,
                        body_lines=body_lines,
                        effective_body_lines=effective_body_lines,
                        less_indented_lines=less_indented_lines,
                    )
                )
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_marker = ""
                open_line = 0
                open_indent = 0
                lang = ""
                body_lines = []
                effective_body_lines = []
                less_indented_lines = []
                broken_by_indent = False
            else:
                body_lines.append(line)
                if stripped and open_indent > 0 and indent < open_indent:
                    less_indented_lines.append((idx, indent))
                    broken_by_indent = True
                elif not broken_by_indent:
                    effective_body_lines.append(line)
            out_lines.append("")

    if in_fence:
        code_fences.append(
            CodeFence(
                open_line=open_line,
                close_line=None,
                open_indent=open_indent,
                close_indent=None,
                lang=lang,
                fence_marker=fence_marker,
                body_lines=body_lines,
                effective_body_lines=effective_body_lines,
                less_indented_lines=less_indented_lines,
            )
        )

    return "\n".join(out_lines), dataview_hits, code_fences


# 한 줄에서 여닫는 블록 수식 구분자($$ 또는 \[...\]) 구간을 줄 번호를 유지하며 공백으로 마스킹한다.
def _mask_block_delimiter_line(
    line: str,
    in_dd_math: bool,
    in_bracket_math: bool,
) -> tuple[str, bool, bool]:
    chars = list(line)
    pos = 0
    length = len(line)

    while pos < length:
        if in_dd_math:
            m = UNESCAPED_DD_RE.search(line, pos)
            if not m:
                for i in range(pos, length):
                    chars[i] = " "
                break
            start, end = m.start(1), m.end(1)
            for i in range(pos, end):
                chars[i] = " "
            in_dd_math = False
            pos = end
        elif in_bracket_math:
            m = UNESCAPED_BRACKET_CLOSE_RE.search(line, pos)
            if not m:
                for i in range(pos, length):
                    chars[i] = " "
                break
            end = m.end(1)
            for i in range(pos, end):
                chars[i] = " "
            in_bracket_math = False
            pos = end
        else:
            m_dd = UNESCAPED_DD_RE.search(line, pos)
            m_br = UNESCAPED_BRACKET_OPEN_RE.search(line, pos)
            if not m_dd and not m_br:
                break
            if m_dd and (not m_br or m_dd.start(1) <= m_br.start(1)):
                start, end = m_dd.start(1), m_dd.end(1)
                for i in range(start, end):
                    chars[i] = " "
                in_dd_math = True
                pos = end
            else:
                assert m_br is not None
                start, end = m_br.start(1), m_br.end(1)
                for i in range(start, end):
                    chars[i] = " "
                in_bracket_math = True
                pos = end

    return "".join(chars), in_dd_math, in_bracket_math


# 코드가 마스킹된 본문에서 블록 수식($$...$$, \[...\])과 인라인 수식(\(...\), $...$)을 공백으로 마스킹한다.
def mask_math_segments(masked_body: str) -> str:
    out_lines: list[str] = []
    in_dd_math = False
    in_bracket_math = False

    for line in masked_body.splitlines():
        line, in_dd_math, in_bracket_math = _mask_block_delimiter_line(
            line, in_dd_math, in_bracket_math
        )
        line = INLINE_PAREN_MATH_RE.sub(lambda m: " " * len(m.group(0)), line)
        line = INLINE_DOLLAR_MATH_RE.sub(lambda m: " " * len(m.group(0)), line)
        out_lines.append(line)

    return "\n".join(out_lines)


# Mermaid 코드 블록의 유효 본문 줄(빈 줄·%% 주석 제외)이 1줄 이하인지 검사한다(세미콜론 한 줄 문법은 허용).
def is_empty_mermaid(lines: list[str]) -> bool:
    meaningful = [
        ln.strip()
        for ln in lines
        if ln.strip() and not ln.strip().startswith("%%")
    ]
    if len(meaningful) == 0:
        return True
    if len(meaningful) == 1 and ";" not in meaningful[0]:
        return True
    return False


# 코드 영역이 마스킹된 본문에 블록 수식($$, \[...\])이나 인라인 수식(\(...\), $...$)이 포함되어 있는지 판별한다.
def has_math_syntax(masked_body: str) -> bool:
    if BLOCK_MATH_RE.search(masked_body):
        return True
    if INLINE_PAREN_MATH_RE.search(masked_body):
        return True
    for line in masked_body.splitlines():
        if INLINE_DOLLAR_MATH_RE.search(line):
            return True
    return False


# 단일 마크다운 파일을 검사해 프론트매터 필수 항목·카테고리, 코드 펜스/Mermaid 구조, 각주·수식 정합성,
# Obsidian 잔재 문법, 한글 볼드 함정, 보안 위험 HTML, 로컬 이미지 존재 여부, 민감정보 유출을 점검한다.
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

    masked_body, dataview_hits, code_fences = mask_code_segments(body)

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

    # 2b. Code fence structural checks (unclosed, CommonMark indentation mismatch, empty Mermaid)
    for fence in code_fences:
        open_lineno = body_start + fence.open_line - 1
        lang_label = f" {fence.lang}" if fence.lang else ""

        if fence.close_line is None:
            findings.append(
                Finding(
                    "ERROR",
                    "unclosed-code-fence",
                    rel,
                    open_lineno,
                    f"Unclosed code fence ({fence.fence_marker}{lang_label}) reaches end of file",
                )
            )
        else:
            close_lineno = body_start + fence.close_line - 1
            if fence.open_indent > 0 and fence.less_indented_lines:
                first_rel, first_ind = fence.less_indented_lines[0]
                first_lineno = body_start + first_rel - 1
                findings.append(
                    Finding(
                        "ERROR",
                        "code-fence-indent-mismatch",
                        rel,
                        open_lineno,
                        f"Code fence ({fence.fence_marker}{lang_label}) opens at indent {fence.open_indent}, "
                        f"but {len(fence.less_indented_lines)} body line(s) are less indented "
                        f"(first at line {first_lineno}, indent {first_ind})",
                    )
                )
            elif (
                fence.open_indent > 0
                and fence.close_indent is not None
                and fence.close_indent < fence.open_indent
            ):
                findings.append(
                    Finding(
                        "ERROR",
                        "code-fence-indent-mismatch",
                        rel,
                        close_lineno,
                        f"Closing code fence indent ({fence.close_indent}) is less than opening fence "
                        f"at line {open_lineno} (indent {fence.open_indent})",
                    )
                )

        if fence.lang == "mermaid" and is_empty_mermaid(fence.effective_body_lines):
            findings.append(
                Finding(
                    "ERROR",
                    "empty-mermaid-block",
                    rel,
                    open_lineno,
                    "Mermaid block has 1 or fewer effective lines; diagram will render empty or broken",
                )
            )

    # 3. Duplicate H1, Obsidian syntax, bold-Korean trap, security HTML (outside code)
    raw_lines = body.splitlines()
    first_nonempty_checked = False
    for idx, line in enumerate(masked_body.splitlines(), start=1):
        lineno = body_start + idx - 1
        stripped = line.strip()
        raw_line = raw_lines[idx - 1]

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
        # 인라인 코드만 있는 항목(- `foo`)이 오탐되지 않도록 펜스 외부의 원본 줄로 검사한다.
        if line and EMPTY_LIST_BULLET_RE.match(raw_line):
            findings.append(
                Finding(
                    "WARN",
                    "empty-list-bullet",
                    rel,
                    lineno,
                    "Empty list bullet with no text",
                )
            )
        if DISPLAY_MATH_IN_LIST_RE.match(line):
            findings.append(
                Finding(
                    "WARN",
                    "display-math-in-list",
                    rel,
                    lineno,
                    "Display math attached directly to list bullet; place on its own line without bullet",
                )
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

    # 5. Math frontmatter consistency & block-math balance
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

    dd_open_lineno: int | None = None
    dd_count = 0
    for idx, line in enumerate(masked_body.splitlines(), start=1):
        lineno = body_start + idx - 1
        for _ in UNESCAPED_DD_RE.finditer(line):
            dd_count += 1
            if dd_count % 2 == 1:
                dd_open_lineno = lineno
            else:
                dd_open_lineno = None
    if dd_count % 2 != 0:
        findings.append(
            Finding(
                "ERROR",
                "unbalanced-block-math",
                rel,
                dd_open_lineno or body_start,
                f"Unbalanced '$$' display math delimiter (found {dd_count} occurrence(s))",
            )
        )

    # 5b. Unresolved footnotes & raw LaTeX commands outside code and math
    prose_without_math = mask_math_segments(masked_body)
    footnote_defs: set[str] = set()
    footnote_refs: list[tuple[int, str]] = []
    for idx, line in enumerate(prose_without_math.splitlines(), start=1):
        lineno = body_start + idx - 1
        def_match = FOOTNOTE_DEF_RE.match(line)
        if def_match:
            footnote_defs.add(def_match.group(1))
        else:
            for ref_match in FOOTNOTE_REF_RE.finditer(line):
                footnote_refs.append((lineno, ref_match.group(1)))

        latex_match = RAW_LATEX_RE.search(line)
        if latex_match:
            findings.append(
                Finding(
                    "ERROR",
                    "raw-latex-outside-math",
                    rel,
                    lineno,
                    f"Raw LaTeX command '{latex_match.group(0)}' outside math delimiters",
                )
            )

    for lineno, fn_id in footnote_refs:
        if fn_id not in footnote_defs:
            findings.append(
                Finding(
                    "ERROR",
                    "unresolved-footnote",
                    rel,
                    lineno,
                    f"Footnote reference '[^{fn_id}]' has no matching definition '[^{fn_id}]:'",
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


# 빌드된 HTML 산출물 디렉터리에서 검증 대상 게시글·소개 HTML 파일 목록을 수집한다.
def collect_html_files(html_dir: Path) -> list[Path]:
    posts_dir = html_dir / "posts"
    if posts_dir.is_dir():
        targets: list[Path] = []
        for candidate in sorted(posts_dir.rglob("index.html")):
            rel_parts = candidate.relative_to(posts_dir).parts
            if candidate.parent == posts_dir or "page" in rel_parts:
                continue
            targets.append(candidate)
        about_html = html_dir / "about" / "index.html"
        if about_html.is_file():
            targets.append(about_html)
        return targets
    return sorted(html_dir.rglob("*.html"))


# Hugo가 렌더링한 단일 HTML 파일에서 빈 Mermaid 블록과 코드 외부에 노출된 미파싱 각주([^id])를 검사한다.
def lint_html_file(path: Path, html_dir: Path) -> list[Finding]:
    findings: list[Finding] = []
    rel = path.relative_to(html_dir).as_posix()
    raw_html = path.read_text(encoding="utf-8", errors="ignore")

    article_match = HTML_ARTICLE_RE.search(raw_html)
    if article_match:
        scope = article_match.group(1)
        scope_offset = article_match.start(1)
    else:
        body_match = HTML_BODY_RE.search(raw_html)
        if body_match:
            scope = body_match.group(1)
            scope_offset = body_match.start(1)
        else:
            scope = raw_html
            scope_offset = 0

    clean_scope = HTML_STRIP_SCRIPT_STYLE_RE.sub("", scope)
    for m in HTML_MERMAID_RE.finditer(clean_scope):
        mermaid_src = html.unescape(m.group(1))
        if is_empty_mermaid(mermaid_src.splitlines()):
            lineno = raw_html.count("\n", 0, scope_offset + m.start()) + 1
            findings.append(
                Finding(
                    "ERROR",
                    "html-empty-mermaid",
                    rel,
                    lineno,
                    "Rendered <pre class=mermaid> block has 1 or fewer effective lines",
                )
            )

    prose_html = HTML_STRIP_NON_PROSE_RE.sub(" ", scope)
    prose_text = html.unescape(HTML_TAG_RE.sub(" ", prose_html))
    for m in FOOTNOTE_REF_RE.finditer(prose_text):
        fn_id = m.group(1)
        findings.append(
            Finding(
                "ERROR",
                "html-raw-footnote",
                rel,
                1,
                f"Unrendered footnote token '[^{fn_id}]' found in rendered HTML",
            )
        )

    return findings


# CLI 인자(--root, --strict, --forbid-dev-category, --html-dir)를 파싱해 content/ 마크다운과
# 선택적 HTML 빌드 산출물을 검사하고, 결과를 출력한 뒤 오류가 1건이라도 있으면 종료 코드 1을 반환한다.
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
    parser.add_argument(
        "--html-dir",
        type=Path,
        default=None,
        help="Optional Hugo build output directory to verify rendered HTML",
    )
    args = parser.parse_args()

    repo_root = args.root.resolve()
    content_dir = repo_root / "content"
    if not content_dir.is_dir():
        print(f"[FATAL] content directory not found: {content_dir}", file=sys.stderr)
        return 2

    html_dir: Path | None = None
    if args.html_dir is not None:
        html_dir = args.html_dir.resolve()
        if not html_dir.is_dir():
            print(f"[FATAL] html directory not found: {html_dir}", file=sys.stderr)
            return 2

    custom_patterns = load_custom_sensitive_patterns(repo_root)
    sensitive_patterns = SENSITIVE_PATTERNS + custom_patterns

    md_files = sorted(content_dir.rglob("*.md"))
    all_findings: list[Finding] = []
    for md in md_files:
        all_findings.extend(
            lint_file(md, repo_root, args.forbid_dev_category, sensitive_patterns)
        )

    html_files: list[Path] = []
    if html_dir is not None:
        html_files = collect_html_files(html_dir)
        for html_file in html_files:
            all_findings.extend(lint_html_file(html_file, html_dir))

    errors = [f for f in all_findings if f.level == "ERROR"]
    warnings = [f for f in all_findings if f.level == "WARN"]

    for f in all_findings:
        print(f"[{f.level}] {f.rule} | {f.path}:{f.line} | {f.message}")

    if html_dir is not None:
        print(
            f"\nScanned {len(md_files)} markdown file(s) and {len(html_files)} HTML file(s) "
            f"(custom rules: {len(custom_patterns)}): "
            f"{len(errors)} error(s), {len(warnings)} warning(s)."
        )
    else:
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
