---
title: "Git 핵심 명령어 정리"
date: 2026-05-25T09:00:00+09:00
lastmod: 2026-06-30T09:00:00+09:00
draft: false
categories: ["DevOps & Infra"]
tags: ["Git", "Version Control", "CLI"]
summary: "Git 최초 설정부터 git log, git diff, git stash까지 실무에서 자주 쓰는 핵심 명령어와 옵션을 정리합니다."
---

## 1. `init` 최초 설치 시 설정

```bash
# 사용자 이름 설정
git config --global user.name "Your Name"

# 사용자 이메일 설정 (GitHub 계정 이메일 권장)
git config --global user.email "your_email@example.com"

# 기본 브랜치 이름 설정 (권장)
git config --global init.defaultBranch main

# 줄바꿈(Line Ending) 호환성 설정 (필수)
git config --global core.autocrlf true

# 전체 설정 목록 확인
git config --list

# 특정 항목만 확인 (예: 이름)
git config user.name
```

## 2. `git log`

### 2.1 `git log -1`
- 최신 로그(`-1`) 불러오기

### 2.2 `git log --stat`
- 어떤 파일이 수정되었고 몇 줄이 추가/삭제되었는지 요약
- `git log -1 --stat` : 가장 최근 커밋인 pull 병합 커밋의 파일 변경 통계를 보여준다.

### 2.3 `git log -p`
- 파일의 어떤 코드가 구체적으로 수정되었는지 line-by-line으로 확인하고 싶을 때 사용.
- `git log -1 -p` : 가장 최근 커밋의 상세한 코드 변경 코드(Diff)를 화면에 출력

#### 2.3.1 `git log` / `git diff` 화면 사용하는 키
1. **화면 이동 키**
   - `enter` : 아래로 한 줄씩 이동
   - `spacebar` : 아래로 한 페이지씩 크게 이동
   - `b` : 위로 한 페이지씩 다시 올라감
2. **화면 빠져나오기**
   - `q` : 명령어 입력창으로 즉시 탈출

## 3. `git diff`

### 3.1 `git diff ORIG_HEAD HEAD`
- pull 받기 전 상태(`ORIG_HEAD`)와 현재 상태(`HEAD`) 사이의 모든 코드 변경점을 표시

#### 3.1.1 `git diff ORIG_HEAD HEAD --stat`
- 위 비교에서 코드 대신 변경된 파일 목록만 깔끔하게 보여준다.

## 4. `git stash`
현재 브랜치에서 작업 중이던 변경사항을 커밋하지 않고, 임시 저장소(스택)에 잠시 저장하는 명령어. 다른 브랜치로 급하게 이동해 버그를 수정해야 하거나, 현재 작업을 깔끔하게 비워둔 상태에서 다른 작업을 해야 할 때 유용하게 사용.

### 4.1 변경사항 임시 저장
작업 디렉토리에 있는 변경사항들을 스택에 넣고, 현재 브랜치를 마지막 커밋 상태(깨끗한 상태)로 되돌린다.
- 기본 저장: `git stash` 또는 `git stash push`
- 메시지와 함께 저장 (권장) : 여러 개를 저장할 때 구분하기 쉽도록 메시지를 남기는 것이 좋다.

```bash
git stash -m "내용 요약 메시지"
```

- 추적되지 않은 파일(Untracked)까지 포함하여 저장: 기본적으로 Git이 추적 중인(Tracked) 파일만 저장된다. 새롭게 생성한 파일까지 함께 저장하려면 `-u` 옵션을 붙여야 한다.

```bash
git stash -u
```

### 4.2 임시 저장 목록 확인하기
- 목록 보기: 저장된 모든 스태시 목록을 확인할 수 있으며, 가장 최근에 저장한 항목이 `stash@{0}`이 된다.
- 상세 변경 내용 확인: 커밋을 보듯 어떤 코드가 변경되었는지 diff 형태로 미리 볼 수 있다.

```bash
git stash show -p stash@{0}
```

### 4.3 임시 저장한 코드 다시 가져오기 (Apply & Pop)
스태시했던 코드를 현재 브랜치로 가져오는 방법은 크게 두 가지로 나뉜다.

- **가져오면서 목록에서 삭제하기(pop)**: 가장 많이 쓰는 방식. 변경사항을 적용하고 스태시 목록에서 해당 항목을 완전히 제거한다.

```bash
git stash pop
```

- **가져오되 목록에 그대로 남겨두기 (apply)**: 코드를 불러오지만, 임시 저장된 기록을 보존하고 싶을 때 사용.

```bash
git stash apply
```

- 특정 스태시 지정해서 가져오기: `git stash list`로 확인한 인덱스 번호를 지정하여 원하는 작업 영역만 가져올 수 있다.

```bash
git stash pop stash@{2}
```

### 4.4 임시 저장 목록 삭제하기
작업을 모두 복원했거나 더 이상 필요 없는 스태시는 수동으로 삭제해 주는 것이 좋다.

- **특정 항목 삭제**: 지정한 스태시 항목 하나만 제거.

```bash
git stash drop stash@{0}
```

- **모든 항목 삭제**: 전체 스태시 목록을 한 번에 깨끗이 비움.

```bash
git stash clear
```
