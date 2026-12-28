---
title: "Servlet과 Tomcat 내부 동작 원리"
date: 2026-07-01T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "Spring", "Tomcat", "Servlet"]
summary: "Java Servlet의 생명주기와 멀티스레드 싱글톤 모델, 그리고 Apache Tomcat 내부에서 요청이 Connector부터 Wrapper까지 처리되는 아키텍처 흐름을 정리합니다."
---

## Servlet이란

자바를 사용하여 웹 페이지를 동적으로 생성하는 서버 측 프로그램 또는 그 규격(Specification)을 의미한다.
웹 서버는 기본적으로 HTML, CSS, 이미지와 같은 정적 리소스만 반환할 수 있는데, 사용자의 로그인 요청을 처리하거나 데이터베이스의 정보를 조회하여 화면을 구성하는 등의 동적 기능을 수행하려면 백엔드에서 작동하는 프로그램이 필요하다. 자바 진영에서는 이 역할을 수행하는 기술이 Servlet이다.

## 주요 특징

- 자바 기반 기술: 자바 클래스 형태로 작성되며, `HttpServlet` 클래스를 상속받아 구현한다.
- 스레드 기반 동작: 클라이언트의 요청(Request)이 들어올 때마다 새로운 프로세스를 생성하는 것이 아니라, 기존 프로세스 내에서 스레드(Thread)를 생성하여 요청을 처리하므로 메모리 소모가 적고 효율적이다.
- 컨테이너에 의한 관리: 서블릿은 스스로 동작하지 못하며, 생성부터 소멸까지 생명주기(Lifecycle)를 서블릿 컨테이너(Servlet Container, 예: Apache Tomcat)가 관리한다.

## 서블릿의 생명주기 (Lifecycle)

서블릿 컨테이너는 서블릿 객체를 싱글톤 패턴과 유사하게 관리하며, 다음과 같은 단계로 제어한다.

1. 초기화(`init()` 메서드): 서블릿 객체가 처음 생성될 때 단 한 번만 호출된다. 필요한 리소스를 로드하는 등의 설정 작업을 수행한다.
2. 요청 처리(`service()` 메서드): 클라이언트의 HTTP 요청(GET, POST 등)이 들어올 때마다 스레드가 생성되어 호출된다. 내부적으로 요청 방식에 따라 `doGet()`, `doPost()` 등의 메서드를 실행한다.
3. 종료(`destroy()` 메서드): 서블릿 컨테이너가 종료되거나 서블릿이 더 이상 필요 없을 때 호출되어 메모리에서 해제된다.

## 서블릿 컨테이너(Servlet Container)의 역할

서블릿은 독립적인 `main` 메서드를 가지고 스스로 실행되는 프로그램이 아니라, 톰캣(Tomcat)과 같은 서블릿 컨테이너 내부에서 구동되며, 컨테이너는 다음과 같은 핵심 기능을 제공한다.

- **통신 지원**: 서블릿과 웹 서버가 통신할 수 있는 소켓을 생성하고, HTTP 프로토콜을 파싱하여 복잡한 네트워크 통신 과정을 자동화해 준다. 개발자는 비즈니스 로직에만 집중할 수 있다.
- **생명주기 관리(Lifecycle Management)**: 서블릿 클래스를 로딩하여 인스턴스화하고, 초기화 메서드를 호출하며, 요청을 전달하고, 수명이 다하면 가비지 컬렉션을 시키는 전 과정을 제어한다.
- **멀티스레드 지원 및 관리**: 클라이언트의 요청이 들어올 때마다 스레드를 생성하거나 스레드풀(Thread Pool)에서 스레드를 할당하여 서블릿을 실행한다.

## 서블릿의 동작 흐름 (Architecture)

클라이언트가 특정 URL을 통해 서버에 요청을 보낼 때, 서블릿 컨테이너 내부에서는 다음과 같은 순서로 작업이 진행된다.

```mermaid
sequenceDiagram
    autonumber
    participant Client as Client (Browser)
    participant WS as Web Server
    participant SC as Servlet Container (Tomcat)
    participant Servlet as Servlet Instance

    Client->>WS: HTTP Request (GET /board)
    WS->>SC: WAS로 요청 이관
    Note over SC: 1. HttpServletRequest / Response 객체 생성<br/>2. 해당 URL에 매핑된 서블릿 확인
    SC->>Servlet: service(request, response) 호출
    Note over Servlet: 요청 메서드(GET)에 따라<br/>doGet() 실행 및 비즈니스 로직 처리
    Servlet-->>SC: 응답 데이터(HTML/JSON 등)를 Response 객체에 기록
    SC-->>WS: Response 객체를 HTTP Response 포맷으로 변환
    WS-->>Client: HTTP Response 반환
    Note over SC: 사용된 Request, Response 객체 소멸
```

1. **객체 생성**: 서블릿 컨테이너는 HTTP 요청이 들어오면 환경 정보를 담을 `HttpServletRequest` 객체와 응답을 보낼 `HttpServletResponse` 객체를 핵심 데이터 포맷에 맞게 생성한다.
2. **서블릿 확인**: `web.xml` 설정이나 `@WebServlet` 애노테이션을 참조하여 요청된 URL이 어떤 서블릿과 매핑되어 있는지 찾는다.
3. **메서드 실행**: 컨테이너는 해당 서블릿의 `service()` 메서드를 호출하며, 이때 1번에서 생성한 `Request`와 `Response` 객체를 인자로 넘겨준다. `service()` 메서드는 HTTP Method(GET, POST)를 판단하여 `doGet()`이나 `doPost()`를 호출한다.
4. **반환 및 소멸**: 서블릿 동작이 끝나고 응답이 클라이언트에 전달되면, 사용된 `HttpServletRequest`와 `HttpServletResponse` 객체는 즉시 소멸한다.

## 서블릿의 싱글톤(Singleton) 멀티스레드 모델

메모리와 성능 최적화를 위해 서블릿 컨테이너는 아주 중요한 방식으로 스레드를 관리한다.

- **최초 요청 시에만 객체 생성 (싱글톤)**
  서블릿 컨테이너는 클라이언트의 요청이 올 때마다 서블릿 객체를 새로 만들지 않는다. 최초 요청 시 단 한 번만 서블릿 객체를 메모리에 생성(`init()` 실행)해 두고, 이후의 요청부터는 이미 생성된 **동일한 서블릿 인스턴스를 재사용**한다.
- **요청당 스레드(Thread-per-Request) 할당**
  동일한 하나의 서블릿 인스턴스에 수많은 클라이언트 요청이 동시에 들어오면, 서블릿 컨테이너는 스레드 풀(Thread Pool)에서 가용한 스레드를 하나씩 꺼내어 각각의 스레드에게 `service()` 메서드를 실행하도록 맡긴다.

> [!WARNING]
> 서블릿 객체는 여러 스레드가 동시에 공유하여 접근하므로, 서블릿 클래스의 멤버 변수(필드)에 상태 값을 저장하거나 수정하는 행위는 대단히 위험하다. 동시성 이슈(Thread-safe 하지 않은 상태)가 발생할 수 있기 때문에, 서블릿 내부의 데이터는 반드시 지역 변수(Local Variable)나 `HttpServletRequest` 객체의 속성(Attribute) 내에서만 다루어야 한다.

## 로우레벨 서블릿 코드로 보는 예시

과거 Spring 프레임워크 없이 순수 자바로 웹 애플리케이션을 개발할 때는 아래와 같이 서블릿을 직접 구현했다.

```java
import java.io.IOException;
import java.io.PrintWriter;
import javax.servlet.ServletException;
import javax.servlet.annotation.WebServlet;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

// URL 매핑 설정: /hello 주소로 들어오는 요청을 이 서블릿이 처리함
@WebServlet("/hello")
public class HelloServlet extends HttpServlet {

    @Override
    public void init() throws ServletException {
        // 최초 1회만 실행되는 초기화 로직
    }

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        // 1. 요청 데이터 획득
        String name = request.getParameter("name");

        // 2. 응답 형식 및 인코딩 설정
        response.setContentType("text/html;charset=UTF-8");

        // 3. 동적 HTML 생성 및 반환
        PrintWriter out = response.getWriter();
        out.println("<html>");
        out.println("<body>");
        out.println("<h1>안녕하세요, " + name + "님!</h1>");
        out.println("</body>");
        out.println("</html>");
    }
}
```

## Tomcat 내부의 처리 흐름 아키텍처

```mermaid
sequenceDiagram
    autonumber
    participant Client as 브라우저 (Client)
    participant Conn as Tomcat Connector (8080)
    participant Engine as Catalina Engine
    participant Host as Virtual Host (www.test.com)
    participant Context as Context (웹 애플리케이션)
    participant Wrapper as Wrapper (Wrapper Servlet)

    Client->>Conn: 1. HTTP Request (www.test.com:8080)
    Conn->>Conn: 2. 로우 소켓 데이터를 가공하여<br/>org.apache.coyote.Request 생성
    Conn->>Engine: 3. Engine 모듈로 요청 전달
    Engine->>Host: 4. 요청 헤더의 Host를 분석하여<br/>매핑된 가상 호스트로 전달
    Host->>Context: 5. URL 패스를 분석하여<br/>해당 웹 앱(Context)으로 전달
    Context->>Wrapper: 6. web.xml / 애노테이션 참조 후<br/>정확한 서블릿 매핑 및 호출
```

### 상세 단계별 메커니즘

#### 단계 1: Connector의 요청 수신 및 객체 변환

- **포트 청취(Listen)**: Tomcat의 Connector 모듈(기본적으로 HTTP/1.1 Connector)이 8080 포트를 통해 들어오는 로우 레벨 TCP/IP 소켓 연결을 받는다.
- **프로토콜 파싱**: Connector는 HTTP 요청 메시지를 읽어 파싱한 후, Tomcat 내부에서 사용하는 `org.apache.coyote.Request`와 `Response` 객체로 변환한다.
- **스레드 할당**: 이 시점에 Connector 내부의 스레드 풀(Executor)에서 작업 스레드를 하나 꺼내어 해당 요청 처리 파이프라인에 할당한다.

#### 단계 2: Container 파이프라인 진입 (Catalina Engine)

- Connector는 가공된 요청 객체를 톰캣의 최상위 서블릿 컨테이너 엔진인 **Catalina Engine**에 넘긴다.
- Engine은 알맞은 가상 호스트를 찾기 위한 진입점 역할을 한다.

#### 단계 3: 가상 호스트(Host) 매핑

- Engine은 HTTP 요청 헤더의 `Host` 필드 정보(예: `www.test.com`)를 분석한다.
- Tomcat 설정 파일(`server.xml`)에 정의된 `<Host name="www.test.com">` 설정과 일치하는 가상 호스트 모듈로 요청을 라우팅한다.

#### 단계 4: 컨텍스트(Context) 배분

- Host 모듈은 포트 번호 뒤에 붙는 URL 패스(Context Path, 예: `/` 또는 `/app`)를 확인한다.
- `www.test.com:8080` 뒤에 경로가 없으면 기본 루트 컨텍스트인 `ROOT` 웹 애플리케이션(Context)으로 요청을 전달한다.
- 이 Context 단이 자바 진영의 ServletContext에 대응되며, 하나의 웹 애플리케이션 단위를 의미한다.

#### 단계 5: 래퍼(Wrapper)를 통한 서블릿 최종 실행

- Context는 해당 웹 앱 내부의 `web.xml` 설정이나 `@WebServlet` 애노테이션 배포 서술자를 조회한다.
- 요청된 최종 자원 경로와 매핑되는 개별 서블릿(Spring의 경우 `DispatcherServlet`)의 관리자 역할을 하는 Wrapper 모듈을 호출한다.
- Wrapper는 이전에 설명한 서블릿 생명주기에 따라, 해당 서블릿 인스턴스가 메모리에 없으면 생성(`init()`)하고, 최종적으로 표준 서블릿 규격 객체인 `HttpServletRequest`와 `HttpServletResponse`로 포장하여 서블릿의 `service()` 메서드를 스레드 상에서 실행한다.
