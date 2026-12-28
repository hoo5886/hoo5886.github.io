---
title: "Single Sign-On (SSO) 아키텍처"
date: 2026-04-27T09:00:00+09:00
draft: false
categories: ["Web & Network"]
tags: ["SSO", "IdP", "Authentication", "SAML", "OIDC", "Web"]
summary: "SSO(Single Sign-On) 시스템 아키텍처, IdP(Identity Provider)의 역할, 인증 시퀀스 및 전체 프로세스 흐름을 정리합니다."
---

## 1. System Architecture

```mermaid
flowchart LR
    User[사용자 / Browser]

    subgraph SP[Service Provider 영역]
        App1[업무 시스템 A]
        App2[업무 시스템 B]
        App3[업무 시스템 C]
        SSOAgent[SSO Agent / Auth Middleware]
    end

    subgraph IdP[Identity Provider 영역]
        Login[Login Page]
        AuthServer[Authentication Server]
        UserStore[(User Directory<br/>LDAP / AD / DB)]
        MFA[MFA / 2FA]
        TokenIssuer[Token Issuer]
    end

    User -->|Step 1: 서비스 접속| App1
    App1 -->|Step 2: 인증 여부 확인| SSOAgent
    SSOAgent -->|Step 3: 미인증 시 Redirect| Login

    Login -->|Step 4: 사용자 인증 요청| AuthServer
    AuthServer -->|Step 5: 계정 정보 조회| UserStore
    UserStore -->|Step 6: 사용자 정보 반환| AuthServer

    AuthServer -->|Step 7: 추가 인증 필요 시| MFA
    MFA -->|Step 8: 인증 결과 반환| AuthServer

    AuthServer -->|Step 9: 인증 성공| TokenIssuer
    TokenIssuer -->|Step 10: SAML Assertion / ID Token 발급| SSOAgent

    SSOAgent -->|Step 11: 토큰 검증 및 세션 생성| App1
    App1 -->|Step 12: 서비스 접근 허용| User

    User -->|Step 13: 다른 서비스 접속| App2
    App2 -->|Step 14: 기존 SSO 세션 확인| SSOAgent
    SSOAgent -->|Step 15: 추가 로그인 없이 접근 허용| App2

    User -->|Step 16: 다른 서비스 접속| App3
    App3 -->|Step 17: 기존 SSO 세션 확인| SSOAgent
    SSOAgent -->|Step 18: 추가 로그인 없이 접근 허용| App3
```

### IdP(Identity Provider)
- centralized Auth server that creates, maintains mng dgt id for users, pc, devices acting as a passport authority to verify cred. and authorize access to app.
- A service that stores & manages digital identities (users, devices), facilitating auth for SSO to secure app.
- **사용자가 IdP에 로그인 > IdP는 사용자 인증 데이터 생성 > 각 서비스 시스템에 증명정보를 전송.**
  - **e.g. 사용자 로그인 요청 > IdP > LDAP/Active Directory/DB에서 사용자 확인 > SAML Assertion | OIDC 토큰 발급 > Jira/GitLab/Polarion 등 로그인 허용.**

### 대표적인 IdP 제품

| IdP 예시 | 설명 |
| :---: | :---: |
| Microsoft Entra ID | 구 Azure Active Directory |
| Okta | Cloud-based IdP |
| Keycloak | opensource IdP |
| Google Workspace | Google 계정 기반 IdP |
| Ping Identity | 기업용 IdP 솔루션 |
| Active Directory Federation Services | MS AD 기반 Federation 서비스 |

### IdP의 역할

| 역할 | 설명 |
| --- | --- |
| 사용자 인증 | ID/PW, MFA, 인증서 등으로 사용자 확인 |
| 사용자 정보 조회 | LDAP, AD, DB 등에서 사용자 계정 정보 확인 |
| 토큰 발급 | SAML, Assertion, ID, Token, Access Token 발급 |
| 세션 관리 | 사용자가 이미 로그인했는지 확인 |
| 정책 적용 | MFA, IP 제한, 조건부 접근 정책 적용 |
| 로그아웃 처리 | Single Logout 지원 가능 |

각 업무 시스템이 직접 사용자 비밀번호를 검증하지 않고, **IdP가 중앙에서 인증을 담당**하고 각 서비스는 **IdP가 발급한 토큰 또는 Assertion을 신뢰**하는 구조입니다.

```mermaid
sequenceDiagram
    autonumber
    actor User as 사용자 (Browser/Client)
    participant SP as 서비스 제공자 (SP / RP)
    participant IdP as 자격 증명 제공자 (IdP / AS)

    User->>SP: 서비스 접근 요청 (미인증 상태)
    SP->>User: 인증 요구 및 리다이렉트 (IdP로 이동)
    User->>IdP: 로그인 페이지 접근 및 자격 증명(ID/PW 등) 제공
    IdP->>IdP: 자격 증명 유효성 검증
    IdP-->>User: 인증 토큰 또는 Assertion 발급 및 리다이렉트
    User->>SP: 발급받은 인증 토큰/Assertion 전달
    SP->>SP: 토큰/Assertion 서명 및 유효성 검증
    SP-->>User: 서비스 접근 허용 및 로컬 세션 생성
```

## 2. Process Diagram

```mermaid
flowchart LR
    Start(["시작: 사용자 서비스 접근"]) --> CheckSession{"SP 로컬 세션<br/>존재 여부"}

    CheckSession -- "존재함 (인증 완료)" --> GrantAccess["서비스 접근 허용"]
    CheckSession -- "존재하지 않음 (미인증)" --> RedirectIdP["IdP로 인증 요청 리다이렉트"]

    RedirectIdP --> InputCredentials["IdP 로그인 페이지 표시<br/>및 자격 증명 입력"]
    InputCredentials --> ValidateIdP{"IdP 자격 증명<br/>유효성 검증"}

    ValidateIdP -- "실패" --> DenyAccess(["인증 실패 및 접근 거부"])
    ValidateIdP -- "성공" --> IssueToken["인증 토큰(Assertion/JWT) 발급"]

    IssueToken --> RedirectSP["토큰과 함께 SP로 리다이렉트"]
    RedirectSP --> ReceiveToken["SP: 토큰 수신"]
    ReceiveToken --> ValidateToken{"SP 토큰 서명 및<br/>유효성 검증"}

    ValidateToken -- "실패 (만료, 위조 등)" --> DenyAccess
    ValidateToken -- "성공" --> CreateSession["SP 로컬 세션 생성"]

    CreateSession --> GrantAccess
    GrantAccess --> End(["종료"])
```

![SSO process](sso-archi.webp)

참고: [Single Sign-On (SSO) - Medium](https://medium.com/@corrado.facchini/single-sign-on-sso-46ea458aec30)

1. **It allows users to perform a single auth valid for multi-sys or IT rsc.**
2. **It solved the big prob. many, independent SWs need auth for access respectively but the SSO manages the entire credentials of Users.**
   - **simplf. def mngt of accs to the vari. services**: unif. passwd mng & imprv omnichannels
   - **simplf. def and mng of secu policy**: access to restrict and resv area, imprv mngt of groups and user catego, centralize acceptance and compliance w/ corp. policies
   - **imprv user exp.**: hv a single acs panel for all app used, hv a single login exp across all ent. sys, prov greater sense of secu.

## 3. 구성

```mermaid
flowchart TB
    Browser[사용자 브라우저]

    subgraph Applications[업무 애플리케이션 / Service Providers]
        Portal[사내 포털]
        Jira[Jira]
        GitLab[GitLab]
        Polarion[Polarion]
    end

    subgraph SSO[SSO / Identity Provider]
        IdP[Identity Provider<br/>Azure AD / Okta / Keycloak]
        LoginPage[Login UI]
        Auth[Authentication Service]
        Policy[Access Policy / MFA Policy]
        Token[Token Service]
    end

    subgraph Directory[사용자 저장소]
        AD[(Active Directory)]
        LDAP[(LDAP)]
        DB[(User DB)]
    end

    Browser --> Portal
    Browser --> Jira
    Browser --> GitLab
    Browser --> Polarion

    Portal -->|SAML / OIDC 인증 요청| IdP
    Jira -->|SAML / OIDC 인증 요청| IdP
    GitLab -->|SAML / OIDC 인증 요청| IdP
    Polarion -->|SAML / OIDC 인증 요청| IdP

    IdP --> LoginPage
    LoginPage --> Auth
    Auth --> Directory
    Directory --> Auth
    Auth --> Policy
    Policy --> Token
    Token -->|SAML Assertion / ID Token / Access Token| Portal
    Token -->|SAML Assertion / ID Token / Access Token| Jira
    Token -->|SAML Assertion / ID Token / Access Token| GitLab
    Token -->|SAML Assertion / ID Token / Access Token| Polarion
```
