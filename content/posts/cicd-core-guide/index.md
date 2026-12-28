---
title: "CI/CD 핵심 정리"
date: 2026-12-11T09:00:00+09:00
draft: false
categories: ["DevOps & Infra"]
tags: ["CI/CD", "DevOps", "Git", "Kubernetes", "GitHub Actions"]
summary: "CI/CD 파이프라인의 기본 개념, PR 검증 최적화, 아티팩트 관리, 안전한 배포 전략 및 프로덕션 보안·성능 체크리스트를 정리합니다."
---

같이보기: [Git](/posts/git-guide/), [Jenkins 이해하기](/posts/jenkins-guide/), [Kubernetes 기초](/posts/kubernetes-basics/)

> [!NOTE] 개요 및 출처
> `@0xgoel`의 5부작 CI/CD 가이드 인포그래픽을 바탕으로 CI/CD 파이프라인의 개념, PR 검증, 아티팩트 관리, 안전한 배포 전략, 프로덕션 보안·성능 체크리스트를 정리한 노트입니다.

---

## 1. CI/CD란 무엇인가? (What CI/CD is)

```mermaid
flowchart LR
    subgraph CI["CI: is this commit good? (이 커밋은 정상인가?)"]
        A["git push"] --> B["lint + tests"] --> C["build image"]
    end
    subgraph CD["CD: get it to users (사용자에게 전달)"]
        D["staging"] --> E["prod"]
    end
    C --> D
    style E fill:#ffd966,stroke:#333,stroke-width:2px,color:#000
```

> [!NOTE] 핵심 원칙
> 모든 `git push`는 <strong>깨끗한 환경(clean machine)</strong>에서 **동일한 단계를 동일한 순서대로** 실행합니다.

### CI (Continuous Integration, 지속적 통합)
- 모든 push는 브랜치에 병합(merge)되기 전에 자동으로 빌드 및 테스트됩니다.
- **목표**: `main` 브랜치를 항상 정상 상태(green)로 유지하는 것. 깨진 커밋을 며칠 뒤가 아닌 **몇 분 안에** 잡아냅니다.

### CD: 두 가지 의미 (Continuous Delivery vs. Continuous Deployment)
| 구분 | 영문 | 설명 |
| :--- | :--- | :--- |
| **지속적 전달** | Continuous Delivery | 테스트를 통과한(green) 모든 커밋이 배포 가능한 상태이며, **사람이 직접 배포 버튼을 눌러** 릴리스합니다. |
| **지속적 배포** | Continuous Deployment | 테스트를 통과한 모든 커밋이 **사람의 개입 없이** 자동으로 프로덕션(prod)에 배포됩니다. |

### 자주 등장하는 핵심 용어 (Words you'll hear)
| 용어 | 의미 |
| :--- | :--- |
| **Pipeline** | 전체 자동화 흐름 |
| **Stage** | 여러 Job을 묶은 논리적 단계 |
| **Job** | 한 대의 머신(환경)에서 실행되는 Step들의 묶음 |
| **Runner** | Job을 실제로 실행하는 머신(서버/컨테이너) |
| **Artifact** | Job의 실행 결과로 생성되는 산출물 (이미지, 바이너리, 테스트 리포트 등) |

### 트리거 (Triggers)
- `push`, `pull request`, `main` 브랜치 병합, 버전 태그(예: `v1.4.0`), 정기 실행(`cron` 스케줄)

<details><summary>원본 인포그래픽 보기 (1/5)</summary>

![원본 인포그래픽 1/5](cicd-guide-01-what-cicd-is.jpg)

</details>

---

## 2. CI: 매 푸시마다 실행되는 것 (CI: what runs on every push)

```mermaid
flowchart LR
    A["push / PR"] --> B["lint"]
    A --> C["typecheck"]
    A --> D["unit tests x4 shards"]
    B --> E["build + integration"]
    C --> E
    D --> E
    style E fill:#ffd966,stroke:#333,stroke-width:2px,color:#000
```

### 빠른 검증부터 먼저 실행 (Fast checks first)
- **Lint**와 **Typecheck**는 몇 초 만에 실패 여부를 확인할 수 있으므로 느린 테스트보다 먼저 실행합니다.
- 서로 독립적인 Job은 <strong>병렬(parallel)</strong>로 실행합니다. 이 경우 전체 소요 시간은 가장 오래 걸리는 Job 하나와 같아집니다.

### 캐싱 (Caching)
- 락파일(lockfile)의 해시값을 키로 의존성을 캐싱합니다.
  - 예: `hashFiles('package-lock.json')`
- CI 환경에서는 `npm install` 대신 <strong><code>npm ci</code></strong>를 사용합니다. 락파일에 명시된 정확한 버전만 재현성 있게 설치하기 때문입니다.

### 느린 테스트 스위트 다루기 (Slow test suites)
- 테스트를 여러 머신으로 분할(sharding)하여 병렬 실행합니다.
  - 예: `jest --shard=1/4`, `playwright --shard=1/4`
- **Flaky test**(간헐적으로 실패하는 불안정한 테스트)는 원인을 수정하거나 격리(quarantine)해야 합니다. 성공할 때까지 재시도(retry)하는 습관은 실제 버그를 숨깁니다.

### `main` 브랜치 보호 (Protect main)
- **Branch protection**: 필수 체크(required checks)를 모두 통과하기 전에는 병합을 차단합니다.
- **Merge queue**: PR이 분기해 나온 과거 시점의 `main`이 아니라, **최신 `main` 위에 PR을 올려두고** 테스트한 뒤 병합합니다.

<details><summary>원본 인포그래픽 보기 (2/5)</summary>

![원본 인포그래픽 2/5](cicd-guide-02-ci-on-every-push.jpg)

</details>

---

## 3. 아티팩트와 환경 (Artifacts and environments)

```mermaid
flowchart LR
    A["build once on main"] --> B["app:3f9c2a1 (git SHA tag)"]
    B --> C["staging"]
    B --> D["prod (same image, different env vars)"]
    style B fill:#ffd966,stroke:#333,stroke-width:2px,color:#000
```

### 한 번만 빌드하기 (Build once)
- 이미지를 **딱 한 번만 빌드**한 뒤, 검증된 바로 그 이미지를 `staging`과 `prod`로 승격(promote)합니다.
- 환경마다 이미지를 다시 빌드하면, 결국 **테스트해보지 않은 결과물**을 프로덕션에서 실행하는 셈이 됩니다.

### 커밋 단위로 태깅하기 (Tag with the commit)
- 이미지는 `git SHA`로 태깅합니다. `latest` 태그는 언제든 가리키는 대상이 바뀔 수 있어 위험합니다.
- 이미지 다이제스트(`app@sha256:...`)를 사용하면 해당 참조가 다른 코드를 가리킬 가능성이 원천 차단됩니다.

### 설정과 시크릿 관리 (Config and secrets)
- 모든 환경에서 **동일한 이미지**를 사용하고, 환경별 설정은 <strong>환경 변수(env vars)</strong>로 주입합니다.
- **OIDC**: 장기 액세스 키(stored access keys)를 저장하는 대신, CI 실행마다 수명이 짧은 임시 클라우드 자격 증명(short-lived creds)을 발급받습니다.

### 데이터베이스 마이그레이션 (Database migrations)
- **Expand, then contract** 전략: 새 컬럼을 먼저 추가(expand)하고 코드를 배포한 뒤, 기존 컬럼을 나중에 제거(contract)합니다.
- 배포가 진행되는 동안에는 **구버전 코드와 신버전 코드가 동시에 실행**되므로, 두 버전 모두 변경된 스키마와 호환되어야 합니다.

<details><summary>원본 인포그래픽 보기 (3/5)</summary>

![원본 인포그래픽 3/5](cicd-guide-03-artifacts-and-environments.jpg)

</details>

---

## 4. 안전하게 배포하기 (Deploying safely)

```mermaid
flowchart LR
    A["new version"] --> B["5% of traffic"]
    B -- "errors ok?" --> C["25% of traffic"]
    C -- "errors ok?" --> D["100% of traffic"]
    B -. "error rate or p99 up" .-> R["rollback (traffic back to old version)"]
    C -. "error rate or p99 up" .-> R
    style D fill:#ffd966,stroke:#333,stroke-width:2px,color:#000
```

### 주요 배포 전략 비교
| 전략 | 동작 방식 | 특징 및 관련 도구 |
| :--- | :--- | :--- |
| **Rolling** | 인스턴스를 한 번에 몇 개씩 점진적으로 교체 | Kubernetes: `maxSurge`, `maxUnavailable` 설정으로 제어 |
| **Blue/green** | 동일한 전체 환경을 2개(Blue, Green) 구성하여 트래픽을 Green으로 전환 | 기존 Blue 환경을 유지하므로 **즉시 롤백(instant rollback)** 가능 |
| **Canary** | 전체 트래픽 중 소량(예: 5% → 25%)만 새 버전으로 보내 에러율과 지연 시간(latency, p99) 비교 | 자동화 도구: **Argo Rollouts**, **Flagger** |
| **Feature flags** | 코드를 비활성화(turned off) 상태로 먼저 배포하고, 나중에 일부 사용자에게만 기능 활성화 | <strong>배포(Deploy)</strong>와 <strong>릴리스(Release)</strong>를 두 개의 독립된 단계로 분리 |

### 롤백 (Rollback)
- 롤백의 본질은 <strong>이전 이미지 태그를 다시 배포(redeploy)</strong>하는 것입니다.
- 장애가 터졌을 때 처음 시도하지 말고, <strong>실제로 필요해지기 전에 미리 훈련(practise)</strong>해 두어야 합니다.

<details><summary>원본 인포그래픽 보기 (4/5)</summary>

![원본 인포그래픽 4/5](cicd-guide-04-deploying-safely.jpg)

</details>

---

## 5. 프로덕션 체크리스트 (Production checklist)

### GitHub Actions 기본 템플릿 (`.github/workflows/ci.yml`)

```yaml
on: [push, pull_request]
permissions:
  contents: read
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<sha>
      - run: npm ci && npm test
```

### 공급망 보안 (Supply chain)
- 서드파티 GitHub Actions는 태그(`@v4`)가 아니라 <strong>전체 커밋 SHA(<code>@&lt;sha&gt;</code>)</strong>로 고정(pin)합니다.

> [!WARNING] 실제 사고 사례 (2025년 3월)
> `tj-actions/changed-files` 액션의 태그가 악성 코드로 재지정(repointed)되어, 이를 태그로 참조하던 워크플로우의 **시크릿(secrets)이 유출**된 공급망 공격이 발생했습니다.

### 최소 권한 원칙 (Permissions)
- 워크플로우 최상단에 `permissions: contents: read`를 기본으로 선언하고, 추가 권한이 필요한 Job에서만 개별적으로 권한을 확장합니다.
- `pull_request_target` 트리거에서는 **절대 PR 코드를 체크아웃하여 실행하지 않습니다.** 해당 컨텍스트에는 저장소의 시크릿 접근 권한이 포함되어 있기 때문입니다.

### 실행 속도 최적화 (Speed)
- `concurrency`와 `cancel-in-progress: true`를 조합하면 같은 브랜치에 새 커밋이 push될 때 이전 실행을 자동으로 취소하여 리소스와 대기 시간을 절약합니다.

### 시니어가 측정하는 지표 (DORA Metrics)
| 지표 | 의미 |
| :--- | :--- |
| **Deploy frequency** | 프로덕션 배포 빈도 |
| **Lead time** | 커밋부터 프로덕션 배포까지 걸리는 시간 |
| **Change failure rate** | 배포 후 장애/롤백이 발생하는 비율 |
| **Time to restore** | 장애 발생 후 서비스를 복구하는 데 걸리는 시간 |

### 다음 학습 주제 (Learn next)
- **GitOps** (Argo CD)
- **PR별 프리뷰 환경** (Preview environments per PR)
- **SLSA 빌드 출처 증명** (SLSA build provenance)

<details><summary>원본 인포그래픽 보기 (5/5)</summary>

![원본 인포그래픽 5/5](cicd-guide-05-production-checklist.jpg)

</details>
