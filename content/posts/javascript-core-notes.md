---
title: "JavaScript 핵심 개념 및 DOM·비동기 API 정리"
date: 2026-06-04T09:00:00+09:00
lastmod: 2026-06-29T09:00:00+09:00
draft: false
categories: ["JavaScript"]
tags: ["JavaScript", "DOM", "Async", "Event Loop", "Web API"]
summary: "XMLHttpRequest와 fetch, 이벤트 루프 실행 순서, DOM 탐색·변경·감시 API(closest, createTreeWalker, MutationObserver 등)를 정리한 핵심 노트입니다."
---

## 1. `XMLHttpRequest`

JavaScript에서 서버와 HTTP 통신을 하기 위해 사용하는 브라우저 내장 객체.
쉽게 말하면, 웹 페이지를 새로고침하지 않고도 서버에 요청을 보내고 응답을 받을 수 있게 해주는 기능.

```javascript
const xhr = new XMLHttpRequest();

xhr.open("GET", "/api/comments", true);

xhr.onload = function () {
  if (xhr.status === 200) {
    console.log(xhr.responseText);
  }
};

xhr.send();
```

위 코드는 `/api/comments` 주소로 `GET` 요청을 보내고, 서버 응답을 받아 출력.

### 1.1 필요한 이유

전통적인 웹 페이지에서는 서버에서 데이터를 다시 받으면 페이지 전체를 새로고침해야 했다. 하지만 `XMLHttpRequest`를 사용하면 다음처럼 동작할 수 있다.

```mermaid
sequenceDiagram
participant Browser as 브라우저 JS
participant Server as 서버

Browser->>Server: HTTP 요청 전송
Server-->>Browser: 데이터 응답
Browser->>Browser: 화면 일부만 갱신
```

예를 들어 댓글 목록, 좋아요 수, 검색 결과, 자동완성 데이터 등을 페이지 새로고침 없이 가져올 수 있다.

### 1.2 이름에 XML이 들어가는 이유

`XMLHttpRequest`라는 이름 때문에 XML만 다루는 객체처럼 보이지만, 그렇지 않다. 현재는 다음 데이터를 모두 받을 수 있다. 하지만 요즘은 대부분 JSON 응답을 받는 데 사용한다.

| 데이터 형식 | 가능 여부 |
| --- | --- |
| XML | 가능 |
| JSON | 가능 |
| HTML | 가능 |
| Text | 가능 |
| Blob/File | 가능 |

```javascript
xhr.onload = function () {
  const data = JSON.parse(xhr.responseText);
  console.log(data);
};
```

#### 핵심 메서드

| 메서드 / 속성 | 의미 |
| --- | --- |
| `new XMLHttpRequest()` | 요청 객체 생성 |
| `open(method, url, async)` | 요청 방식과 URL 설정 |
| `setRequestHeader()` | HTTP 헤더 설정 |
| `send()` | 실제 요청 전송 |
| `onload` | 응답을 정상적으로 받은 후 실행 |
| `onerror` | 네트워크 오류 발생 시 실행 |
| `status` | HTTP 상태 코드 |
| `responseText` | 서버 응답 문자열 |

### 1.3 jQuery `$.get()`, `$.post()`와의 관계

jQuery `$.get()`, `$.post()`는 내부적으로 과거에는 주로 `XMLHttpRequest`를 감싸서 사용했다.
즉,

```javascript
$.get("/api/comments", function(data) {
  console.log(data);
});
```

위 코드는,

```javascript
const xhr = new XMLHttpRequest();

xhr.open("GET", "/api/comments", true);

xhr.onload = function () {
  if (xhr.status === 200) {
    console.log(xhr.responseText);
  }
};

xhr.send();
```

개념적으로 위 코드와 같다.

정리하면, `XMLHttpRequest`는 브라우저의 원본 HTTP 요청 기능이며, `jQuery.get()`은 그것을 더 쉽게 쓰도록 감싼 유틸리티 함수이다.

### 1.4 요즘은 fetch를 더 많이 사용함

현대 JavaScript에서는 `XMLHttpRequest`보다 `fetch()`를 더 자주 사용한다.

```js
fetch("/api/comments")
  .then(response => response.json())
  .then(data => {
    console.log(data);
  });
```

또는 `async/await` 방식으로

```js
async function loadComments() {
  const response = await fetch("/api/comments");
  const data = await response.json();

  console.log(data);
}
```

`fetch()`가 더 간결하고 Promise 기반이라 현대적인 코드에 적합하다.

## 2. JavaScript 실행 순서

동기 코드가 무조건 먼저 실행되고, 비동기 코드는 이벤트 루프에 의해 우선순위에 따라 나중에 실행.
자바스크립트는 싱글 스레드 언어이기 때문에 한 번에 하나의 작업만 수행할 수 있으며, 이 순서는 <strong>Call Stack(콜 스택), Microtask Queue(마이크로태스크 큐), Macrotask Queue(매크로태스크 큐)</strong>라는 세 가지 공간을 통해 통제된다.

### 2.1 실행 순서의 핵심 규칙(우선순위)

실행 공간에 따른 우선순위는 다음과 같다. 이 순서 규칙은 절대로 바뀌지 않는다.

1. **Call Stack(동기 코드)** : 소스코드 상에서 바로 실행되는 일반적인 코드들. 최우선 실행.
2. **Microtask Queue (비동기 고우선순위)** : `Promise.then()`, `async/await`, `MutationObserver` 등이 대기하는 곳
3. **Macrotask Queue (비동기 저우선순위)** : `setTimeout`, `setInterval`, UI 이벤트, `fetch()` 등의 콜백 함수가 대기하는 곳

> [!NOTE] 이벤트 루프의 작동 방식
> 콜 스택이 완전히 비는 순간, 이벤트 루프는 Microtask Queue의 대기열을 완전히 비울 때까지 먼저 실행한 뒤, 그 다음에 Macrotask Queue에서 하나씩 꺼내 콜 스택으로 보낸다.

### 2.2 실행 순서 예제

```js
console.log("1. 시작 (동기)");

setTimeout(() => {
    console.log("2. 타임아웃 (매크로태스크)");
}, 0);

Promise.resolve().then(() => {
    console.log("3. 프로미스 (마이크로태스크)");
});

console.log("4. 끝 (동기)");
```

#### 출력 결과

```text
(1) 시작 (동기)
(4) 끝 (동기)
(3) 프로미스 (마이크로태스크)
(2) 타임아웃 (매크로태스크)
```

### 2.3 브라우저가 웹 페이지(HTML)를 읽는 순서

위 연산 메커니즘과 별개로, 웹 브라우저가 HTML 문서 내에서 자바스크립트 파일을 실행하는 기본 흐름은 다음과 같다.

- 위에서 아래로 구문 분석(Parsing) : 브라우저는 HTML 문서를 위에서 아래로 읽어 내려간다.
- `<script>` 태그 차단 : 중간에 일반 스크립트 태그를 만나면 HTML 파싱을 멈추고 자바스크립트 코드를 다운로드 및 실행한 뒤 다시 HTML을 읽는다.
- `defer`와 `async` 속성: 이 차단 현상을 막기 위해 보통 `<script defer>`(HTML 파싱을 멈추지 않고 끝까지 다 읽은 후 스크립트 실행)나 `<script async>`(다운로드 완료되는 대로 즉시 실행) 속성을 사용.

```mermaid
graph TD
    A["① HTML 파싱 시작 및 DOM 트리 구성"] --> B{"② script 태그 발견"}
    B -- 일반 script --> C["HTML 파싱 중단 -> 스크립트 실행 -> 파싱 재개"]
    B -- defer/async 속성 --> D["HTML 파싱과 스크립트 다운로드 동시 진행"]
    C --> E["③ Call Stack에서 '동기 코드' 모조리 실행"]
    D --> E
    E --> F["④ 마이크로태스크 큐 비우기<br/>Promise.then / async await 후속 조치"]
    F --> G["⑤ 브라우저 화면 렌더링<br/>Render Tree 변경사항 반영"]
    G --> H["⑥ 매크로태스크 큐 실행<br/>setTimeout / setInterval 등"]
    H --> F
```

```mermaid
gantt
    title Script Loading Comparison
    dateFormat  X
    axisFormat %s

    section Regular Script
    HTML Parsing      :active, p1, 0, 10
    Script Download   :crit, d1, 10, 20
    Script Execution  :crit, e1, 20, 25
    HTML Parsing Cont. :active, p2, 25, 40

    section Defer Script
    HTML Parsing      :active, dp1, 0, 30
    Script Download   :crit, dd1, 10, 25
    Script Execution  :crit, de1, 30, 35
```

## 3. JavaScript 함수/기타 객체

### 3.1 `dispatchEvent()`

- `dispatchEvent()`는 **특정 DOM 객체에 이벤트를 강제로 발생시키는 함수**
- 즉, 사용자가 실제로 클릭하거나 입력하지 않았더라도 JavaScript 코드로 직접 이벤트를 발생시킨다.

```js
const button = document.querySelector("#saveButton");

button.addEventListener("click", function () {
  console.log("버튼 클릭 이벤트 발생");
});

button.dispatchEvent(new Event("click"));
```

```mermaid
flowchart TD
    A[JavaScript 코드] --> B[new Event 생성]
    B --> C[dispatchEvent 호출]
    C --> D[해당 DOM 요소에 이벤트 전달]
    D --> E[addEventListener로 등록된 핸들러 실행]
```

### 3.2 Optional Chaining

옵셔널 체이닝(Optional Chaining) 연산자 `?.`는 객체의 중첩된 속성에 접근할 때 참조가 `null` 또는 `undefined`여도 에러를 발생시키지 않고 `undefined`를 반환하는 문법.
기존에는 값이 없는 상태에서 하위 속성에 접근하면 `TypeError`가 발생하여 프로그램이 멈췄지만, 옵셔널 체이닝을 사용하면 안전하고 간결하게 예외 처리를 할 수 있습니다.

```js
const user = { name: "홍길동" }; // profile 속성이 없음

// 1. 일반적인 접근 (에러 발생)
console.log(user.profile.email);
// ❌ TypeError: Cannot read properties of undefined (reading 'email')

// 2. 예전 방식 (과거의 예외 처리)
console.log(user.profile && user.profile.email);
// 출력: undefined (코드가 길고 지저분해짐)

// 3. 옵셔널 체이닝 사용 (현재 권장 방식)
console.log(user.profile?.email);
// 출력: undefined
// 렌더링 에러 없이 안전하게 평가를 종료하고 undefined를 반환합니다.
```

### 3.3 `element.classList`

HTML 요소의 `class` 속성을 토큰 단위로 다루게 해 주는 객체. 배열도 아니고 문자열도 아님.

#### 3.3.1 예

```js
document.getElementById("commentViewer").classList.add("hidden");
```

의미는 다음과 같다.

```html
<div id="commentViewer" class="... hidden">
```

처럼 해당 요소의 `class` 목록에 `hidden`을 추가.

반대로:

```js
document.getElementById("commentViewer").classList.remove("hidden");
```

은 `hidden` 클래스를 제거한다.

주요 메서드:

```js
element.classList.add("hidden");
element.classList.remove("hidden");
element.classList.toggle("hidden");
element.classList.contains("hidden");
```

주의할 점: `document.getElementById("commentViewer")`가 `null`이면 `null.classList` 접근이 되어 에러가 난다. 즉, HTML에 `id="commentViewer"`인 요소가 반드시 있어야 한다.

근거: 현재 파일의 `classList` 사용 위치와 DOM 표준 API 동작 기준.

## 4. `globalThis`

`window`와 달리 브라우저 전용 전역 개체에 직접 의존하지 않는, JavaScript 표준 전역 객체 접근 방식.

### 핵심 차이

| 표현 | 의미 | 사용 가능한 환경 |
| --- | --- | --- |
| `window` | 브라우저의 전역 객체 | 브라우저 |
| `global` | Node.js의 전역 객체 | Node.js |
| `self` | Web Worker 등의 전역 객체 | Worker, 일부 브라우저 |
| `globalThis` | 현재 실행 환경의 표준 전역 객체 | 브라우저, Node.js, Worker 등 |

브라우저에서는 `globalThis === window`가 성립하지만 이건 브라우저 메인 스레드에서만 성립한다. Node.js에서는 `window`가 없다. 이와 달리 `globalThis`는 Node.js에서도 동작.

### 4.1 SonarQube가 `globalThis`를 추천하는 이유

#### a. 표준 JavaScript 문법이다.

`globalThis`는 ECMAScript 표준에서 정의된 전역 객체 접근 방식이다. 과거에는 실행 환경마다 전역 객체 이름이 달랐다. 이 차이를 통일한 것이 `globalThis`.

#### b. 코드가 브라우저 환경에 강하게 묶이지 않음

예를 들어 다음 코드는 브라우저에서만 안전.

```js
window.toggleEditMode = function () {
  // ...
};
```

SonarQube 입장에서는 이 코드가 브라우저 외 환경에서는 깨질 수 있다고 판단할 수 있다. 따라서 `globalThis`로 범용적으로 쓰는 것이 좋다.

## 5. `for` 문

### 5.1 `forEach`

두 개의 인자, 첫 번째 인자()

## 6. `insertAdjacentElement()` & `after()`

- 원하는 HTML 태그 요소를 내가 지정한 위치에 삽입하는 함수.
- 기존의 `appendChild()`나 `insertBefore()` 같은 함수들은 부모-자식 관계를 따져가며 복잡하게 코드를 짜야 했지만, 이 함수는 "기준이 되는 태그를 중심으로 앞, 뒤, 안쪽 시작, 안쪽 끝" 중 원하는 곳을 글자로 지정해서 직관적으로 요소를 넣을 수 있다.

```js
기준태그.insertAdjacentElement('위치문자열', 삽입할태그);
기준태그.after(추가할태그_또는_문자열);
```

여기에 들어가는 <strong>'위치문자열'</strong>은 딱 **4가지**로 정해져 있습니다. 기준 태그를 `<div>`라고 했을 때 위치는 다음과 같습니다.

- **`'beforebegin'`**: 기준 태그의 <strong>바로 앞(외부)</strong>에 삽입합니다. (형제 노드로 추가)
- **`'afterbegin'`**: 기준 태그의 **안쪽 가장 첫 번째 자식**으로 삽입합니다.
- **`'beforeend'`**: 기준 태그의 **안쪽 가장 마지막 자식**으로 삽입합니다. (`appendChild`와 동일)
- **`'afterend'`**: 기준 태그의 <strong>바로 뒤(외부)</strong>에 삽입합니다. (형제 노드로 추가)

### 6.1 장점

1. 가독성: `parent.insertBefore(newChild, referenceChild)`처럼 복잡하게 부모 요소를 타고 올라가서 타겟을 지정할 필요가 없다. 기준 요소 하나만 있으면 된다.
2. 성능: 문자열로 HTML을 교체하는 `insertAdjacentHTML`과 달리, 이미 메모리에 생성된 '실제 태그 객체'를 그대로 이동시키거나 꽂아 넣기 때문에 성능상 매우 효율적이고 안전하다.

## 7. `after()`, `insertAdjacentHTML()`

- 특정 HTML 요소의 바로 뒤(다음 형제 노드)에 새로운 노드나 문자열을 삽입하는 메서드.
- 과거에는 jQuery에서 주로 쓰였으나, 현재는 순수 자바스크립트(Vanilla JS)의 표준 DOM API로 채택되어 브라우저에서 기본으로 지원.

### 7.1 `after()`

#### 7.1.1 기본 문법과 동작 위치

`after()` 메서드는 타겟이 되는 요소의 바깥쪽 바로 뒤에 요소를 배치.

```js
targetElement.after(newNode);
```

#### 7.1.2 위치 이해하기

```text
before() ➡️ 여기에 삽입
<div id="target"> (기준 요소)
    prepend() ➡️ 여기에 삽입
    기준 요소의 기존 자식 콘텐츠들
    append() ➡️ 여기에 삽입
</div>
after() ➡️ 여기에 삽입
```

### 7.2 `insertAdjacentHTML()`

`after()`와 달리 HTML 형태의 문자열(`"<div>...</div>"`)을 곧바로 파싱하여 삽입할 수 있어 과거에 정말 많이 쓰였습니다.

```js
// 'afterend' 옵션이 targetElement의 바로 바깥쪽 뒤를 의미합니다.
targetElement.insertAdjacentHTML('afterend', '<p>새로 추가된 문단</p>');
```

### 7.3 정리

| 방식 | 코드 형태 | 특징 |
| --- | --- | --- |
| **현재 표준 (`after`)** | `target.after(newNode)` | 직관적임, 문자열/노드 다중 삽입 가능, **IE 지원 안 함** |
| **올드 표준 (`insertBefore`)** | `parent.insertBefore(new, target.nextSibling)` | 코드가 복잡함, 모든 구형 브라우저(IE 포함) 호환 가능 |
| **올드 대안 (`insertAdjacentHTML`)** | `target.insertAdjacentHTML('afterend', 'html')` | HTML 문자열을 직접 넣을 때 과거부터 현재까지 유용함 |

## 8. `closest()`

- 현재 요소에서부터 시작하여 HTML 상위 트리(부모, 조상 방향)로 거슬러 올라가며, 지정한 CSS 선택자[^1]와 일치하는 가장 가까운 조상 요소를 찾는 메서드.
- 만약 자기 자신이 선택자와 일치하면 부모를 찾지 않고 자기 자신을 그대로 반환한다.
- 조건에 맞는 요소를 찾지 못하면 `null`을 반환한다.

### 8.1 기본 문법

```js
const targetElement = element.closest('CSS선택자');
```

**탐색 방향 이해하기**

- `querySelector('선택자')`: 내 **자식/후손** 방향으로 내려가며 찾기
- `closest('선택자')`: **나 자신을 포함해 부모/조상** 방향으로 올라가며 찾기

### 8.2 실제 활용 예제(HTML/JS)

```html
<ul id="todo-list">
  <li class="item" data-id="1">
    <span>할 일 내용 1</span>
    <button class="delete-btn">삭제</button> <!-- 클릭할 버튼 -->
  </li>
  <li class="item" data-id="2">
    <span>할 일 내용 2</span>
    <button class="delete-btn">삭제</button>
  </li>
</ul>
```

```js
const deleteButton = document.querySelector('.delete-btn');

deleteButton.addEventListener('click', (event) => {
  // 클릭된 버튼에서 가장 가까운 'li.item' 조상 요소를 찾음
  const listItem = event.target.closest('.item');

  console.log(listItem);
  // 출력: <li class="item" data-id="1">...</li>

  // 찾은 조상 요소를 화면에서 삭제
  listItem.remove();
});
```

[^1]: HTML 문서에서 스타일(CSS)을 적용하거나 JS로 제어할 특정 HTML 요소를 선택하는 규칙. 즉, 수많은 HTML 태그 중 "누구를 꾸밀지, 누구를 바꿀지 지정하는 타겟팅 도구"

## 9. `createTreeWalker()`

- DOM 트리 안의 노드들을 순회하기 위한 `TreeWalker` 객체를 만드는 메서드.
- 즉, HTML 문서를 트리 구조로 보고 그 안에서 원하는 종류의 노드만 골라서 이동하면서 탐색할 수 있게 해준다. MDN 기준으로 `createTreeWalker()`는 새 `TreeWalker` 객체를 반환하며, `TreeWalker`는 문서 하위 트리의 노드들과 현재 위치를 표현한다.

```js
document.createTreeWalker(root, whatToShow, filter);
```

| 인자 | 의미 |
| --- | --- |
| `root` | 탐색을 시작할 루트 노드 |
| `whatToShow` | 어떤 종류의 노드를 볼지 지정 |
| `filter` | 노드를 추가로 걸러내는 조건 |

예를 들어

```js
const walker = document.createTreeWalker(
  document.body,
  NodeFilter.SHOW_ELEMENT
);
```

이 코드는 `document.body` 아래에서 Element 노드만 순회하는 `TreeWalker`를 만든다.

### 9.1 노드란 무엇인가?

```html
<div>Hello</div>
<!-- comment -->
```

위 HTML에는 대략 이런 노드들이 있다.

1. **Element Node**: `div`
2. **Text Node**: `"Hello"`
3. **Comment Node**: `<!-- comment -->`

그래서 `createTreeWalker()`는 설정에 따라 다음처럼 탐색 대상을 바꿀 수 있다.

```js
NodeFilter.SHOW_ELEMENT  // 태그 요소만: div, span, p 등
NodeFilter.SHOW_TEXT     // 텍스트 노드만
NodeFilter.SHOW_COMMENT  // 주석 노드만
NodeFilter.SHOW_ALL      // 모든 노드
```

### 9.2 예시

#### 9.2.1 예시 1: body 안의 모든 요소 탐색

```js
const walker = document.createTreeWalker(
  document.body,
  NodeFilter.SHOW_ELEMENT
);

let node;

while ((node = walker.nextNode())) {
  console.log(node);
}
```

위 코드의 동작은 아래와 같다.

1. `document.body` 아래에서
2. → 첫 번째 element로 이동
3. → 다음 element로 이동
4. → 다음 element로 이동
5. → 더 없으면 `null` 반환

#### 9.2.2 예시 2: 텍스트 노드만 찾기

```js
const walker = document.createTreeWalker(
  document.body,
  NodeFilter.SHOW_TEXT
);

let node;

while ((node = walker.nextNode())) {
  console.log(node.nodeValue);
}
```

이 코드는 HTML 태그가 아니라 화면에 들어 있는 텍스트 노드들만 순회한다.

```html
<div>
  <p>Hello</p>
  <p>World</p>
</div>
```

출력은

```text
Hello
World
```

#### 9.2.3 filter 사용 예시

특정 조건에 맞는 노드만 보고 싶은 경우, `filter`를 줄 수 있다.

```js
const walker = document.createTreeWalker(
  document.body,
  NodeFilter.SHOW_ELEMENT,
  {
    acceptNode(node) {
      if (node.classList.contains("target")) {
        return NodeFilter.FILTER_ACCEPT;
      }

      return NodeFilter.FILTER_SKIP;
    }
  }
);

let node;

while ((node = walker.nextNode())) {
  console.log(node);
}
```

이 코드는 `document.body` 아래 요소 중에서 class가 `target`인 요소만 순회합니다.

### 9.3 `querySelectorAll()`과 차이

- 단순히 element만 찾는 거라면 아래가 더 간단하다.

```js
document.querySelectorAll(".target");
```

| 상황 | 적합한 이유 |
| --- | --- |
| 텍스트 노드를 찾아야 할 때 | `querySelectorAll()`은 element만 찾음 |
| 주석 노드를 찾아야 할 때 | CSS selector로는 주석 노드 탐색 불가 |
| DOM을 순서대로 훑어야 할 때 | `nextNode()`로 순차 탐색 가능 |
| 특정 subtree만 탐색해야 할 때 | root를 지정할 수 있음 |
| 조건에 따라 노드를 필터링해야 할 때 | `acceptNode()` 사용 가능 |

### 정리

- `document.createTreeWalker()`는 **DOM 안에서 특정 노드 타입을 선택적으로 순회하기 위한 API**
- `querySelectorAll()`은 주로 element 검색할 때, `createTreeWalker()`는 element, text, comment 등 DOM 노드 순회할 때 유용.
- 일반적인 태그 검색에는 `querySelectorAll()`이 더 간단하고, **텍스트 노드·주석 노드·DOM 전체 순회**가 필요할 때 `createTreeWalker()`를 쓰는 편이 적절

## 10. `setInterval()`

- 일정한 시간 간격마다 지정된 함수를 반복해서 실행하도록 설정하는 전역 함수.

### 10.1 기본 문법

```js
let intervalId = setInterval(function, delay, [arg1, arg2, ...]);
```

- `function` : 주기적으로 실행할 콜백 함수.
- `delay` : 실행 간격의 밀리초 단위 시간.
- `arg1, arg2 ...` : (Optional) 콜백 함수에 전달할 인자들.
- 반환값: 실행을 취소할 때 사용하는 고유한 타이머 ID(숫자)를 반환.

### 10.2 작동 방식

`setInterval()`은 호출되는 즉시 실행되는 것이 아니라, 지정된 `delay` 시간이 지난 후부터 첫 번째 실행을 시작하며 이후 동일한 간격으로 반복.

```mermaid
timeline
    title setInterval(fn, 1000) 작동 예시
    0s : 호출 시점 (대기 시작)
    1s : 함수 실행
    2s : 함수 실행
    3s : 함수 실행
```

### 10.3 반복 중단하기 (`clearInterval`)

`setInterval()`은 명시적으로 멈추지 않으면 페이지가 닫힐 때까지 무한히 반복. 반복을 중단하려면 `setInterval()`이 반환한 ID를 `clearInterval()` 함수에 전달해야 한다.

```js
let count = 0;

// 1초마다 count를 증가시키는 타이머 시작
const timerId = setInterval(() => {
    count++;
    console.log(`현재 카운트: ${count}`);

    // 5번 실행 후 타이머 종료
    if (count === 5) {
        clearInterval(timerId);
        console.log("타이머가 종료되었습니다.");
    }
}, 1000);
```

### 10.4 주요 특징 및 주의사항

- **최소 지연 시간 제한** : 브라우저 표준에 따라 `setInterval` 또는 `setTimeout`이 5회 이상 중첩되면, 최소 지연 시간이 강제로 **4ms**로 제한됩니다. 브라우저가 백그라운드 탭에 있을 때는 배터리 및 성능 절약을 위해 이 간격이 1,000ms(1초) 이상으로 강제 조정될 수 있습니다.
- **실행 시간 누적 문제** : 콜백 함수 자체의 실행 시간이 `delay`로 설정한 시간보다 길어질 경우, 이전 실행이 끝나기도 전에 다음 실행이 큐에 쌓여 연속으로 실행되는 현상이 발생할 수 있습니다.
- **비동기 동작** : 자바스크립트의 이벤트 루프 구조상, 지정된 `delay`는 '정확히 그 시간에 실행됨'을 보장하는 것이 아니라 '최소 그 시간만큼 대기한 후 실행 큐에 대기함'을 의미합니다. 메인 스레드가 바쁘다면 설정한 시간보다 지연될 수 있습니다.

## 11. `MutationObserver`

- 이 인터페이스는 DOM 트리의 변경을 감지하는 기능을 제공
- 특정 요소가 DOM에 나타날 때까지 감시.
- Polarion처럼 컴포넌트가 동적으로 생성되거나 지워지는 웹 앱에서는 단순히 "화면에 그려진 정보"보다 "내가 원하는 HTML 태그가 DOM 트리에 추가된 시점"을 정확히 잡아내는 것이 중요하다. 이때 사용할 수 있는 것이 `MutationObserver`.

### 11.1 인스턴스 메서드

1. **`disconnect()`**
   `observe()` 호출하기 전까지 `MutationObserver` 인스턴스가 더 이상의 알림을 수신하지 않도록 설정.
2. **`observe()`**
   주어진 설정과 일치하는 DOM 변경이 발생했을 때 `MutationObserver` 인스턴스가 자신의 콜백으로 알림을 수신하도록 설정.
3. **`takeRecords()`**
   `MutationObserver`의 알림 큐를 비우고, 큐에서 대기 중이던 알림들을 `MutationRecord`들로 구성된 새로운 `Array`로 반환.

### 11.2 `observe()` 메서드 설정 객체

```js
const config = {
  // 1. 핵심 감시 대상 (3가지 중 1개 이상 필수)
  childList: true,       // 자식 노드 추가/삭제 감시
  attributes: true,      // 속성 변경 감시
  characterData: true,   // 텍스트 내용 변경 감시

  // 2. 범위 확장
  subtree: true,         // 하위 모든 후손 노드까지 감시 범위 확장

  // 3. 이전 값 기록 옵션
  attributeOldValue: true,     // 속성이 바뀌기 전의 이전 값 기록
  characterDataOldValue: true, // 텍스트가 바뀌기 전의 이전 값 기록

  // 4. 필터링 옵션
  attributeFilter: ['class', 'style', 'disabled'] // 이 3가지 속성이 바뀔 때만 콜백 실행
};

// 옵서버 실행
observer.observe(targetNode, config);
```

- `childList` (자식 요소의 변화 감시) : 대상 요소의 바로 아래에 있는 자식 노드(Node)가 추가되거나 제거되는 변화를 감시.
  - 감시 상황
    - `appendChild()`, `removeChild()`, `replaceChild()` 등 하위 태그가 추가/삭제될 때
    - `innerHTML` 변경으로 인해 내부 자식 태그 구조가 바뀔 때
    - 텍스트 노드가 추가되거나 삭제될 때
  - 특징: 자식 노드의 추가/삭제만 감시하며, 이미 존재하는 자식 노드의 내부 속성이 바뀌는 것은 감지하지 못함.
- `attributes` (속성의 변화 감시) : 대상 요소의 HTML 속성(Attribute)이 추가, 변경, 삭제되는 변화를 감시.
  - 감시 상황
    - `element.setAttribute('class', 'new-class')`로 클래스명이 바뀔 때
    - `element.style.display = 'none'` 처럼 `style` 속성이 변경될 때
    - `disabled`, `id`, `src`, `title` 등의 속성 값이 변경되거나 제거될 때
- `subtree` (하위 깊이 확장) : 감시 범위를 대상 요소의 바로 아래 자식(Target의 하위 1레벨)뿐만 아니라, 그 하위의 모든 후손 노드(자식의 자식, 자식의 자식의 자식 등 전체 서브트리)로 확장.
  - 특징: `subtree: true`는 단독으로 쓰이지 않고, `childList`나 `attributes`와 조합되어 시너지를 낸다.

| **설정 조합** | **감시 범위 및 동작 예시** |
| --- | --- |
| **`{ childList: true }`** | `#target` 바로 밑에 새로운 `<div>`가 **추가**되거나 삭제되면 **감지 O**<br>`#child` 내부의 `#grandchild`가 변경되면 **감지 X** (자식의 자식이므로) |
| **`{ attributes: true }`** | `#target` 자체의 클래스나 스타일 속성이 바뀌면 **감지 O**<br>`#child`나 `#grandchild`의 속성이 바뀌면 **감지 X** |
| **`{ childList: true, subtree: true }`** | `#target` 하위의 **어느 깊이에서든** 태그가 추가되거나 삭제되면 **전부 감지 O**<br>(Polarion 등에서 특정 텍스트를 가진 깊숙한 곳의 `td` 태그가 생성되는 것을 기다릴 때 이 조합을 사용합니다.) |
| **`{ attributes: true, subtree: true }`** | `#target` 뿐만 아니라 하위에 있는 `#child`, `#grandchild` 등의 **모든 요소의 속성 변경을 감지 O** |

### 11.3 예제

```js
// 변경을 감지할 노드 선택
const targetNode = document.getElementById("some-id");

// 감지 옵션 (감지할 변경)
const config = { attributes: true, childList: true, subtree: true };

// 변경 감지 시 실행할 콜백 함수
const callback = (mutationList, observer) => {
  for (const mutation of mutationList) {
    if (mutation.type === "childList") {
      console.log("자식 노드가 추가되거나 제거됐습니다.");
    } else if (mutation.type === "attributes") {
      console.log(`${mutation.attributeName} 특성이 변경됐습니다.`);
    }
  }
};

// 콜백 함수에 연결된 감지기 인스턴스 생성
const observer = new MutationObserver(callback);

// 설정한 변경의 감지 시작
observer.observe(targetNode, config);

// 이후 감지 중단 가능
observer.disconnect();
```

## 12. `previousElementSibling`

- `previousElementSibling`은 현재 요소의 바로 이전 형제 요소를 반환.
- 즉, 같은 부모 요소를 가지고 있는 형제 요소 중에서 현재 요소보다 바로 앞에 있는 요소를 선택하는 데 사용.

### 12.1 기본 예제

```js
const currentElement = document.getElementById("me");
const prev = currentElement.previousElementSibling;

console.log(prev); // 현재 요소의 바로 이전 형제 요소 객체를 출력합니다.
```

- `getElementById()` 함수는 HTML 문서 내에서 주어진 문자열과 값이 일치하는 `id` 속성을 가진 요소 객체를 반환.

### 12.2 주요 특징

- `previousElementSibling` 속성은 read-only.
- `previousElementSibling` 속성은 요소 노드만 반환하며, 텍스트나 주석 노드는 포함되지 않는다.

> [!NOTE] 노드(Node)
> HTML DOM은 노드의 집합체이다.
> HTML에서 말하는 요소는 "요소 노드"를 의미하고,
> 텍스트는 "텍스트 노드",
> 주석은 "주석 노드"라고 한다.
> 요소는 오직 "요소 노드"만을 의미한다.

### 12.3 예시

```html
<div id="parent">
    <div id="first">First</div>
    <div id="second">Second</div>
    <div id="me">me</div>
</div>
```

```javascript
const currentElement = document.getElementById("me");
const prev = currentElement.previousElementSibling;

// 현재 요소의 바로 이전 형제 요소 객체를 반환합니다. 이전 형제 노드가 없을 경우 null
console.log(prev); // <div id="second">Second</div>
```
