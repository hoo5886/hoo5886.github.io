---
title: "Jenkins 이해하기"
date: 2026-05-26T09:00:00+09:00
lastmod: 2026-06-21T09:00:00+09:00
draft: false
categories: ["DevOps & Infra"]
tags: ["Jenkins", "CI/CD", "Java", "Maven", "Git"]
summary: "Jenkins의 역할과 핵심 용어, Pipeline 예시, 그리고 Maven·Gradle 기반 테스트 자동화 실행 흐름을 정리합니다."
---

같이보기: [Build Tool for Java](/posts/build-tool-for-java/)

## 1. Jenkins란?
- 빌드, 테스트, 배포를 자동으로 수행하는 CI/CD 도구.
- 즉, 개발자가 코드를 Git 저장소에 올리면 Jenkins가 자동으로 다음 작업을 실행한다.
- `코드 변경 → Jenkins 감지 → 소스코드 가져오기 → 빌드 → 테스트 → 패키징 → 서버 배포`

---

## 2. CI/CD에서 Jenkins의 역할

### CI: Continuous Integration, 지속적 통합
개발자가 코드를 자주 병합할 때마다 자동으로 빌드하고 테스트하는 과정. 예를 들어 Java 프로젝트라면 Jenkins가 다음 명령을 자동 실행할 수 있다.

```bash
mvn clean package # maven 프로젝트인 경우
gradle build # gradle 프로젝트인 경우
```

이 과정에서 컴파일 오류나 테스트 실패가 있으면 Jenkins가 실패로 표시한다.

### CD: Continuous Delivery / Deployment, 지속적 배포
빌드와 테스트가 성공하면 결과물을 서버에 배포하는 과정. 예를 들어 아래와 같은 작업을 Jenkins가 자동으로 수행하게 만들 수 있다.
1. Git에서 최신 코드 가져오기
2. Maven으로 jar/war 생성
3. 테스트 실행
4. Tomcat 서버 중지
5. 기존 war 교체
6. Tomcat 재시작

---

## 3. Jenkins가 필요한 이유
수동 배포를 하면 다음과 같은 문제가 발생한다.

| 수동 작업 문제 | Jenkins 사용 시 |
| --- | --- |
| 사람이 명령어를 잘못 입력할 수 있음 | 정해진 절차대로 반복 실행 |
| 배포 과정이 사람마다 다름 | 표준화된 배포 파이프라인 사용 |
| 빌드/테스트 누락 가능 | 자동 빌드/자동 테스트 |
| 실패 원인 추적 어려움 | 로그와 실행 이력 보관 |
| 배포 시간이 오래 걸림 | 버튼 클릭 또는 자동 트리거로 실행 |

---

## 4. Jenkins에서 자주 나오는 용어

| 용어 | 의미 |
| --- | --- |
| **Job** | Jenkins에서 실행할 작업 단위 |
| **Build** | Job이 한 번 실행된 결과 |
| **Pipeline** | 빌드→테스트→배포 흐름을 코드로 정의한 것 |
| **Jenkinsfile** | Pipeline을 정의하는 파일 |
| **Agent / Node** | 실제 작업을 실행하는 머신 |
| **Plugin** | Git, Maven, Docker 등과 연동하기 위한 확장 기능 |
| **Workspace** | Jenkins가 소스코드를 내려받고 작업하는 디렉터리 |

---

## 5. Jenkins Pipeline 예시

```groovy
pipeline {
    agent any

    stages {
        stage('Checkout') { // Git에서 소스코드 가져오기
            steps {
                git 'https://github.com/example/my-project.git'
            }
        }

        stage('Build') { // Maven으로 빌드
            steps {
                sh 'mvn clean package'
            }
        }

        stage('Test') { // 테스트 실행
            steps {
                sh 'mvn test'
            }
        }

        stage('Deploy') { // 배포 스크립트 실행
            steps {
                sh './deploy.sh'
            }
        }
    }
}
```

## 6. Jenkins의 테스트 수행 방식
기본적으로 개발자가 작성해 둔 테스트 코드를 Jenkins가 자동으로 실행한다. 예를 들어 Java 프로젝트에 JUnit 테스트 코드가 있으면, Jenkins가 다음 명령어를 실행한다.

```bash
mvn test ## maven
gradle test ## gradle
```

Jenkins는 위 테스트 실행 후 결과를 보고 성공/실패 여부를 판단한다. 테스트가 하나라도 실패하면 빌드는 실패한다.

Jenkins는 프로그램의 테스트 수행에서 테스트 명령을 자동 실행하고 결과를 기록하는 역할을 한다. 즉, Jenkins는 테스트 실행자/자동화 관리자에 가깝다.

| 구분 | 역할 |
| --- | --- |
| 개발자 | 테스트 코드 작성 |
| JUnit, Mockito, Selenium 등 | 테스트 실행 프레임워크 |
| Maven, Gradle | 테스트 실행 명령 제공 |
| Jenkins | 정해진 시점에 테스트 명령을 자동 실행하고 결과를 기록 |

Jenkins에서 테스트가 실행되는 흐름은 아래와 같다.
1. 개발자가 Git에 코드 push
2. Jenkins가 변경 감지
3. Jenkins가 소스코드 checkout
4. Jenkins가 빌드 수행
5. Jenkins가 테스트 명령 실행
6. 테스트 결과 수집
7. 성공/실패 판단
8. 실패 시 배포 중단

예를 들어 테스트가 실패하면 Jenkins 로그에는 아래처럼 나온다. 이 경우 테스트 다음 단계인 배포를 진행하지 않는다.

```text
Tests run: 10, Failures: 1, Errors: 0, Skipped: 0
BUILD FAILURE
```

### 6.1 테스트의 종류

| 테스트 종류 | 설명 | 예 |
| --- | --- | --- |
| **Unit Test** | 메서드/클래스 단위 테스트 | JUnit |
| **Integration Test** | DB, API, 외부 시스템 연동 테스트 | SpringBootTest |
| **UI Test** | 브라우저 화면 테스트 | Selenium, Playwright |
| **Static Analysis** | 코드 품질/취약점 검사 | SonarQube, Checkstyle |
| **Smoke Test** | 배포 후 최소 동작 확인 | `/health` 호출 |
| **Regression Test** | 기존 기능이 깨졌는지 확인 | 자동화 테스트 묶음 |

### 6.2 Maven & Gradle이 테스트를 수행하는 법

Maven이나 Gradle 같은 빌드 도구들은 일반적으로 다음 작업들을 정해진 순서로 자동 실행한다.
1. 소스코드 정리
2. 의존성 라이브러리 다운로드
3. 컴파일
4. 테스트 코드 컴파일
5. 테스트 실행
6. 패키징(jar/war)
7. 배포 또는 저장소 업로드

빌드 툴들은 테스트 실행 흐름을 관리할 뿐이며 실제 테스트는 `JUnit/TestNG/Mockito` 등으로 테스트 코드를 실행하고 검증한다. 예를 들어,

```java
@Test
void addTest() {
    Calculator calculator = new Calculator();

    int result = calculator.add(1, 2);

    assertEquals(3, result);
}
```

여기서 `assertEquals()`를 실행하는 것은 **JUnit**이다. 빌드 툴들이 하는 역할은 다음과 같다.
1. 테스트 코드가 어디 있는지 찾음
2. 테스트 코드 컴파일
3. JUnit 실행 엔진 호출
4. 테스트 결과 수집
5. 실패하면 빌드 실패 처리

#### 6.2.1 Maven
Maven은 Build Lifecycle이라는 정해진 단계가 있다. 대표적으로 `mvn test`를 실행하면 내부적으로 `validate → compile → test-compile → test` 단계가 진행된다. `validate`에서 프로젝트 설정이 유효한지 확인하고, `compile`에선 `src/main/java`의 운영 코드 컴파일을 하며, `test-compile`에서 `src/test/java`의 테스트 코드 컴파일, `test`에서는 테스트를 실행한다.

```text
my-project
 ├─ pom.xml
 └─ src
    ├─ main
    │  └─ java
    │     └─ com/example/Calculator.java
    └─ test
       └─ java
          └─ com/example/CalculatorTest.java
```

| 위치 | 의미 |
| --- | --- |
| `src/main/java` | 실제 애플리케이션 코드 |
| `src/test/java` | 테스트 코드 |
| `src/main/resources` | 운영 리소스 |
| `src/test/resources` | 테스트용 리소스 |

메이븐 프로젝트는 일반적으로 위와 같은 형태로 구성이 되며, 그래서 표의 디렉토리 위치를 알고 있다. 그래서 개발자가 별도로 설정하지 않아도 `src/test/java` 아래의 테스트 코드를 찾아 실행할 수 있다.

Maven 프로젝트는 테스트 단계에서 **Surefire Plugin**을 사용하는데 `mvn test → Maven Lifecycle의 test 단계 실행 → maven-surefire-plugin 실행 → JUnit/TestNG 테스트 클래스 탐색 → @Test 메서드 실행 → 성공/실패 결과 생성 → Maven이 빌드 성공/실패 판단` 이런 흐름을 갖는다.

그리고 메이븐은 테스트 클래스를 찾을 때,

```text
**/Test*.java
**/*Test.java
**/*Tests.java
**/*TestCase.java
```

위와 같은 이름 패턴으로 테스트 클래스를 찾아 자동으로 인식한다. 하지만 위와 같은 패턴이 아닌 경우 `pom.xml`에서 테스트 파일 패턴을 별도로 설정할 수 있다.
