---
title: "PowerShell 자주 쓰는 명령어 정리"
date: 2026-05-07T09:00:00+09:00
draft: false
categories: ["DevOps & Infra"]
tags: ["PowerShell", "CLI", "Java", "Windows", "Maven"]
summary: "Get-ChildItem, Resolve-Path, Get-Content, Select-Object, Format-Table 등 개발 환경에서 자주 사용하는 PowerShell 명령어와 환경변수 설정 예시를 정리합니다."
---

## `Get-ChildItem`
디렉터리 안의 파일/폴더 목록을 조회하는 명령어

```powershell
Get-ChildItem ## 현재 폴더의 파일/폴더 목록 보기

Get-ChildItem D:\dev ## 특정 폴더 조회

Get-ChildItem *.jar ## 현재 폴더의 `.jar` 파일만 조회

Get-ChildItem D:\project -Filter *.xml ## 특정 경로의 `.xml` 파일만 조회
```

### A. 자주 사용하는 옵션

| 옵션 | 의미 |
| --- | --- |
| `-Path` | 조회할 경로 지정 |
| `-Filter` | 파일 시스템 수준에서 빠르게 필터링 |
| `-Recurse` | 하위 폴더까지 재귀적으로 검색 |
| `-File` | 파일만 조회 |
| `-Directory` | 폴더만 조회 |
| `-Name` | 이름만 출력 |
| `-Force` | 숨김 파일/시스템 파일 포함 |
| `-Include` | 포함할 패턴 지정 |
| `-Exclude` | 제외할 패턴 지정 |

### B. 주요 옵션 예시

```powershell
Get-ChildItem -Path D:\dev ## 조회할 경로 지정

Get-ChildItem D:\dev ## 위의 축약형

Get-ChildItem -Path D:\dev -Recurse ## 하위 폴더까지 전부 검색

Get-ChildItem -Path D:\ -Recurse -Filter "smeapi-2.7.0.jar" ## e.g. `smeapi-2.7.0.jar` 파일을 찾을 때

Get-ChildItem -Path D:\dev -Filter "*.jar" ## 특정 이름이나 확장자만 검색.

Get-ChildItem -Path D:\dev -File ## 파일만 조회

Get-ChildItem -Path D:\dev -Recurse -File ## 하위 폴더까지 파일만 찾을 경우.

Get-ChildItem -Path D:\dev -Directory ## 폴더만 조회

Get-ChildItem -Path D:\dev -Name ## 전체 객체 정보가 아니라 이름만 출력

Get-ChildItem -Path D:\dev -Force ## 숨김 파일이나 시스템 파일까지 포함합니다.

Get-ChildItem -Path D:\dev\* -Include "*.java", "*.xml" ## 특정 패턴을 포함하는 항목만 조회합니다.

Get-ChildItem -Path D:\dev -Recurse -Exclude "*.class", "*.log" ## 특정 패턴을 제외합니다.
```

## `$repo = [uri](Resolve-Path '.\src\main\webapp\WEB-INF\lib').Path; $repo.AbsoluteUri` 명령어 해석

### A. `Resolve-Path`
**현재 위치를 기준으로 이 상대 경로를 실제 절대 경로로 변환.**

```powershell
Resolve-Path '.\src\main\webapp\WEB-INF\lib'
```

예를 들어 현재 위치가 `D:\dev\eclipse-workspace\workspace.intellij`인 경우,
결과는 `D:\dev\eclipse-workspace\workspace.intellij\src\main\webapp\WEB-INF\lib`.
단, `Resolve-Path`는 해당 경로가 실제로 존재해야 성공. 폴더가 없으면 에러가 발생.

### B. `.Path`

```powershell
(Resolve-Path '.\src\main\webapp\WEB-INF\lib').Path
```

**`Resolve-Path`의 결과 객체에서 실제 문자열 경로만 꺼냅니다.**
결과 예시: `D:\dev\eclipse-workspace\workspace.intellij\src\main\webapp\WEB-INF\lib`

### C. `[uri]`

```powershell
[uri](Resolve-Path '.\src\main\webapp\WEB-INF\lib').Path
```

**그 경로의 문자열을 URI 객체로 변환.**
PowerShell에서 `[uri]`는 .NET의 `System.Uri` 타입으로 캐스팅하는 문법. 즉 문자열 경로를 단순 문자열이 아니라 URI 객체로 바꾼다.

### D. `$repo = ...`

```powershell
$repo = [uri](Resolve-Path '.\src\main\webapp\WEB-INF\lib').Path
```

변환된 URI 객체를 `$repo` 변수에 저장. PowerShell에서 변수는 `$`로 시작한다.

## `Get-Content`
파일의 내용을 읽어서 출력하는 명령어. CMD의 `type`, Linux의 `cat`과 비슷.

```powershell
Get-Content .\pom.xml # 현재 폴더의 `pom.xml` 내용을 터미널에 출력
Get-Content "D:\dev\project\pom.xml" # 특정 파일의 내용보기, 경로에 공백이 있으면 따옴표를 쓰는 것이 안전하다.
```

| 옵션 | 의미 |
| --- | --- |
| `-Path` | 읽을 파일 경로 지정 |
| `-Raw` | 파일 전체를 하나의 문자열로 읽음 |
| `-TotalCount` | 앞에서 몇 줄만 읽음 |
| `-Tail` | 뒤에서 몇 줄만 읽음 |
| `-Wait` | 파일 변경을 계속 감시하며 출력 |
| `-Encoding` | 파일 인코딩 지정 |

## `Select-Object`
PowerShell에서 **객체의 특정 속성만 골라서 출력하거나, 일부 개수만 선택하는 명령어**.

```powershell
Get-ChildItem | Select-Object Name, Length, LastWriteTime ## 파일명, 크기, 수정일, 경로 등 여러 정보가 나오는데, 그중 필요한 것만.
```

```powershell
Get-ChildItem -Path D:\dev -Recurse -Filter "*.jar" -ErrorAction SilentlyContinue | Select-Object FullName ## D:\dev 아래의 모든 jar 파일을 찾고, 전체 경로만 출력
```

## `Format-Table -AutoSize`
`Format-Table`은 PowerShell 출력 결과를 **표 형태로 정리해서 보여주는 명령어**입니다.
`-AutoSize`는 각 열의 너비를 **내용 길이에 맞게 자동 조정**하라는 옵션입니다.

```powershell
Get-ChildItem | Format-Table Name, Length, LastWriteTime -AutoSize
Name          Length LastWriteTime
----          ------ -------------
pom.xml         3201 2026-05-07 오전 9:20:11
src                 2026-05-07 오전 9:18:02
target              2026-05-07 오전 9:25:40
```

## Other

### `$env:JAVA_HOME='D:\jdk\jdk-21.0.10+7'`
현재 PowerShell 세션의 `JAVA_HOME` 환경변수를 설정. 이 설정은 현재 PowerShell 창에서만 유효하다. 새 창에서는 사라짐.

### Java 21 환경변수 및 Maven 임시 저장소 지정 실행

```powershell
$env:JAVA_HOME='D:\jdk\jdk-21.0.10+7'; $env:Path="$env:JAVA_HOME\bin;$env:Path"; mvn "-Dmaven.repo.local=D:\dev\eclipse-workspace\workspace.intellij\.m2-test" -DskipTests validate
```

이 명령은 **현재 PowerShell 세션에서 Maven이 Java 21을 사용하게 만든 뒤, Maven 로컬 저장소를 프로젝트 내부의 `.m2-test` 폴더로 임시 지정하고, 테스트 없이 `validate` 단계까지만 실행하는 명령**입니다.
