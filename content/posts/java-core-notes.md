---
title: "Java 핵심 정리: 컴파일러, 불변 타입, 프로세스·스레드, 익명 클래스"
date: 2026-06-13T09:00:00+09:00
lastmod: 2026-06-26T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "JVM", "Concurrency", "Immutability"]
summary: "AOT/JIT 컴파일러의 차이, 불변 타입 사용의 5가지 이점, 프로세스와 스레드의 메모리 공유 구조 및 PC 레지스터의 역할, 익명 클래스 인스턴스 생성 원리를 정리합니다."
---

## 1. Compiler

1. **AOT(Ahead-Of-Time, 사전) 컴파일러**
   - 애플리케이션 실행 전 네이티브 코드로 컴파일해 둠.
2. **JIT(Just-In-Time, 적시) 컴파일러**
   - 빈번하게 실행되는 로직을 네이티브 코드로 바꿔 실행.

## 2. 불변 타입 사용 이점

대표적인 예로 `String`, `BigInteger`, `BigDecimal` 및 `Record`가 있다.

### 2.1 스레드 안정성 (Thread-Safe)

불변 객체는 공유 자원일 때도 멀티스레드 환경에서 안전하다.

- **동기화 처리 불필요**: 여러 스레드가 동시에 객체에 접근하더라도 상태가 변하지 않으므로, `synchronized` 블록이나 락(Lock)을 통한 동기화 처리가 필요 없다.
- **여러 스레드가 공유해도 안전**.
- **데이터 레이스(Data Race)가 발생하지 않음**: 데이터 오염(Data Corruption)이나 레이스 컨디션(Race Condition) 문제가 원천적으로 차단되어 멀티스레드 프로그래밍의 복잡성이 대폭 감소한다.

### 2.2 가독성과 유지보수성 향상

- 객체 상태가 변하지 않음
- 부작용(Side Effect)이 발생하지 않음
- 코드를 예측하기 쉬워짐

### 2.3 캐싱 및 재사용 가능

값이 변하지 않아, 인스턴스를 적극적으로 재사용하거나 캐싱할 수 있다.

- 인스턴스를 안전하게 공유
- 메모리 사용량 감소
- 대표 예시로 String Pool

### 2.4 보안성

- 파라미터 값이 중간에 변하지 않음
- 네트워크 주소나 파일 경로에 안전
- 해킹 및 값 조작을 방지

### 2.5 구조적 안정성

- `Map`의 Key로 사용하기 좋다
- `Set`의 원소로 사용하기 안전
- 해시코드가 변경될 위험이 없음

## 3. 프로세스와 스레드의 메모리 공유 구조

```mermaid
graph TD
    subgraph Process [Process 메모리 영역]
        subgraph Shared [공유 영역]
            Code[Code Segment <br> 실행할 코드 집합]
            Data[Data Segment <br> 전역 변수]
            Heap[Heap Segment <br> 동적 할당 객체]
        end

        subgraph Thread1 [Thread 1]
            Stack1[Stack 1 <br> 지역 변수 / 메서드 호출]
            PC1[PC 레지스터 1 <br> 현재 실행 중인 코드 주소]
        end

        subgraph Thread2 [Thread 2]
            Stack2[Stack 2 <br> 지역 변수 / 메서드 호출]
            PC2[PC 레지스터 2 <br> 현재 실행 중인 코드 주소]
        end
    end

    Code --> Thread1
    Code --> Thread2
```

- 스레드는 코드 집합에서 자신이 현재 읽어야 할 코드의 위치(PC 레지스터)를 가리키며, 명령어를 하나씩 CPU에 전달하여 실행하는 실행 가닥이다.
- 여러 개의 스레드가 존재한다면, 하나의 코드 집합을 여러 요리사(스레드)가 동시에 각자의 진도대로 읽어가며 작업을 수행하는 것이다.
- 프로그램 카운터 레지스터는 작은 메모리 영역으로, 현재 실행 중인 스레드의 '바이트코드 줄 번호 표시기'이다. 바이트코드 인터프리터는 이 카운터의 값을 바꿔 다음에 실행할 바이트코드 명령어를 선택하는 식으로 동작한다. 프로그램의 제어 흐름, 분기, 순환, 점프 등을 표현하는 것이다. 예외 처리나 스레드 복원 같은 모든 기본 기능이 바로 이 표시기를 활용해 이루어진다.

## 4. 익명 클래스 인스턴스 생성식

### 4.1 기본 생성자 호출

```java
SomeClass obj = new SomeClass("hello", 10);
```

여기서 `"hello"`, `10`은 생성자 인수이다. 이 생성자는 아래를 호출한다.

```java
class SomeClass {
    SomeClass(String text, int number) {
        // 초기화 코드
    }
}
```

만약 뒤에 `{...}`가 붙으면:

```java
SomeClass obj = new SomeClass("hello", 10) {
    public void method() {
        System.out.println("익명 클래스 메서드");
    }
};
```

일반 `SomeClass` 객체를 만드는 게 아니라, `SomeClass`를 상속한 이름 없는 하위 클래스를 즉석에서 만들고, 그 객체를 생성하는 것이다. 즉, 컴파일러 관점에서는 아래와 비슷하다.

```java
class SomeClassChild extends SomeClass {
    SomeClassChild(String text, int number) {
        super(text, number);
    }

    public void method() {
        System.out.println("익명 클래스 메서드");
    }
}

SomeClass obj = new SomeClassChild("hello", 10);
```

단, 실제 코드에서는 `SomeClassChild`라는 이름을 만들지 않고 바로 작성하므로 익명 클래스라고 부른다.

### 4.2 언제 쓰이는가?

가장 흔한 용도는 부모 클래스나 인터페이스의 메서드를 즉석에서 구현하거나 오버라이드할 때이다.
예전 Java 코드에서 자주 보이는 예시는 다음과 같다.

```java
button.addActionListener(new ActionListener() {
    @Override
    public void actionPerformed(ActionEvent e) {
        System.out.println("버튼 클릭");
    }
});
```

여기서 핵심은:

```java
new ActionListener() {
    @Override
    public void actionPerformed(ActionEvent e) {
        ...
    }
}
```

`ActionListener`는 인터페이스이므로 원래 직접 객체를 만들 수 없다.

```java
new ActionListener(); // 불가능
```

하지만 익명 클래스를 사용하면 인터페이스의 추상 메서드를 즉석에서 구현하면서 객체를 만들 수 있다.
