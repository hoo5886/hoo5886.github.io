---
title: "매개변수화(Parameterization)의 개념과 재사용성"
date: 2026-07-14T09:00:00+09:00
draft: false
categories: ["Software Engineering"]
tags: ["Parameterization", "Software Engineering", "Java", "Clean Code"]
summary: "하드코딩된 값을 매개변수로 분리하여 코드 재사용성을 높이는 매개변수화(Parameterization)의 원리를 Java 예제로 설명합니다."
---

매개변수화(Parameterization)를 한다는 건 쉽게 말해 "코드 내부에 고정되어 있던 특정 값(상수나 텍스트)을 외부에서 입력받을 수 있는 변수(매개변수, Parameter)로 바꾸어 놓는 것"을 의미한다. 이것이 재사용성을 극대화하는 핵심 원리다.

## 1. 매개변수화가 없는 코드 (1회성 하드코딩)

```java
public void calculateTotal() {
    // 특정 파일 경로가 코드 내부에 박혀 있음 (Hard-coded)
    File logFile = new File("/logs/customerA_202607.log");

    // 이 파일만을 위한 계산 로직...
    System.out.println("총액: " + total);
}
```

- 한계: 이 코드는 오직 `customerA_202607.log` 파일 하나만을 위해서 동작.
- 다음 날 "B 고객의 8월 로그를 계산해줘"라는 요구사항이 들어오면, 이 코드를 그대로 쓸 수 없다. 코드를 복사해서 파일 경로 부분을 직접 `customerB_202608.log`로 수정해야 한다. 즉 1회성 코드가 된다.

## 2. 매개변수화가 적용된 코드 (재사용 가능한 모듈)

```java
// 파일 경로(filePath)를 '매개변수(Parameter)'로 입력받도록 설계
public void calculateTotal(String filePath) {
    File logFile = new File(filePath); // 매개변수로 전달받은 값을 사용

    // 계산 로직...
    System.out.println("총액: " + total);
}
```

이제 이 코드는 스스로 움직이는 하나의 범용적인 도구(모듈)가 되었다. 호출하는 쪽에서 입력값만 다르게 넣어주면 어떤 파일이든 처리할 수 있다.
- `calculateTotal("/logs/customerA_202607.log");` -> A 고객 로그 처리
- `calculateTotal("/logs/customerB_202608.log");` -> B 고객 로그 처리
- `calculateTotal("/logs/any_other_user.log");` -> 그 외 어떤 고객이든 처리 가능

매개변수화는 특정 상황에만 맞물려 있던 톱니바퀴(코드)를 분리하여, 어떤 상황의 부품과도 조립할 수 있게 구멍(인터페이스)을 뚫어주는 작업이다. 그렇기 때문에 1회성 코드가 아닌 영구적으로 재사용 가능한 도구가 되는 것.
