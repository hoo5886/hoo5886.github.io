---
title: "JavaScript 프로토타입(Prototype)과 프로토타입 체인 이해하기"
date: 2026-06-21T09:00:00+09:00
draft: false
categories: ["JavaScript"]
tags: ["JavaScript", "Prototype", "OOP"]
summary: "JavaScript의 프로토타입 개념과 메모리 절약 원리, 프로토타입 체인 탐색 순서, class 문법과의 관계를 정리합니다."
---

JS에서 프로토타입은 객체들이 특정 메서드나 속성을 서로 공유하고 상속받기 위해 사용하는 비밀 연결 통로(유전자 지도)이다.
JS는 Java나 C++ 같은 전통적인 클래스 기반 언어와 달리, 프로토타입 기반의 객체 지향 언어이다. JS 안에서 쓰이는 `class` 문법도 내부적으로는 이 프로토타입을 사용하기 편하게 포장한 것에 불과.

## 1. 프로토타입이 왜 필요한가?

메모리 절약 때문이다. 만약 프로토타입 없이 똑같은 함수를 가진 객체를 100개 만든다면, 컴퓨터 메모리에 똑같은 함수 100개가 각각 저장되어 메모리가 낭비된다.

```js
// ❌ 나쁜 예: 메모리 낭비
function User(name) {
    this.name = name;
    this.sayHello = function() { return `안녕, ${this.name}`; }; // 객체를 만들 때마다 함수가 새로 생성됨
}
```

이 문제를 해결하기 위해, JS는 '공용 공간'에 함수를 딱 하나만 만들어두고 모든 객체가 나눠 쓰도록 설계했다. 이 공용 공간이 바로 프로토타입이다.

```js
// 좋은 예: 프로토타입을 이용한 메모리 절약
function User(name) {
    this.name = name;
}

// 공용 유전자(프로토타입) 공간에 함수를 등록
User.prototype.sayHello = function() { return `안녕, ${this.name}`; };

const user1 = new User('철수');
const user2 = new User('영희');

// 두 객체는 같은 하나의 함수를 공유합니다.
console.log(user1.sayHello === user2.sayHello); // true
```

## 2. 프로토타입 체인 (추적 시스템)

웹 브라우저에서 `user1.sayHello()`를 실행하면, 브라우저는 다음과 같은 순서로 함수를 찾기 위해 부모 유전자를 거슬러 올라간다. 이 과정을 **프로토타입 체인**이라고 한다.

1. `user1` 객체 내부에 직접 `sayHello`라는 함수가 있는지 확인한다. -> 없음.
2. `user1`을 만든 부모인 `User.prototype` 공간에 가서 찾아본다. -> 발견. 실행.
3. 만약 거기도 없다면, 최상위 부모인 `Object.prototype`까지 올라가서 찾고, 끝내 없다면 `undefined`를 반환한다.

배열을 만들었을 때 우리가 직접 정의하지 않은 `.map()`, `.filter()`, `.push()` 같은 메서드를 바로 쓸 수 있는 이유도 JS가 기본적으로 내장된 `Array.prototype` 유전자에 이 함수들을 미리 다 등록해두었기 때문이다.

## 3. `class` 문법과의 관계

`class` 문법은 이 프로토타입을 개발자들이 쓰기 편하게 가려놓은 Syntax Sugar일 뿐이다.

```js
// 현대적인 class 문법
class User {
    constructor(name) { this.name = name; }
    sayHello() { return `안녕, ${this.name}`; }
}
```

위 코드를 작성하면, 브라우저 내부 엔진은 실제로 변수 `name`은 인스턴스에 넣고, `sayHello` 함수는 자동으로 `User.prototype`에 등록해준다. 결국 똑같이 동작하는 것이다.
