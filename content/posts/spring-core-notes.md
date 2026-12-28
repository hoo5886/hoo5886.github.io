---
title: "Spring 핵심 정리: IoC, Bean, Web MVC와 DispatcherServlet"
date: 2026-05-12T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "Spring", "Spring MVC", "IoC", "Bean"]
summary: "Spring Framework의 IoC 컨테이너(BeanFactory, ApplicationContext), Bean과 Configuration Metadata, 그리고 Spring Web MVC의 DispatcherServlet 동작 흐름과 주요 애노테이션을 정리합니다."
---

## Inversion Of Control

프로그램 제어 흐름을 개발자가 작성한 코드가 아닌 외부 프레임워크/컨테이너가 관리하는 것.

### Traditional Control Flow vs IoC

- **TCF**: Library 사용, 개발자가 lib 코드 호출, 객체 생성/의존성 설정/생명주기 관리를 모두 개발자가 직접 제어.
- **IoC**: framework 사용. 개발자가 비즈니스 코드 작성, framework가 적절한 시점에 개발자의 코드 호출. 객체 생성/관리 권한이 framework로 넘어감.

## Spring Framework

```mermaid
flowchart LR
    A[org.springframework.beans] --> C[basis for springframework's IoC container]
    B[org.springframework.context] --> C
```

- **BeanFactory IF**: advance configuration mechanism capable of management any type of obj.
- **ApplicationContext**: sub-IF of `BeanFactory`.
  - Easier integration w/ spring's AOP Features
  - Event publication
  - Management source handling

`org.springframework.context.ApplicationContext`: interface represents the Spring IoC container and is responsible for instantiating, configuring and assembling the beans. The container gets its instructions on the components to instantiate, configure, and assemble by reading configuration metadata. The configuration metadata can be represented as annotated component classes, configuration classes w/ factory methods, or external XML files or Groovy scripts.

**Container**: `org.springframework.context.ApplicationContext` — Spring IoC Container for instantiating, configuring and **assembling(조립)** beans by reading configuration metadata.

- configuration **'Meta-data'** from which the Container gets the instructions
- The Configuration Meta-data can be represented as annotated component classes, configuration classes w/ factory methods or external XML files.

```mermaid
graph TD
    %% 노드 정의
    POJO["Your Business Objects (POJOs)"]
    Metadata["Configuration Metadata"]
    Container["The Spring Container"]
    System["Fully configured system <br/> <b>Ready for Use</b>"]

    %% 캡션 노드 (투명하게 설정)
    Caption["<i>Figure 1. The Spring IoC container</i>"]

    %% 연결 흐름
    POJO --> Container
    Metadata --> Container
    Container -- produces --> System

    %% 캡션을 하단에 배치하기 위한 더미 연결 (선은 보이지 않게 처리)
    System ~~~ Caption

    %% 스타일 설정
    style Container fill:#ADD8E6,stroke:#333
    style System fill:#008000,stroke:#333,color:#FFFFFF

    %% 캡션 스타일: 배경과 테두리를 없애고 이탈릭체 적용
    style Caption fill:none,stroke:none,font-size:14px
```

Spring configuration consists of one or more than one bean def. These bean defs correspond to the actual obj that make up your App.

### Configuration Metadata

The spring IoC container consumes a form of configuration metadata. This configuration metadata represents how you, as an application developer, tell the Spring container to instantiate, configure, and assemble the components in your app.
The Spring IoC container itself is totally decoupled fr. the format in which this configuration metadata is actually written. These days many developers choose `Java-based configuration` for their Spring applications.

- `Annotation-based configuration`: define beans using annotation-based configuration metadata on your app's component classes.
- `Java-based configuration`: define beans external to your app classes by using Java-based configuration classes. To use these features, see the `@Configuration`, `@Bean`, `@Import` and `DependsOn` annotations.

Spring configuration consists of one or more than one bean def. These bean defs correspond to the actual obj that make up your app.
Typically, you define service layer objects, persistence layer objects such as repositories or data access objects (DAOs), presentation objects such as Web controllers, infrastructure objects such as a JPA `EntityManagerFactory`, JMS queues, and so forth.
Typically, one does not configure fine-grained domain objects in the container, because it is usually the responsibility of repositories and business logic to create and load domain objects.

## Bean

애플리케이션을 구성하는 여러 개체 중 스프링 컨테이너에 의해 관리되는 객체를 '빈'이라고 부른다. 이 빈들이 모여 하나의 애플리케이션을 구성하게 된다.

### 핵심 정의

- **관리 주체**: 개발자가 `new` 키워드로 생성하는 것이 아니라 컨테이너가 생성/소멸 등 생명주기 전체를 관리
- **설정 기반**: 사용자가 제공한 설정 메타데이터(Annotation, XML, Java Code 등)를 바탕으로 생성된다.
- **구성 요소**: 컨테이너 내부적으로는 각 빈이 `BeanDefinition` 객체로 표현되며, 여기에는 해당 객체의 구현 클래스, 의존성, 범위 등이 포함된다.

### 빈 정의(Bean Definition)의 포함 내용

컨테이너가 빈을 만들고 관리하기 위해 보유하는 메타데이터 정보는 다음과 같다.

- **Class:** 빈으로 생성할 실제 구현 클래스.
- **Name:** 빈의 식별자(Identifier).
- **Scope:** 객체의 생존 범위(예: `singleton`, `prototype`).
- **Constructor arguments:** 객체 생성 시 주입할 생성자 인자.
- **Properties:** 객체 생성 후 설정할 프로퍼티 값.
- **Autowiring mode:** 다른 빈과의 의존성을 자동으로 연결하는 방식.
- **Lifecycle Callbacks:** 초기화(`init-method`) 및 제거(`destroy-method`) 시 호출할 메서드 정보.

### 일반 객체(POJO)와의 차이점

일반 자바 객체와 빈의 가장 큰 차이는 **제어권**에 있다.

- **POJO**: 개발자가 필요한 시점에 생성하고 사용한 뒤 가비지 컬렉터에 의해 소멸
- **빈**: 컨테이너가 앱 시작 시점에(혹은 설정에 따라 필요 시점에) 객체를 미리 생성해두고, 필요한 곳에 주입(DI)해주며, 앱 종료 시 안전하게 제거.

A Spring IoC container manages more than one bean. These beans are created w/ configuration metadata that you supply to the container, represented as `BeanDefinition` objects with the following metadata:

- **overriding Bean**: When a bean is registered using an identifier that is already allocated.
- **Java Conf.**: A corresponding `@Bean` method overrides a scanned bean class w/ the same component name as long as the return type of the `@Bean` method matches.
- **Instantiating Bean (It's a recipe for creating an obj)**:
  - `@Bean` = `<bean>` = bean injection
  - `@Component` = Bean Register

## Spring Web MVC

Spring Web MVC is the original web framework built on the Servlet API and has been included in the Spring Framework from the very beginning. The formal name, "Spring Web MVC," comes from the name of its source module, but it is more commonly known as "Spring MVC".

### Dispatcher Servlet

Spring MVC framework의 핵심 구성 요소. 모든 HTTP 요청을 먼저 받아 적절한 container로 배분한다.

`WebApplicationContext`:

- is used for config. of `DispatcherServlet`
- extends a plain `ApplicationContext`
- contains `Infrastructure Bean`
  - data repositories
  - business service
  - both have to be shared on multiple Servlet Instance.

For many apps, having a single `WebApplicationContext` is simple and suffices. It is also possible to have a context hierarchy where one root `WebApplicationContext` is shared. `DispatcherServlet` delegates to specific beans to process req. mapping.

```mermaid
sequenceDiagram
    participant C as Client (Browser)
    participant DS as DispatcherServlet
    participant HM as HandlerMapping
    participant HA as HandlerAdapter
    participant CTRL as Controller
    participant VR as ViewResolver
    participant V as View

    C->>DS: 1. HTTP Request (URL)
    DS->>HM: 2. 요청을 처리할 컨트롤러 검색
    HM-->>DS: 3. 해당 컨트롤러 정보 반환

    DS->>HA: 4. 컨트롤러 실행 위임
    HA->>CTRL: 5. 비즈니스 로직 수행
    CTRL-->>HA: 6. 결과 반환 (ModelAndView/Data)
    HA-->>DS: 7. 결과 및 논리적 뷰 이름 반환

    DS->>VR: 8. 논리적 뷰 이름을 실제 경로로 변환 요청
    VR-->>DS: 9. 실제 뷰 객체(View) 반환

    DS->>V: 10. 모델 데이터 포함하여 렌더링 요청
    V-->>DS: 11. 결과 화면(HTML 등) 생성
    DS->>C: 12. HTTP Response (최종 응답)
```

```mermaid
flowchart TB
    DS["DispatcherServlet"]

    subgraph ServletCtx["Servlet WebApplicationContext"]
        ServletDesc["containing controllers, view resolvers,<br/>and other web-related beans"]

        C["Controllers"]
        V["ViewResolver"]
        H["HandlerMapping"]

        ServletDesc ~~~ C
        C ~~~ V
        V ~~~ H
    end

    subgraph RootCtx["Root WebApplicationContext"]
        RootDesc["containing middle-tier services,<br/>datasources, etc."]

        S["Services"]
        R["Repositories"]

        RootDesc ~~~ S
        S ~~~ R
    end

    DS --> ServletCtx
    ServletCtx -->|"Delegates if no bean found"| RootCtx

    %% Styles
    classDef servlet fill:#ffffff,stroke:#5cad3b,stroke-width:3px,color:#222;
    classDef bean fill:#ffffff,stroke:#5cad3b,stroke-width:3px,color:#222;
    classDef desc fill:transparent,stroke:transparent,color:#555;

    class DS servlet;
    class C,V,H,S,R bean;
    class ServletDesc,RootDesc desc;
```

#### Spring MVC special beans

**`DispatcherServlet` delegates to specific beans to process req & render the appropriate resp.** By "special beans" we mean Spring-managed `Object` instances that implement framework contracts. Those usually come w/ built-in **contracts**[^1], but you can customize their properties and extend or replace them.

The following table lists the special beans detected by the `DispatcherServlet`:

| Bean Type | Explanation |
| --- | --- |
| `HandlerMapping` | Map a req to a handler along w/ a list of `interceptors` for `pre-` and `post-` processing. The mapping is based on some criteria, the details of which vary by `HandlerMapping` implementation. The 2 main `HandlerMapping` implementations are `RequestMappingHandlerMapping` (which supports `@RequestMapping` annotated methods) and `SimpleUrlHandlerMapping` (which maintains explicit registrations of URI path patterns to handler). |
| `HandlerAdapter` | Help the `DispatcherServlet` to invoke a handler mapped to a request, regardless of how the handler is actually invoked. For example, invoking an annotated controller requires resolving annotations. The main purpose of a `HandlerAdapter` is to shield the `DispatcherServlet` from such details. |
| `HandlerExceptionResolver` | Strategy to resolve exceptions, possibly mapping them to handlers, to HTML error views, or other targets. |
| `ViewResolver` | Resolve logical `String`-based view names returned from a handler to an actual `View` w/ which to render to the response. |
| `LocaleResolver`, `LocaleContextResolver` | |
| `MultipartResolver` | Abstraction for parsing a multi-part request (for example, browser form file upload) with the help of some multipart parsing library. |
| `FlashMapManager` | |

- `HandlerMapping`: Map a req to a handler along w/ a list of `interceptors` for `pre-` and `post-` processing. The mapping is based on some criteria, the details of which vary by `HandlerMapping` implementation. The 2 main `HandlerMapping` implementations are `RequestMappingHandlerMapping` (which supports `@RequestMapping` annotated methods) and `SimpleUrlHandlerMapping` (which maintains explicit registrations of URI path patterns to handler).
- `HandlerAdapter`: Help the `DispatcherServlet` to invoke a handler mapped to a req.
- `ViewResolver`: Resolve logical `String`-based view names returned from a handler to an actual view.

## Devtools

자세한 내용은 [Spring Devtools](/posts/spring-devtools/) 참고.

## Annotation

1. `@RequestMapping`
   특정 HTTP 요청 URL을 컨트롤러의 특정 메서드와 연결(Mapping)하기 위해 사용하는 애노테이션. 클라이언트가 특정 주소로 요청을 보내면, 스프링은 이 애노테이션을 확인하여 어떤 로직을 실행할지 결정합니다.
   - **주요 속성**
     - `value`: 연결할 URL 경로를 지정
     - `method`: HTTP 요청 메서드를 지정
     - `params`: 특정 파라미터가 있어야 매핑되도록 제한
     - `headers`: 특정 HTTP 헤더가 포함되어야 매핑됨
   - **축약형 애노테이션(Composed Annotations)**
     - `@GetMapping` == `@RequestMapping(method = RequestMethod.GET)`
     - `@PostMapping` == `@RequestMapping(method = RequestMethod.POST)`
     - `@PutMapping` == `@RequestMapping(method = RequestMethod.PUT)`
     - `@DeleteMapping` == `@RequestMapping(method = RequestMethod.DELETE)`

2. `@ModelAttribute`
   클라이언트가 전달한 HTTP 요청 파라미터를 Java 객체에 자동으로 바인딩(Mapping)해주는 애노테이션. 쉽게 말해, 브라우저에서 보낸 여러 데이터를 서버에서 미리 정의한 객체(DTO/VO)에 한꺼번에 담아주는 역할을 한다.
   - **주요 기능**
     - 요청 파라미터 바인딩: 사용자가 전송한 `name=kim&age=30`과 같은 데이터를 `User` 객체의 `setName("kim")`, `setAge(30)` 메서드를 호출하여 자동으로 채워준다.
     - Model 객체에 자동 추가: 바인딩된 객체를 별도의 코드 없이 자동으로 `Model`에 담아 뷰(JSP, Thymeleaf 등)로 전달한다. 기본적으로 클래스 이름의 첫 글자를 소문자로 바꾼 이름을 키(Key)로 사용한다.
   - **사용 위치에 따른 차이**
     - 메서드 파라미터에 사용할 때
     - 메서드 위에 사용할 때

[^1]: 프로그래밍의 인터페이스 또는 규약. OOP에서 contract는 특정 객체가 수행해야 할 행동의 약속을 정의한 것.
    1. **기술적 의미: Interface** — 문서에서 "Special beans"를 설명하며 'implement framework contracts'라고 표현한 것은 해당 빈들이 Spring 프레임워크가 미리 정의해둔 특정 인터페이스를 구현하고 있다는 뜻. (예: `HandlerMapping` 또는 `ViewResolver`는 모두 프레임워크가 정의한 인터페이스(컨트랙트)이다.)
    2. **역할적 의미: 규약** — `DispatcherServlet`은 구체적으로 어떤 클래스가 동작하는지 몰라도 된다. 단지 "이 인터페이스(컨트랙트)를 따르는 객체라면 내가 시키는 일을 할 수 있겠군"이라고 믿고 일을 맡기는 것. 입력("이런 데이터를 줄게")과 출력("저런 결과를 반환해줘")의 약속(Contract)만 지킨다면 개발자가 직접 만든 커스텀 객체로 대체(replace)하더라도 시스템은 정상 동작한다.
