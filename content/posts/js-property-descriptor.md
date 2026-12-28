---
title: "JavaScript Property Descriptor(속성 설명자) 정리"
date: 2026-07-02T09:00:00+09:00
draft: false
categories: ["JavaScript"]
tags: ["JavaScript", "Property Descriptor", "Object"]
summary: "객체 속성의 메타데이터를 제어하는 데이터 설명자와 접근자 설명자의 구조, Object.defineProperty 사용법, 객체 리터럴과의 차이점을 정리합니다."
---

- **Property Descriptor(속성 설명자)는 객체의 특정 속성(Property)이 가질 수 있는 세부적인 메타데이터(설정 정보)를 정의하는 객체.**
- JavaScript의 **모든 객체 속성은 단순히 값(Value)만 가지는 것이 아니라, 변경 가능 여부나 열거 가능 여부 등을 제어하는 숨겨진 속성들을 가지고 있다.** 이를 Property Descriptor라고 한다.

## 1. Property Descriptor의 종류

속성 설명자는 크게 두 가지 유형으로 나뉜다. 두 유형 모두 공유하는 **공통 속성**이 있으며, 유형에 따라 **전용 속성**이 다르다. 하나의 속성에 데이터 설명자와 접근자 설명자의 전용 속성을 동시에 지정할 수 없다.

### 공통 속성

- `configurable` (`boolean`) : 이 값이 `true`일 때만 속성의 유형을 변경하거나 속성을 삭제할 수 있다. 기본값은 `false`(직접 객체 리터럴로 생성한 경우는 `true`)
- `enumerable` (`boolean`) : 이 값이 `true`일 때만 `for...in` 루프나 `Object.keys()`등에서 해당 속성이 열거(노출)된다. 기본값은 `false`(직접 객체 리터럴로 생성한 경우는 `true`)

### 데이터 설명자 (Data Descriptor)

값을 지정하는 일반적인 속성에 사용된다.

- `value` (`any`) : 속성에 접근했을 때 반환될 실제 값. 기본값은 `undefined`.
- `writable` (`boolean`) : 이 값이 `true`일 때만 할당 연산자(`=`)를 통해 값을 변경할 수 있다. 기본값은 `false`(직접 객체 리터럴로 생성한 경우는 `true`)

### 접근자 설명자 (Accessor Descriptor)

값 대신 Getter와 Setter 함수를 통해 속성을 제어할 때 사용된다.

- `get` (`function`) : 속성에 접근할 때 호출되는 함수. 반환값이 속성의 값이 된다. 기본값은 `undefined`
- `set` (`function`) : 속성에 값을 할당할 때 호출되는 함수. 할당하려는 값이 인자로 전달된다. 기본값은 `undefined`
- 접근자 설명자가 없다면, JavaScript 엔진은 해당 속성을 일반적인 데이터 속성(Data Property)으로 취급한다. 이 경우 내부적으로 함수가 호출되는 과정 없이, 메모리 상의 객체 공간에 값을 직접 저장하고 직접 꺼내오는 방식으로 단순하게 동작한다.

#### 접근자 설명자 없는 경우와 비교

일반 속성(데이터 설명자)과 접근자 속성의 근본적인 차이는 엔진이 메모리에 접근할 때 "값에 바로 다이렉트로 가느냐", 아니면 "중간에 함수라는 톨게이트를 거치느냐"의 차이.

- 접근자 없음 (일반 데이터 속성) : `주소록[이름] = 값` -> 단순히 메모리에 기록하고 읽음.
- 접근자 있음 (Getter/Setter) : `주소록[이름] = 값` -> 내부적으로 정의된 함수(`set(값)`)가 실행되어 함수 내부에 작성된 코드가 작동함.

## 2. 관련 주요 메서드

Property Descriptor를 조회하거나 정의할 때는 `Object` 클래스의 정적 메서드를 사용한다.

- `Object.defineProperty(obj, prop, descriptor)` : 특정 객체에 새로운 속성을 정의하거나 수정하면서 설명자를 설정한다.
- `Object.defineProperties(obj, props)` : 여러 개의 속성 설명자를 한 번에 정의한다.
- `Object.getOwnPropertyDescriptor(obj, prop)` : 특정 객체의 지정된 속성에 대한 속성 설명자를 조회한다.

## 3. 코드 예시

### 데이터 설명자 사용 예시

```js
const user = {};

// Object.defineProperty를 통해 속성 정의
Object.defineProperty(user, 'name', {
  value: 'Lee',
  writable: false,      // 값 변경 불가
  enumerable: false,    // 열거 불가
  configurable: false   // 삭제 및 재정의 불가
});

// 1. writable 검증
user.name = 'Kim';
console.log(user.name); // 'Lee' (엄격 모드인 'use strict'에서는 에러 발생)

// 2. enumerable 검증
console.log(Object.keys(user)); // [] (name 속성이 출력되지 않음)

// 3. configurable 검증
delete user.name;
console.log(user.name); // 'Lee' (삭제되지 않음)
```

### 접근자 설명자 사용 예시

```js
const person = {
  firstName: 'Gildong',
  lastName: 'Hong'
};

Object.defineProperty(person, 'fullName', {
  get() {
    return `${this.firstName} ${this.lastName}`;
  },
  set(value) {
    const parts = value.split(' ');
    this.firstName = parts[0] || '';
    this.lastName = parts[1] || '';
  },
  enumerable: true,
  configurable: true
});

console.log(person.fullName); // 'Gildong Hong'
person.fullName = 'Cheolsu Kim';
console.log(person.firstName); // 'Cheolsu'
```

## 4. 객체 리터럴과의 차이점

`const obj = { a : 1 };`과 같이 객체 리터럴로 속성을 생성하면 `writable`, `enumerable`, `configurable`은 모두 자동으로 `true`로 설정된다.
반면, `Object.defineProperty()`를 사용하여 명시하지 않은 속성들은 기본적으로 `false` 또는 `undefined`로 설정되므로 주의가 필요하다.
