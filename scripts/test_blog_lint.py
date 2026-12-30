#!/usr/bin/env python3
"""Unit tests for scripts/blog_lint.py structural and HTML verification rules."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blog_lint  # noqa: E402


BASE_FRONTMATTER = """---
title: "Test Post"
date: 2026-12-30T10:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["Test"]
summary: "Unit test post summary."
math: true
---
"""


# 임시 저장소에 단일 마크다운 파일을 작성하고 blog_lint.lint_file 결과를 반환한다.
def run_lint_on_markdown(body: str, rel: str = "content/posts/sample.md", math: bool = True) -> list[blog_lint.Finding]:
    fm = BASE_FRONTMATTER if math else BASE_FRONTMATTER.replace("math: true\n", "")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(fm + "\n" + body, encoding="utf-8")
        return blog_lint.lint_file(target, root, forbid_dev_category=True, sensitive_patterns=[])


# 코드 펜스·Mermaid·각주·수식·리스트 린트 규칙의 탐지(Positive) 및 통과(Negative) 케이스를 검증한다.
class BlogLintStructuralTests(unittest.TestCase):
    def test_code_fence_indent_mismatch_catches_less_indented_body(self) -> None:
        body = (
            "- item\n"
            "  ```mermaid\n"
            "  graph TD\n"
            "%% unindented comment\n"
            "A[Start] --> B[End]\n"
            "  ```\n"
        )
        findings = run_lint_on_markdown(body)
        rules = [f.rule for f in findings]
        self.assertIn("code-fence-indent-mismatch", rules)
        self.assertIn("empty-mermaid-block", rules)

    def test_code_fence_indent_mismatch_catches_unindented_closing_fence(self) -> None:
        body = (
            "- item\n"
            "  ```python\n"
            "  print('hello')\n"
            "```\n"
        )
        findings = run_lint_on_markdown(body, math=False)
        rules = [f.rule for f in findings]
        self.assertIn("code-fence-indent-mismatch", rules)
        self.assertNotIn("unclosed-code-fence", rules)

    def test_nested_list_consistently_indented_fence_passes(self) -> None:
        body = (
            "1. step\n"
            "   * sub-step\n"
            "     ```powershell\n"
            "     Get-ChildItem\n"
            "\n"
            "     Write-Host 'ok'\n"
            "     ```\n"
        )
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual(findings, [])

    def test_unclosed_code_fence_detected(self) -> None:
        body = "```python\nprint('oops')\n"
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual([f.rule for f in findings], ["unclosed-code-fence"])

    def test_closing_fence_indented_four_spaces_does_not_close_root_fence(self) -> None:
        body = "```python\nprint('hi')\n    ```\n"
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual([f.rule for f in findings], ["unclosed-code-fence"])

    def test_inline_backtick_triple_at_line_start_not_treated_as_fence(self) -> None:
        body = "```inline``` text follows.\n"
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual(findings, [])

    def test_empty_and_comment_only_mermaid_detected(self) -> None:
        body = "```mermaid\n%% comment\ngraph TD\n```\n"
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual([f.rule for f in findings], ["empty-mermaid-block"])

    def test_valid_mermaid_and_semicolon_oneliner_pass(self) -> None:
        body = (
            "```mermaid\n"
            "flowchart TD\n"
            "  A --> B\n"
            "```\n\n"
            "```mermaid\n"
            "flowchart LR; A-->B\n"
            "```\n"
        )
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual(findings, [])

    def test_unresolved_footnote_detected(self) -> None:
        body = "초월함수[^1] 설명입니다.\n"
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual([f.rule for f in findings], ["unresolved-footnote"])

    def test_defined_footnote_and_code_example_pass(self) -> None:
        body = (
            "초월함수[^1] 설명과 `[^ignored]` 코드 예시입니다.\n\n"
            "[^1]: 다항식으로 표현할 수 없는 함수\n"
        )
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual(findings, [])

    def test_unbalanced_block_math_detected(self) -> None:
        body = "$$\nx = 1\n"
        findings = run_lint_on_markdown(body)
        self.assertEqual([f.rule for f in findings], ["unbalanced-block-math"])

    def test_escaped_double_dollar_and_balanced_math_pass(self) -> None:
        body = (
            "리터럴 \\$$ 표기와 수식:\n\n"
            "$$\n"
            "a = \\frac{1}{2}\n"
            "$$\n"
        )
        findings = run_lint_on_markdown(body)
        self.assertEqual(findings, [])

    def test_raw_latex_outside_math_detected(self) -> None:
        body = "입력 →\\rightarrow→ 출력\n"
        findings = run_lint_on_markdown(body, math=False)
        self.assertEqual([f.rule for f in findings], ["raw-latex-outside-math"])

    def test_raw_latex_ignores_math_code_and_windows_paths(self) -> None:
        body = (
            "인라인 $a \\rightarrow b$ 수식과 `\\frac{1}{2}` 코드.\n\n"
            "$$\n"
            "\\sum_{i=1}^n x_i\n"
            "$$\n\n"
            "\\[\n"
            "\\approx 1.0\n"
            "\\]\n\n"
            "경로 예시: C:\\log\\app.txt 및 D:\\text\\note.txt 및 C:\\log\n"
        )
        findings = run_lint_on_markdown(body)
        self.assertEqual(findings, [])

    def test_raw_latex_outside_after_single_line_block_math_detected(self) -> None:
        body = "정상 $$a = 1$$ 이후 \\rightarrow 노출\n"
        findings = run_lint_on_markdown(body)
        self.assertEqual([f.rule for f in findings], ["raw-latex-outside-math"])

    def test_empty_bullet_and_display_math_in_list_warn(self) -> None:
        body = (
            "- \n"
            "- `code-only item`\n"
            "1. `numbered code item`\n"
            "- $$q_i = 1$$\n"
            "- $$\n"
            "  x = 2\n"
            "  $$\n"
        )
        findings = run_lint_on_markdown(body)
        levels_and_rules = [(f.level, f.rule) for f in findings]
        self.assertEqual(
            levels_and_rules,
            [
                ("WARN", "empty-list-bullet"),
                ("WARN", "display-math-in-list"),
                ("WARN", "display-math-in-list"),
            ],
        )


# 빌드된 HTML 검증(--html-dir) 로직과 CLI 종료 코드를 검증한다.
class BlogLintHtmlTests(unittest.TestCase):
    def test_html_empty_mermaid_and_raw_footnote_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_dir = Path(tmp)
            post_dir = html_dir / "posts" / "broken"
            post_dir.mkdir(parents=True)
            page = post_dir / "index.html"
            page.write_text(
                "<html><body><article class=post-single>"
                "<script type='application/ld+json'>{\"body\":\"[^1]\"}</script>"
                "<pre class=mermaid>graph TD</pre>"
                "<p>초월함수[^1] 와 <code>[^example]</code></p>"
                "</article></body></html>",
                encoding="utf-8",
            )
            findings = blog_lint.lint_html_file(page, html_dir)
            rules = [f.rule for f in findings]
            self.assertEqual(rules, ["html-empty-mermaid", "html-raw-footnote"])

    def test_html_valid_mermaid_and_no_raw_footnote_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_dir = Path(tmp)
            post_dir = html_dir / "posts" / "ok"
            post_dir.mkdir(parents=True)
            page = post_dir / "index.html"
            page.write_text(
                "<html><body><article class=\"post-single\">"
                "<pre class=\"mermaid\">flowchart TD\nA --&gt; B</pre>"
                "<p>코드 안 예시 <code>[^1]</code> 와 정상 본문</p>"
                "</article></body></html>",
                encoding="utf-8",
            )
            findings = blog_lint.lint_html_file(page, html_dir)
            self.assertEqual(findings, [])

    def test_cli_html_dir_exits_1_on_html_error(self) -> None:
        script_path = Path(__file__).resolve().parent / "blog_lint.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            post_md = root / "content" / "posts" / "ok.md"
            post_md.parent.mkdir(parents=True)
            post_md.write_text(
                BASE_FRONTMATTER.replace("math: true\n", "") + "\n정상 본문입니다.\n",
                encoding="utf-8",
            )
            html_page = root / "public" / "posts" / "ok" / "index.html"
            html_page.parent.mkdir(parents=True)
            html_page.write_text(
                "<html><body><article class=post-single><p>누락[^9]</p></article></body></html>",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(script_path),
                    "--root",
                    str(root),
                    "--strict",
                    "--forbid-dev-category",
                    "--html-dir",
                    str(root / "public"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("html-raw-footnote", proc.stdout)


if __name__ == "__main__":
    unittest.main()
