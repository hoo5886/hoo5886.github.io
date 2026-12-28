---
title: "Cross-Origin Resource Sharing (CORS)"
date: 2026-05-25T09:00:00+09:00
lastmod: 2026-06-26T09:00:00+09:00
draft: false
categories: ["Web & Network"]
tags: ["CORS", "Web", "HTTP", "Security"]
summary: "동일 오리진 정책(SOP)을 확장하는 CORS의 정의, 목적, 동작 방식, 사전 요청(Preflight) 흐름 및 보안 모범 사례를 정리합니다."
---

## 1. 정의
- CORS는 애플리케이션을 통합하기 위한 메커니즘.
- **한 도메인에서 로드되어 다른 도메인에 있는 리소스와 상호작용하는 클라이언트 웹 애플리케이션에 대한 방법을 정의.**
- 복잡한 앱의 경우 클라이언트 측 코드에서 서드 파티 API 및 리소스를 참조하는 경우가 많기 때문에 유용.
- CORS를 사용하면 클라이언트 브라우저에서 데이터를 전송하기 전에 서드 파티 서버를 확인하여 요청 승인 여부를 확인할 수 있다.

---

## 2. 목적
- CSRF(Cross-Site Request Forgery)는 피해자의 브라우저에서 다른 앱으로 가짜 클라이언트 요청을 전송.
- 예를 들어 피해자가 은행 애플리케이션에 로그인하면 피해자를 속여 새 브라우저 탭에서 외부 웹 사이트를 로드. 이 외부 웹사이트는 피해자의 쿠키 보안 인증 정보를 사용하고 데이터를 릴레이하여 피해자인 것처럼 가장하면서 은행 애플리케이션에 데이터를 전달. 그러면 권한이 없는 사용자에게 은행 앱에 대한 액세스 권한이 부여.
- 이런 CSRF 문제를 방지하기 위해 CORS 정책을 구현.

### 2.1 동일 오리진 정책 (Same-Origin Policy)
- 오늘날의 브라우저에서는 클라이언트가 클라이언트의 URL과 동일한 오리진의 리소스만 요청을 보낼 수 있다.
- 클라이언트 URL의 프로토콜, 포트 및 호스트 이름은 모두 클라이언트에서 요청하는 서버와 일치해야 한다.

#### `http://store.aws.com/dir/page.html` 기준 비교
예를 들어 아래 URL의 오리진과 클라이언트 URL의 오리진을 비교해보자.

| URL | 결과 | 추론 |
| --- | --- | --- |
| `http://store.aws.com/dir2/new.html` | 동일한 오리진 | 경로만 다름 |
| `http://store.aws.com/dir/inner/other.html` | 동일한 오리진 | 경로만 다름 |
| `https://store.aws.com/page.html` | 다른 오리진 | 다른 프로토콜 |
| `http://store.aws.com:81/dir/page.html` | 다른 오리진 | 다른 포트(http://는 기본적으로 포트 80임) |
| `http://news.aws.com/dir/page.html` | 다른 오리진 | 다른 호스트 |

- CORS는 동일 오리진 정책을 확장한 것.
- 외부 서드 파티와 승인 하에 리소스를 공유하려면 CORS가 필요하다. 예를 들어 공개되거나 승인된 외부 API에서 데이터를 가져오려는 경우 CORS가 필요하다. 또한 권한이 있는 서드 파티가 서버 리소스에 액세스하는 것을 허용하려는 경우에도 CORS가 필요.

---

## 3. 동작 방식
- 표준 인터넷 통신에서 브라우저는 앱 서버에 HTTP 요청을 보내고 HTTP 응답으로 데이터를 수신하여 표시함.
- 브라우저 용어에서는 현재 브라우저 URL을 현재 오리진이라고 하고 서드 파티 URL을 크로스 오리진이라고 한다.
- 크로스 오리진 요청을 할 때 요청-응답 프로세스는 다음과 같다.
  1. 브라우저는 <u>현재 오리진의 프로토콜, 호스트, 포트에 대한 정보가 포함된</u> **오리진 헤더**를 요청에 추가.
  2. 서버는 현재 오리진 헤더를 확인하고 **요청된 데이터**와 **`Access-Control-Allow-Origin` 헤더**로 응답.
  3. 브라우저는 액세스 제어 요청 헤더를 확인한 후 반환된 데이터를 클라이언트 앱과 공유.

서버에서 크로스 오리진 액세스를 허용하지 않는 경우에는 오류 메시지로 응답.

### 3.1 예시
- `https://news.example.com`에서 `partner-api.com`의 API 리소스에 액세스하려고 한다.
- `https://partner-api.com`의 개발자는 먼저 `news.example.com`을 허용된 오리진 목록에 추가하고 CORS 헤더를 구성. 이를 위해 서버 구성 파일에 아래 줄을 추가:
  - `Access-Control-Allow-Origin: https://news.example.com`
- CORS 액세스가 구성되면 `news.example.com`에서 `partner-api.com`의 리소스를 요청할 수 있다. 모든 요청에서 `partner-api.com`은 `Access-Control-Allow-Credentials: "true"`로 응답. 브라우저는 이 응답을 통해 통신이 승인됐음을 인지하고 크로스 오리진 액세스를 허용.
- 여러 오리진에 대한 액세스 권한을 부여하려면 쉼표로 구분된 목록이나 `*`와 같은 와일드카드 문자를 사용하여 모든 사용자에게 액세스 권한을 부여.

### 3.2 CORS 사전 요청 (Preflight Request)
일부 HTTP 요청은 복잡한 것으로 간주되어 실제 요청을 보내기 전에 서버 확인이 필요. 이 사전 승인 프로세스를 사전 요청이라고 한다.

#### 복잡한 크로스 오리진 요청
- GET, POST 또는 HEAD 외의 메서드
- Accept-Language, Accept 또는 Content-Language 외의 헤더
- `multipart/form-data`, `application/x-www-form-urlencoded` 또는 `text/plain` 외의 Content-Type 헤더

기존 데이터를 삭제하거나 수정하라는 요청은 복잡한 것으로 간주.

#### 사전 요청 동작 방식
사전 요청이 필요한 경우 브라우저에서 사전 요청이 생성된다. 이 요청은 다음과 같은 *OPTIONS* 요청이다.

```http
OPTIONS /data HTTP/1.1

Origin: https://example.com

Access-Control-Request-Method: DELETE
```

브라우저는 실제 요청 메시지 전에 사전 요청을 보낸다. 서버는 서버가 클라이언트 URL에서 수락할 의향이 있는 크로스 오리진 요청에 대한 정보를 사용하여 사전 요청에 응답해야 한다. 서버 응답 헤더에는 다음이 포함되어야 한다.
- `Access-Control-Allow-Methods`
- `Access-Control-Allow-Headers`
- `Access-Control-Allow-Origin`

```http
Access-Control-Allow-Headers: Content-Type

Access-Control-Allow-Origin: https://news.example.com

Access-Control-Allow-Methods: GET, DELETE, HEAD, OPTIONS
```

사전 요청 응답에는 경우에 따라 `Access-Control-Max-Age` 헤더가 추가로 포함된다. 이 지표는 브라우저에서 사전 요청 결과를 캐시하는 기간(초)을 지정. 캐싱을 사용하면 브라우저에서 사전 요청 사이에 여러 복잡한 요청을 전송할 수 있다. `max-age`로 지정된 시간이 경과하기 전까지는 다른 사전 요청을 보내지 않아도 된다.

```mermaid
sequenceDiagram
    participant B as Browser (Origin: yourdomain.com)
    participant S as Cross-Origin Server (example.com)

    Note over B, S: 1. Preflight Request
    B->>S: OPTIONS /resource
    Note right of B: Access-Control-Request-Method: GET<br/>Origin: http://www.yourdomain.com

    Note over B, S: 2. Preflight Response
    S-->>B: 200 OK
    Note left of S: Access-Control-Allow-Origin: http://www.yourdomain.com<br/>Access-Control-Allow-Methods: GET, PUT, POST...

    Note over B, S: 3. Actual Request
    B->>S: GET /resource
    Note right of B: Origin: http://www.yourdomain.com

    Note over B, S: 4. Actual Response
    S-->>B: 200 OK (Resource Data)
```

### CORS 모범 사례
서버에 CORS를 구성할 때 다음 사항에 유의해야 한다.

#### 적절한 액세스 목록 정의
쉼표(`,`)로 구분된 목록을 사용하여 개별 도메인에 대한 액세스 권한을 부여하는 것이 항상 가장 좋다. API를 공개하려는 경우가 아니라면 와일드카드를 사용하지 않는 것이 좋다. 와일드카드나 정규식을 사용하는 경우 취약성이 발생할 수 있다.

#### 목록에서 `null` 오리진 사용 방지
일부 브라우저는 파일 요청 또는 로컬 호스트의 요청과 같은 특정 시나리오에서 요청 헤더에 `null` 값을 포함할 수 있다. 허용 목록에 `null` 오리진을 추가하면 무단 요청에 액세스 권한이 부여될 수 있으므로 보안 위험이 발생할 수 있다.

---

## 참조
1. [AWS CORS란 무엇인가요?](https://aws.amazon.com/ko/what-is/cross-origin-resource-sharing/)
