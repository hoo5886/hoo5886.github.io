---
title: "Java 빌드 도구 이해하기: Maven vs Gradle"
date: 2026-05-27T09:00:00+09:00
lastmod: 2026-06-26T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "Spring", "Maven", "Gradle", "Build Tool"]
summary: "소프트웨어 빌드의 개념과 주요 단계를 살펴보고, Java 생태계의 대표 빌드 도구인 Maven의 라이프사이클과 Gradle의 Task 기반 구조·성능 차이를 비교합니다."
---

## 0. What is 'Build'?

- **개발자가 작성한 source code를 컴퓨터가 실행할 수 있는 최종 SW 산출물로 변환하는 과정과 그 결과물.**
- **인간이 이해하기 쉬운 고수준 언어로 작성된 텍스트 파일을 기계가 읽을 수 있는 바이너리 형태(실행 파일, 라이브러리 등)로 패키징하는 전반적인 프로세스를 총칭한다.**

### 0.1 빌드의 주요 단계

```mermaid
graph TD
    A[소스 코드 .java, .js] --> B[컴파일 Compile]
    B --> C[링크/번들링 Link/Bundle]
    C --> D[패키징 Packaging]
    D --> E[최종 산출물 .jar, .war, .exe]
```

1. **Compile**: 소스 코드를 목적 코드(Object Code) 또는 바이트코드(Bytecode)로 변환(`.java` → `.class`)
2. **Linking & Bundling**: 컴파일된 코드들과 프로그램에서 사용하는 외부 라이브러리, 의존성 모듈들을 하나로 연결하는 단계
3. **Static Analysis & Test**: 빌드 도구에 따라 빌드 과정 중에 소스 코드의 문법 오류를 잡는 정적 분석이나 미리 작성된 단위 테스트를 자동으로 실행하여 코드가 정상 작동하는지 검증
4. **Packaging**: 링크가 완료된 파일들을 사용자가 실행하거나 서버에 배포할 수 있도록 특정 형식의 압축 파일이나 실행 파일로 만드는 단계 (`.jar`, `.war`, `.exe` 등)

| 언어 환경 | 빌드 과정의 특징 | 주요 최종 산출물 |
| --- | --- | --- |
| **Java / Spring** | 소스 코드를 바이트코드로 컴파일한 후, 의존성 라이브러리와 함께 패키징 수행 | `.jar`, `.war` |
| **C / C++** | 소스 코드를 기계어로 컴파일한 후, 링커를 통해 운영체제에서 직접 실행 가능한 파일 생성 | `.exe`, `.out`, `.so` |
| **JavaScript / TypeScript (Node.js, React 등)** | TypeScript의 경우 JS로 변환(Transpile)하고, 웹 브라우저 최적화를 위해 코드를 압축 및 번들링함 | 번들링된 `.js` 파일, 정적 자원(HTML/CSS) |

## 1. Maven

### 1.1 `mvn clean`

- 이전 빌드 과정에서 생성되었던 모든 파일을 삭제한다.
- 기존에 컴파일된 클래스 파일이나 옛날 설정 파일이 남아 있어 발생할 수 있는 소스 코드와의 불일치 오류를 방지하고, 완전히 새로운 상태에서 빌드를 시작한다.

### 1.2 `mvn package`

Maven의 기본 빌드 라이프사이클(Default Lifecycle) 중 하나로, 최종 배포 형식을 만드는 단계다. `package` 단계를 실행하면 라이프사이클 상 그 이전의 모든 필수 단계들이 순차적으로 먼저 실행된다.

#### `mvn package`가 실행될 때 거치는 주요 과정

1. `validate`: 프로젝트 상태가 올바른지, 필요한 정보가 모두 가용 상태인지 검증한다.
2. `compile`: `src/main/java`에 있는 자바 소스 코드를 `javac`를 호출해 컴파일하여 바이트코드(`.class`)로 변환하고 `target/classes`에 저장한다.
3. `test-compile`: `src/test/java`에 있는 테스트 소스 코드를 컴파일한다.
4. `test`: JUnit 등 설정된 테스트 프레임워크를 통해 단위 테스트를 실행한다. (테스트가 실패하면 빌드 중단)
5. `package`: 컴파일된 클래스 파일과 리소스 파일(`src/main/resources`)들을 모아 `pom.xml`에 정의된 `<packaging>` 타입(기본값은 JAR, 웹 애플리케이션의 경우 WAR 등)의 압축 파일로 패키징(아카이빙)한다. 생성된 파일은 `target/` 디렉터리 내에 저장된다.

### 1.3 Maven 기본 라이프사이클 후속 단계

단순 배포할 실행 파일(JAR) 하나만 뽑아내서 서버에 직접 올리거나 실행할 목적이라면 `mvn clean package`로 작업이 완료된다. 하지만 이 프로젝트를 다른 자바 프로젝트에서 라이브러리 형태로 불러와야 하거나, 멀티 모듈 구조를 사용 중이라면 `mvn clean install`까지 수행해야 Maven 작업이 실질적으로 완료된다.

Maven의 핵심 빌드 단계는 아래와 같은 흐름으로 진행되며, 뒤에 있는 명령을 실행하면 앞의 과정이 자동으로 먼저 실행된다.

- `mvn package`: 소스 코드를 컴파일/테스트하고 `target/` 폴더에 JAR 파일을 생성한다.
- `mvn verify`: 패키지된 JAR 파일이 품질 기준이나 통합 테스트(Integration Test) 기준을 만족하는지 추가로 검증한다.
- `mvn install`: 생성된 JAR 파일을 로컬 PC의 Maven 저장소(`~/.m2/repository`)에 등록한다.
  - 의미: 내 컴퓨터에 있는 다른 Maven 프로젝트들이 이 JAR 파일을 의존성(Dependency)으로 불러와 사용할 수 있게 된다.
- `mvn deploy`: 최종 JAR 파일을 원격 사내 저장소나 메이븐 중앙 저장소에 업로드한다.
  - 의미: 다른 팀원들이나 운영 서버가 해당 라이브러리를 다운로드받아 사용할 수 있게 된다.

## 2. Gradle

Maven 이후 등장한 빌드 자동화 도구로, 현대 자바 생태계에서 가장 주류로 사용되고 있다. Maven과 목적은 완전히 같지만, 철학과 내부 작동 방식에서 큰 차이가 있다.

### 2.1 Maven과의 차이로 알아보는 Gradle

Maven(`pom.xml`)은 XML 형식을 사용하여 정형화된 구조로 읽기가 쉽지만, 프로젝트가 커질수록 파일이 수천 줄로 길어지고 동적인 로직(조건문, 반복문)을 작성하기가 매우 까다롭다. 이에 반해 Gradle(`build.gradle`)은 단순 텍스트가 아닌 프로그래밍 언어인 Groovy나 Kotlin DSL을 사용한다. 이 때문에 가독성과 코드 양에서 차이가 드러나며, 필요할 때 빌드 스크립트 내부에 직접 자바/코틀린 코드를 작성해서 빌드 절차를 제어할 수 있을 만큼 유연하다.

#### 2.1.1 작동 방식의 차이 (Lifecycle vs Task)

Maven은 정해진 단계(Phase) 순서대로만 움직이는 고정된 라이프사이클을 가졌지만, Gradle은 훨씬 유연한 Task(작업) 기반으로 움직인다. Maven은 `mvn package`를 실행하면 정해진 순서(`compile → test → package`)대로 선형적으로 실행된다. Gradle은 빌드 프로세스를 `compileJava`, `test`, `jar` 같은 독립적인 Task들의 집합으로 본다. 개발자가 원한다면 "A 작업이 끝나면 B와 C 작업을 동시에 실행하고, 그 결과를 모아 D 작업을 해라"와 같이 작업 간 의존 관계를 그래프(DAG, Directed Acyclic Graph) 형태로 자유롭게 설계할 수 있다.

#### 2.1.2 압도적인 빌드 속도 (성능)

대규모 프로젝트에서 Gradle을 선택하는 가장 결정적인 이유는 속도이다. Gradle은 Maven보다 대략 3배에서 100배까지 빠르다. 이를 가능하게 하는 핵심 기술들은 아래와 같다.

- 점진적 빌드(Incremental Builds): Gradle은 마지막 빌드 이후 소스 코드가 변경된 파일이 없다면, 해당 작업(Task)을 건너뛰고 기존 결과를 그대로 재사용(`UP-TO-DATE`)한다.
- Build Cache: 로컬 컴퓨터뿐만 아니라 팀원들이나 CI/CD 서버가 이미 빌드해 놓은 결과물이 있다면, 이를 네트워크를 통해 공유받아 컴파일을 건너뛴다.
- Gradle Daemon: 백그라운드에 빌드를 도와주는 프로세스(Daemon)를 상시 띄워두어, 매번 명령어를 실행할 때마다 JVM을 새로 부팅하는 메모리/시간 낭비를 줄인다.

| 기능 | Maven 명령어 | Gradle 명령어 |
| --- | --- | --- |
| **정리 후 패키징** | `mvn clean package` | `./gradlew clean build` |
| **테스트 제외하고 패키징** | `mvn clean package -DskipTests` | `./gradlew clean build -x test` |
| **로컬 저장소에 배포** | `mvn clean install` | `./gradlew clean publishToMavenLocal` |

> [!TIP] `./gradlew`란?
> Gradle 프로젝트를 보면 `gradlew`(또는 `gradlew.bat`)라는 파일이 있습니다. 이는 **Gradle Wrapper**의 줄임말로, 내 PC에 Gradle이 설치되어 있지 않아도 프로젝트에 포함된 스크립트가 적절한 버전의 Gradle을 자동으로 다운로드하여 실행해 주는 도구입니다. 환경에 구애받지 않는 빌드를 가능하게 해주는 핵심 요소입니다.
