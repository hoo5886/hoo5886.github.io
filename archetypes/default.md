---
title: "{{ replace .File.ContentBaseName "-" " " | title }}"
date: {{ .Date }}
draft: false
# 기존 카테고리 예: "AI & Deep Learning", "Java & Spring", "JavaScript", "DevOps & Infra", "Software Engineering", "Web & Network"
# 새 주제(예: "English")를 적으면 메인 화면 트리에 새 폴더가 자동 생성됩니다.
categories: []
tags: []
# 시리즈로 묶을 경우 아래 두 줄의 주석을 해제하세요:
# series: ["시리즈 이름"]
# series_order: 1
summary: ""
# 수식($...$, $$...$$)을 사용하는 글이면 아래 주석을 해제하세요:
# math: true
---

여기에 본문을 작성하세요.
