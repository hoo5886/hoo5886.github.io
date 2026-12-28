---
title: "ECMAScript 변경점 정리 (ES13 이후: ES2023 ~ ES2025)"
date: 2026-06-21T09:00:00+09:00
lastmod: 2026-06-24T09:00:00+09:00
draft: false
categories: ["JavaScript"]
tags: ["JavaScript", "ECMAScript", "ES2023", "ES2024", "ES2025"]
summary: "ES2023(ES14), ES2024(ES15), ES2025(ES16)에 추가된 주요 ECMAScript 문법과 표준 API 변경 사항을 예제 코드와 함께 정리합니다."
---

## ECMAScript 2023 (ES14)

### 1. 배열 후방 검색 메서드 추가

배열의 끝에서부터 요소를 검색하는 메서드가 도입되었습니다.

- `Array.prototype.findLast()`: 조건을 만족하는 마지막 요소를 반환합니다.
- `Array.prototype.findLastIndex()`: 조건을 만족하는 마지막 요소의 인덱스를 반환합니다.

```js
const numbers = [5, 12, 8, 130, 44];

const lastLarge = numbers.findLast(num => num > 10); // 44
const lastLargeIndex = numbers.findLastIndex(num => num > 10); // 4
```

### 2. 원본을 변경하지 않는 배열 메서드 (Change Array by Copy)

기존 배열을 직접 수정(Mutation)하지 않고, 복사본을 생성하여 새로운 배열을 반환하는 메서드들이 추가되었습니다.

- `toReversed()`: 역순으로 정렬된 새 배열 반환
- `toSorted()`: 정렬된 새 배열 반환
- `toSpliced()`: 요소를 변경/삭제/추가한 새 배열 반환
- `with(index, value)`: 특정 인덱스의 값을 변경한 새 배열 반환

```js
const original = [3, 1, 4, 2];

const sorted = original.toSorted();   // [1, 2, 3, 4]
const reversed = original.toReversed(); // [2, 4, 1, 3]
const spliced = original.toSpliced(1, 2, 9); // [3, 9, 2] (인덱스 1부터 2개 삭제 후 9 삽입)
const updated = original.with(2, 10);  // [3, 1, 10, 2] (인덱스 2를 10으로 변경)

console.log(original); // [3, 1, 4, 2] (원본 유지)
```

### 3. WeakMap Key로 Symbol 사용 가능

기존에는 `WeakMap`의 키로 객체(Object)만 사용할 수 있었으나, 유일성을 보장하는 `Symbol`도 키로 사용할 수 있도록 확장되었습니다.

### 4. Hashbang Comment 지원

스크립트 최상단에 `#!/usr/bin/env node`와 같은 해시뱅(Hashbang) 문법을 공식적으로 지원하여, CLI 환경에서 자바스크립트 파일을 직접 실행할 때 발생하던 구문 오류를 방지합니다.

```js
#!/usr/bin/env node
console.log("Hello World");
```

## ECMAScript 2024 (ES15)

### 1. 동기 이터러블 그룹화 (Array/Iterable Grouping)

배열이나 이터러블의 요소를 특정 기준에 따라 그룹화하는 정적 메서드가 추가되었습니다.

- `Object.groupBy()`: 결과를 일반 객체로 반환합니다.
- `Map.groupBy()`: 결과를 `Map` 객체로 반환합니다.

```js
const inventory = [
  { name: "apple", type: "fruit" },
  { name: "banana", type: "fruit" },
  { name: "carrot", type: "vegetable" }
];

// 객체로 그룹화
const resultObject = Object.groupBy(inventory, item => item.type);
/*
{
  fruit: [{ name: "apple", ... }, { name: "banana", ... }],
  vegetable: [{ name: "carrot", ... }]
}
*/
```

### 2. `Promise.withResolvers()`

`Promise` 인스턴스와 함께 이를 외부에서 해결(resolve)하거나 거부(reject)할 수 있는 컨트롤 함수들을 한 번에 반환하는 메서드입니다. 기존에 바깥 스코프에 변수를 선언하고 할당하던 보일러플레이트 코드를 줄여줍니다.

```js
const { promise, resolve, reject } = Promise.withResolvers();

// 외부 영역이나 이벤트 리스너 등에서 호출 가능
setTimeout(() => resolve("성공"), 1000);

promise.then(console.log); // 1초 후 "성공" 출력
```

### 3. 정규 표현식 v 플래그 (Unicode Sets)

기존 `u` 플래그의 확장판으로, 유니코드 문자 집합 간의 교집합, 차집합 등을 처리할 수 있는 집합 연산 문법을 지원하여 문자열 매칭의 정확성을 높였습니다.

```js
// [A-Z]에서 [C]를 제외한 문자 매칭 (차집합)
const regex = /[A-Z--[C]]/v;
console.log(regex.test("B")); // true
console.log(regex.test("C")); // false
```

### 4. Well-formed 유니코드 문자열 검증

자바스크립트 문자열이 유효한 UTF-16 서로게이트 쌍(Surrogate pair)을 이루고 있는지 검증하고 수정하는 메서드가 추가되었습니다.

- `String.prototype.isWellFormed()`
- `String.prototype.toWellFormed()`

### 5. ArrayBuffer 크기 조절 및 전송

생성 이후에 크기를 동적으로 변경할 수 있는 `Resizable ArrayBuffer` 기능과 소유권을 다른 컨텍스트로 이전할 수 있는 전송(Transfer) 기능이 추가되었습니다.

## ECMAScript 2025 (ES16)

### 1. 이터레이터 헬퍼 (Iterator Helpers)

`Map`이나 `Set` 등의 이터레이터 객체에 배열처럼 지연 평가(Lazy Evaluation) 방식으로 동작하는 내장 메서드가 대거 추가되었습니다.

- `map()`, `filter()`, `take()`, `drop()`, `flatMap()`, `reduce()`, `toArray()` 등

```js
function* naturalNumbers() {
  let i = 1;
  while (true) yield i++;
}

// 1부터 시작하는 무한 시퀀스에서 짝수만 필터링 후 3개만 추출
const evenIterator = naturalNumbers()
  .filter(n => n % 2 === 0)
  .take(3);

console.log(evenIterator.toArray()); // [2, 4, 6]
```

### 2. 내장 `Set` 메서드 확장

집합 연산을 보다 직관적으로 수행할 수 있도록 `Set` 프로토타입에 수학적 집합 메서드가 추가되었습니다.

- `isSubsetOf()`, `isSupersetOf()`, `isDisjointFrom()`
- `union()`, `intersection()`, `difference()`, `symmetricDifference()`

```js
const setA = new Set([1, 2, 3]);
const setB = new Set([3, 4, 5]);

const union = setA.union(setB);                 // Set(5) {1, 2, 3, 4, 5}
const intersection = setA.intersection(setB);   // Set(1) {3}
const difference = setA.difference(setB);       // Set(2) {1, 2}
const isSubset = setA.isSubsetOf(setB);         // false
```

### 3. Import Attributes (가져오기 특성)

모듈을 가져올 때 런타임에 해당 모듈의 타입을 명시하고 검증하는 문법이 표준화되었습니다. 주로 JSON 모듈을 안전하게 동적/정적 임포트할 때 사용됩니다.

```js
import data from "./data.json" with { type: "json" };
```

```js
import config from "./config.json" with { type: "json" };
console.log(config.version);
```

### 4. `RegExp.escape()`

정규 표현식 리터럴 내에서 특수 기호로 인식되는 문자들을 안전하게 이스케이프 처리해 주는 정적 메서드가 추가되어 주입 공격(Injection)을 방지합니다.

```js
const userInput = "file.txt"; // '.'은 정규표현식에서 모든 문자를 의미함
const escaped = RegExp.escape(userInput); // "file\\.txt"

const regex = new RegExp(escaped);
```

### 5. `Promise.try()`

동기 함수 또는 비동기 함수를 래핑하여, 동기적 예외와 비동기적 거부(rejection)를 모두 동일한 `.catch()` 체인 내에서 처리할 수 있도록 돕는 메서드입니다.

```js
const syncThrows = () => { throw new Error("동기 에러 발생"); };

Promise.try(syncThrows)
  .catch(err => console.error(err.message)); // "동기 에러 발생" 캐치 가능
```

### 6. `Float16Array` 및 관련 DataView 지원

반정밀도(16비트) 부동소수점 데이터를 다루기 위한 `Float16Array` 형식화 배열과 `DataView.prototype.getFloat16()`, `setFloat16()` 메서드가 추가되어 저용량 그래픽이나 머신러닝 데이터 처리에 유리해졌습니다.
