---
title: "UML Class Diagram 관계 정리"
date: 2026-05-29T09:00:00+09:00
lastmod: 2026-06-21T09:00:00+09:00
draft: false
categories: ["Software Engineering"]
tags: ["UML", "Class Diagram", "Software Engineering", "Java", "OOP"]
summary: "UML 클래스 다이어그램의 6가지 관계(Association, Inheritance, Realization, Dependency, Aggregation, Composition)를 Java 코드와 함께 비교 정리합니다."
---

![UML Class Diagram](class-diagram.png)

## 1. Association

```java
class Student {
    private Teacher teacher;

    public Student(Teacher teacher) {
        this.teacher = teacher;
    }
}

class Teacher {
}
```

`Student --> Teacher` : 학생은 선생님을 갖는다.

## 2. Inheritance

```java
class Animal {
    public void breathe() {
        System.out.println("숨을 쉰다");
    }
}

class Dog extends Animal {
    public void bark() {
        System.out.println("멍멍");
    }
}
```

`Dog ─────▷ Animal` : 자식 클래스가 부모 클래스를 상속한다.

## 3. Realization

```java
interface Flyable {
    void fly();
}

class Bird implements Flyable {
    @Override
    public void fly() {
        System.out.println("새가 난다");
    }
}
```

`Bird - - -▷ Flyable` : 클래스가 인터페이스를 **구현**하는 관계입니다.

## 4. Dependency

```java
class OrderService {

    public void createOrder(PaymentGateway paymentGateway) {
        paymentGateway.pay();
    }
}

class PaymentGateway {
    public void pay() {
        System.out.println("결제 처리");
    }
}
```

`OrderService - - -> PaymentGateway` : 한 클래스가 다른 클래스를 **잠깐 사용하는 관계**

## 5. Aggregation

```java
class Team {
    private List<Player> players;

    public Team(List<Player> players) {
        this.players = players;
    }
}

class Player {
    private String name;

    public Player(String name) {
        this.name = name;
    }
}
```

`Team ◇──── Player` : 전체-부분 관계이지만, **부분 객체가 전체 객체 없이도 독립적으로 존재할 수 있는 관계**.

## 6. Composition

```java
class House {
    private Room room;

    public House() {
        this.room = new Room();
    }
}

class Room {
}
```

`House ◆──── Room` : 전체-부분 관계이고, **부분 객체의 생명주기가 전체 객체에 종속되는 강한 관계**입니다.

## 요약표

| UML 관계 | Java 예시 | 의미 | 강도 |
| --- | --- | --- | --- |
| Association | 필드로 참조 | 알고 있다 / 가진다 | 보통 |
| Inheritance | `extends` | 상속한다 | 강함 |
| Realization | `implements` | 인터페이스를 구현한다 | 강함 |
| Dependency | 파라미터, 지역변수로 사용 | 잠깐 사용한다 | 약함 |
| Aggregation | 외부에서 받은 객체를 포함 | 전체-부분, 독립 생존 가능 | 중간 |
| Composition | 내부에서 직접 생성하여 포함 | 전체-부분, 생명주기 종속 | 매우 강함 |
