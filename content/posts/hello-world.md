---
title: "첫 번째 글: Hugo와 GitHub Pages로 블로그 시작하기"
date: 2026-12-28T20:50:00+09:00
draft: false
tags: ["Hugo", "Go", "Blog"]
categories: ["Dev"]
summary: "Go 기반 정적 사이트 생성기 Hugo와 PaperMod 테마로 GitHub Pages 블로그를 시작한 기록입니다."
---

Go 기반 정적 사이트 생성기인 **Hugo**와 **PaperMod** 테마로 GitHub Pages 블로그를 시작했습니다.

## Go 코드 하이라이팅 테스트

```go
package main

import "fmt"

func main() {
    fmt.Println("Hello, Blog!")
}
```

## 자주 쓰는 Hugo 명령어

- 새 글 작성:
  ```bash
  hugo new content/posts/my-post.md
  ```
- 로컬 미리보기 (초안 포함):
  ```bash
  hugo server -D
  ```
- 배포용 빌드 테스트:
  ```bash
  hugo --gc --minify
  ```

앞으로 Go와 개발하면서 배운 내용들을 이곳에 차근차근 기록할 예정입니다.
