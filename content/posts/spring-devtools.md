---
title: "Spring Boot DevTools 핵심 기능 정리"
date: 2026-05-25T09:00:00+09:00
lastmod: 2026-08-23T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "Spring", "Spring Boot", "DevTools"]
summary: "spring-boot-devtools의 Automatic Restart(이중 클래스 로더 원리), LiveReload, Property Defaults 등 개발 생산성을 높여주는 핵심 기능을 정리합니다."
---

## 개요

`spring-boot-devtools`는 개발 프로세스를 효율적으로 만들어주는 보조 도구 모음이다. 이 모듈은 오직 **개발 단계**에서의 편의를 위해 설계되었으며, 실제 운영 환경(Production)에서는 보안과 성능을 위해 자동으로 비활성화됩니다.

## Key Features

1. **Automatic Restart**
   `Classpath`에 있는 파일이 변경될 때마다 애플리케이션을 자동으로 재시작한다.
   - **원리**
     `DevTools`는 `classpath` 자원을 모니터링하면서, 재시작이 발동될 때만 classpath를 수정합니다. IDE나 다른 빌드 플러그인을 사용할 때 수정된 파일들은 트리거를 발동시키려면 반드시 재컴파일되어야 합니다.
     전체를 다시 읽는 'Cold Start'와 달리, 변하지 않는 라이브러리는 그대로 두고 개발자가 수정 중인 클래스만 새로 읽는 방식을 사용하여 속도가 매우 빠릅니다.
   - **트리거**
     IDE에서 수정한 파일을 `Save`(Eclipse IDE) 또는 `Build`(IntelliJ IDEA)할 때 동작합니다.
     - `IntelliJ IDEA`에서 자동 빌드 설정하는 법
       - 컴파일러 설정 변경: `Setting > Build, Execution, Deployment > Compiler` 이동
       - `Build project automatically` 체크

   > [!NOTE] Restart vs Reload
   > The restart tech provided by Spring Boot works by using 2 classloaders. 수정사항이 없는 클래스들은 `base` 클래스로더에 로드되고, 개발 진행 중인 클래스들은 `restart` 클래스로더에 로드됩니다.
   > 애플리케이션이 재시작될 때 `restart` 클래스로더는 버려지고 새로운 로더가 생성됩니다.

2. **LiveReload**
   리소스(HTML, CSS, JS 등)가 변경됐을 때 브라우저를 자동으로 새로고침한다.
   - 브라우저에 LiveReload 확장 프로그램을 설치하면 코드를 수정하고 저장하는 즉시 브라우저에 반영된 결과를 볼 수 있다.

3. **Property Defaults**
   `Spring Boot`에서 지원하는 라이브러리들 중 몇 가지는 성능 개선을 위해 캐시를 사용합니다. 예를 들어 `static resources`를 제공할 때 `Spring MVC`는 HTTP caching header를 응답 데이터에 추가할 수 있습니다. 캐싱은 운영 중인 앱에서는 이익이 많지만 개발 환경에서는 수정 내용이 즉시 반영되어야 하므로 캐시 기능을 비활성화합니다.

4. **Remote Application**
