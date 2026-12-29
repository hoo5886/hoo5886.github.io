---
title: "Hugo와 GitHub Pages로 엔지니어링 기술 블로그 구축하기"
date: 2026-12-28T20:50:00+09:00
draft: false
categories: ["DevOps & Infra"]
tags: ["Hugo", "GitHub Pages", "GitHub Actions", "PaperMod", "Python", "CI/CD"]
summary: "Hugo Extended(v0.173.2)와 PaperMod 서브모듈 오버라이드 아키텍처, 메인 카테고리·시리즈 트리, 비캐시 Mermaid·Sticky ToC 설계, 그리고 Obsidian 자동 이관 및 Python CI 품질 게이트 구축 과정을 정리합니다."
---

기술 노트가 개인 보관함에만 머물면 다시 꺼내 보기 어렵고, 구조화되지 않은 글은 시간이 지나며 가치를 잃기 쉽습니다. 이 글에서는 **Hugo Extended(`v0.173.2`) + PaperMod + GitHub Pages** 조합으로 현재 블로그를 구축하고 유지보수 자동화까지 엔지니어링한 아키텍처를 정리합니다.

---

## 1. 왜 Hugo + PaperMod + GitHub Pages인가?

정적 사이트 생성기(SSG) 기반 블로그는 백엔드 서버와 데이터베이스가 없기 때문에 다음과 같은 구조적 장점을 가집니다.

- **보안 표면 최소화**: SQL Injection이나 관리자 계정 탈취 같은 전통적 웹 취약점이 원천적으로 존재하지 않습니다.
- **압도적인 빌드·로딩 속도**: Go 기반 Hugo는 수십~수백 편의 마크다운 문서를 1초 내외에 정적 HTML/CSS/JS로 컴파일합니다.
- **Git 중심의 지식 워크플로우**: 모든 글과 레이아웃 커스터마이징을 순수 텍스트(Markdown, TOML, HTML, CSS)로 버전 관리하고 `main` 브랜치 push만으로 GitHub Actions가 자동 배포합니다.
- **댓글과 통계의 분리**: Giscus(GitHub Discussions 기반)와 GoatCounter/GA4 같은 외부 위젯은 필요할 때 `hugo.toml` 스위치로 켜고 끌 수 있도록 설계했습니다.

---

## 2. 테마 원본 불변 원칙과 오버라이드 계층

PaperMod 테마는 `themes/PaperMod` Git 서브모듈로 연결하고 **원본 파일은 단 한 줄도 직접 수정하지 않습니다.** 이렇게 해야 추후 테마 업데이트 시 충돌이 발생하지 않습니다.

```text
blog/
├── hugo.toml                      # 전역 설정, 택소노미(categories/tags/series), SEO·Giscus 스위치
├── archetypes/default.md          # 새 글 작성용 YAML 프론트매터 템플릿
├── assets/css/extended/custom.css # PaperMod CSS 뒤에 번들링되는 커스텀 스타일
├── layouts/
│   ├── home.html                  # 메인 카테고리·시리즈 접이식 트리 & 실시간 필터
│   ├── single.html                # 진행률 바, 시리즈 박스, 관련 글 추천 통합 레이아웃
│   ├── _markup/                   # Mermaid 코드블록 및 GitHub Alert 콜아웃 렌더 훅
│   └── _partials/                 # 반응형 이중 ToC, 시리즈 네비, 비캐시 스크립트, Giscus 등
├── scripts/
│   ├── blog_lint.py               # 문법·보안·민감정보 8대 검증 린터
│   ├── migrate_obsidian.py        # 읽기 전용 Obsidian → Hugo 자동 이관 CLI
│   └── generate_assets.py         # Pillow 기반 파비콘 5종 & OpenGraph 카드 생성기
└── themes/PaperMod/               # 원본 서브모듈 (절대 수정 금지)
```

> [!IMPORTANT]
> Hugo `v0.173.2`에서는 구버전의 `languageCode` 설정 대신 `locale = 'ko-kr'`을 사용하며, 파셜과 렌더 훅 디렉터리도 각각 `layouts/_partials/`, `layouts/_markup/` 규격을 따릅니다.

---

## 3. 메인 트리와 독서 UX 커스터마이징

### 3.1 카테고리·시리즈 2단 접이식 트리 (`layouts/home.html`)
블로그 글이 늘어나면 단순 최신순 나열만으로는 주제별 탐색이 어려워집니다. `layouts/home.html`을 오버라이드해 `site.Taxonomies.categories.ByCount` 기준으로 카테고리 폴더를 가로 자동 줄바꿈 그리드(`repeat(auto-fill, minmax(min(360px, 100%), 1fr))`)로 배치했습니다.

- 프론트매터에 `categories: ["English"]`처럼 새 주제를 적으면 코드 수정 없이 **새 폴더 카드가 자동 생성**됩니다.
- `series`와 `series_order`를 지정한 글은 해당 카테고리 안에 `📚 <시리즈명>` 서브폴더로 묶여 읽기 순서대로 정렬됩니다.
- 실시간 검색 필터는 `/` 단축키로 즉시 포커스되고 `Esc` 키로 초기화됩니다.

### 3.2 반응형 이중 ToC와 네이티브 Lightbox
- **이중 목차(`toc.html`)**: 뷰포트가 `1280px` 이상이면 중앙 `720px` 본문 정렬을 흔들지 않고 우측 여백에 고정된 `.toc-sidebar`를 띄워 Scroll-Spy로 현재 섹션을 강조합니다. 모바일·태블릿에서는 본문 상단 접이식 `<details class="toc-inline">`로 자동 전환됩니다.
- **이미지 확대(`img-lightbox`)**: 외부 무거운 라이브러리 없이 HTML 네이티브 `<dialog>` 요소로 클릭 확대 및 `Esc` 닫기를 구현했습니다.
- **코드블록 가독성**: PaperMod 기본 `word-break: break-all` 대신 `white-space: pre` 가로 스크롤을 적용하고, 언어 배지 헤더(`.code-header`)와 Chroma 클래스 모드(`noClasses = false`)를 활성화했습니다.

### 3.3 트러블슈팅: `partialCached "footer.html"` 함정
PaperMod의 `baseof.html`은 `footer.html`을 `partialCached`로 캐시합니다. 이 때문에 Mermaid 다이어그램 렌더링 스크립트를 `extend_footer.html`에 두면, **첫 번째로 렌더링된 페이지가 Mermaid를 쓰지 않았을 때 나머지 모든 페이지에서도 스크립트가 누락되는 버그**가 생깁니다.

이 문제는 페이지마다 캐시 없이 실행되는 `layouts/_partials/extend_post_content.html`에 Mermaid v11 ESM 로더, ToC Scroll-Spy, 코드 헤더, Lightbox 스크립트를 모두 배치해 근본적으로 해결했습니다.

---

## 4. Obsidian 자동 이관 & Python CI 품질 게이트

공개 저장소(GitHub Pages)는 커밋 히스토리까지 모두 노출됩니다. 따라서 개인 노트를 안전하고 일관되게 발행하기 위해 **자동 변환 CLI**와 <strong>배포 전 린트 검문소(CI Quality Gate)</strong>를 파이프라인으로 묶었습니다.

```mermaid
flowchart LR
    V["개인 마크다운 노트 (읽기 전용)"] --> M["migrate_obsidian.py (변환 및 비식별화)"]
    M --> C["content/posts/ (표준 Hugo YAML)"]
    C --> L["blog_lint.py (8대 문법·보안 검증)"]
    L -->|PASS| H["Hugo Extended --gc --minify"]
    H --> P["GitHub Pages 자동 배포"]
    L -->|FAIL| B["빌드·배포 즉시 차단"]
```

`scripts/blog_lint.py`는 외부 패키지 없이 Python 표준 라이브러리만으로 다음 8가지를 검사합니다.

1. **필수 프론트매터 스키마**: `title`, `date`, `categories`, `summary` 누락 및 폐기 카테고리(`Dev`) 차단
2. **본문 중복 H1**: 프론트매터 제목과 겹치는 첫 줄 `# 제목` 검출
3. **Obsidian 잔존 문법**: `[[위키링크]]`, `![[임베드]]`, `==형광펜==`, `<mark>`, `dataview` 블록 차단
4. **CommonMark 한글 조사 볼드 함정**: `**단어(영문)**은`처럼 괄호 뒤 한글 조사가 붙어 별표가 그대로 노출되는 패턴 검출(`<strong>...</strong>`으로 교정)
5. **수식 플래그 정합성**: 본문에 LaTeX 수식이 있으나 `math: true`가 빠진 글 검출
6. **민감정보·로컬 경로 차단**: 로컬 사용자 경로, 개인 식별자, 사내 키워드, API 토큰 패턴 스캔
7. **보안 태그 점검**: 마크다운 본문 내 `<script>`, 인라인 이벤트 핸들러(`onerror=` 등), `file:///` 링크 차단
8. **로컬 이미지 무결성**: 상대경로 이미지 파일이 Page Bundle 또는 `static/`에 실제 존재하는지 검증

---

## 5. 마무리

단순히 글을 올리는 공간을 넘어 **원본 테마 보호, 자동 변환, 보안 린트 게이트, 시리즈 탐색, SEO·브랜딩 에셋 생성**까지 자동화해 두니, 앞으로는 오직 좋은 글을 쓰고 `git push`하는 데에만 집중할 수 있는 환경이 갖춰졌습니다.

다음 글들에서는 Go, Java/Spring, JavaScript, DevOps, 그리고 딥러닝 양자화(KD-PTQ) 및 로컬 AI 실습 시리즈를 꾸준히 정리해 나갈 예정입니다.
