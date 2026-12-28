---
title: "JavaScript 클래스 초기화 방식과 내부 동작 원리"
date: 2026-06-23T09:00:00+09:00
draft: false
categories: ["JavaScript"]
tags: ["JavaScript", "Class", "OOP"]
summary: "new 연산자와 constructor를 통한 JavaScript 클래스 초기화 과정, 내부 동작 순서, 상속 시 super() 호출 규칙을 설명합니다."
---

## 1. 기본적인 클래스 초기화 방식

- 클래스를 정의할 때 `constructor` 메서드를 작성하고, 외부에서 사용할 때는 `new 클래스명(인수)` 형식으로 호출
- `new` 연산자는 새로운 객체(인스턴스)를 생성하고 `constructor`를 실행

```js
class User {
    // 1. 생성자 메서드: 초기화 로직을 담당
    constructor(name, age) {
        this.name = name; // 인스턴스 프로퍼티 설정
        this.age = age;
    }

    sayHello() {
        console.log(`안녕하세요, ${this.name}입니다.`);
    }
}

// 2. new 연산자를 통한 클래스 초기화 (인스턴스 생성)
const user1 = new User("홍길동", 30);

console.log(user1.name); // 출력: 홍길동
user1.sayHello();        // 출력: 안녕하세요, 홍길동입니다.
```

## 2. 초기화 과정에서의 브라우저 내부 동작 순서

- `new User("홍길동", 30)` 코드가 실행될 때 내부적으로는 다음과 같은 순서로 처리가 진행된다.

```mermaid
graph TD
    A[new 연산자 호출] --> B[빈 객체 생성]
    B --> C[this가 생성된 빈 객체를 가리키도록 바인딩]
    C --> D[constructor 함수 내부 코드 실행 및 프로퍼티 할당]
    D --> E[생성된 객체 this를 자동으로 반환]
```

1. **새로운 빈 객체 생성** : `new` 연산자가 메모리에 새로운 빈 객체 `{}`를 만든다.
2. **`this` 바인딩** : `constructor` 내부의 `this`가 방금 생성된 빈 객체를 가리키도록 설정된다.
3. **프로퍼티 할당**: `constructor` 내부 코드가 실행되면서 `this.name`, `this.age`에 매개 변수로 전달된 값이 할당된다.
4. **객체 반환**: `constructor` 실행이 종료되면 값이 할당된 `this` 객체가 자동으로 반환되어 변수(`user1`)에 할당된다.

## 3. 상속(Inheritance) 관계에서의 초기화 : `super()`

- 다른 클래스를 상속받은 자식 클래스(Subclass)를 초기화할 때는 반드시 `this`를 사용하기 전에 `super()`를 호출해야 한다. `super()`는 부모 클래스의 생성자를 실행하는 역할을 한다.

```js
class Animal {
    constructor(name) {
        this.name = name;
    }
}

class Dog extends Animal {
    constructor(name, breed) {
        // 명시적으로 부모 클래스의 constructor를 먼저 호출해야 함
        super(name);
        this.breed = breed; // 그 이후에 자식 클래스 고유 프로퍼티 설정 가능
    }
}

const myDog = new Dog("바둑이", "진돗개");
console.log(myDog.name);  // 출력: 바둑이 (부모로부터 상속)
console.log(myDog.breed); // 출력: 진돗개
```

**주의**: 자식 클래스의 `constructor` 안에서 `super()`를 호출하기 전에 `this`에 접근하면 `ReferenceError`가 발생.

## 4. 생성자(`constructor`)가 없는 경우

클래스 내부에 `constructor`를 명시적으로 작성하지 않으면, 자바스크립트 엔진이 자동으로 비어있는 생성자를 생성하여 처리.

```js
class DefaultClass {}

// 아래와 같이 내부적으로 자동 처리됨
// class DefaultClass {
//     constructor() {}
// }

const instance = new DefaultClass(); // 에러 없이 정상 초기화됨
```
