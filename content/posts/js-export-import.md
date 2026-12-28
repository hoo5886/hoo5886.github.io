---
title: "JavaScript ES 모듈의 export 및 import 사용법"
date: 2026-06-21T09:00:00+09:00
draft: false
categories: ["JavaScript"]
tags: ["JavaScript", "ES Module", "Import", "Export"]
summary: "JavaScript에서 Named Export와 Default Export를 내보내고 가져오는 방법, Node.js·브라우저 환경 설정 및 CORS 에러 해결 방법을 정리합니다."
---

- 같은 디렉토리에 있는 파일끼리 코드를 내보내고 가져오려면 상대 경로 기호인 `./`를 사용한다.

## 1. 일반적인 예시

동일한 폴더 안에 계산 기능을 가진 `math.js` 파일이 있고, 이를 `main.js`에서 불러와 사용한다고 가정.

### 1.1 내보내는 파일 (`math.js`)

함수나 변수 앞에 `export` 키워드를 붙여서 외부에 공개

```js
// 개별 기능을 내보낼 때 (Named Export)
export const add = (a, b) => a + b;
export const subtract = (a, b) => a - b;

// 파일의 대표 기능을 하나만 내보낼 때 (Default Export)
const multiply = (a, b) => a * b;
export default multiply;
```

### 1.2 가져오는 파일 (`main.js`)

같은 폴더에 있으므로 반드시 `./`로 시작하고, 실행 환경에 따라 파일 확장자(`.js`)를 붙여준다.

```js
// Named Export는 { } 중괄호 안에 이름을 맞춰서 가져옵니다.
// Default Export는 중괄호 없이 원하는 이름으로 가져옵니다.
import multiply, { add, subtract } from './math.js';

console.log(add(5, 3));       // 출력: 8
console.log(multiply(4, 2));  // 출력: 8
```

### ⚠️ 에러 방지를 위한 체크리스트

`Cannot use import statement outside a module` 에러 시 구동 환경의 설정을 확인해야 한다.

#### `Node.js` 환경에서 실행할 때

1. 같은 폴더에 있는 `package.json` 파일을 열고 `"type": "module"` 설정을 추가해야 `import/export` 문법이 동작한다.
2. `import` 경로를 적을 때 파일 확장자(`.js`)를 생략하면 인식하지 못하므로 `./math.js`처럼 확장자까지 명확히 적어주어야 한다.

#### 웹 브라우저 환경에서 실행할 때

1. HTML 파일에서 JS를 불러올 때 `type="module"` 속성을 반드시 붙여야 한다.

```html
<script type="module" src="./main.js"></script>
```

## 2. 브라우저 환경에서의 예시

```text
📂 내 프로젝트 폴더/
├── 📄 index.html
├── 📄 math.js
└── 📄 main.js
```

### 2.1 index.html

`<script>` 태그에 반드시 `type="module"`을 적어주어야 한다.

```html
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <title>JS 모듈 테스트</title>
</head>
<body>
    <h1>브라우저 콘솔창(F12)을 확인하세요!</h1>

    <!-- type="module"을 반드시 작성해야 import가 동작합니다 -->
    <script type="module" src="./main.js"></script>
</body>
</html>
```

### 2.2 `math.js`

다른 파일에서 쓸 수 있도록 함수 앞에 `export`를 붙인다.

```js
export function sayHello(user) {
    return `안녕하세요, ${user}님!`;
}

export const PI = 3.14159;
```

### 2.3 main.js

같은 디렉토리이므로 `./`로 시작하고, 끝에 `.js` 확장자를 반드시 붙여서 가져온다.

```js
// 상대 경로와 확장자(.js)를 정확히 적어줍니다.
import { sayHello, PI } from './math.js';

console.log(sayHello('홍길동')); // 브라우저 콘솔에 "안녕하세요, 홍길동님!" 출력
console.log('원주율:', PI);     // 브라우저 콘솔에 "원주율: 3.14159" 출력
```

### 웹 브라우저 환경 주의사항 (CORS 에러)

파일을 다 만들고 `index.html`을 마우스로 더블 클릭해서 열면, 브라우저 보안 정책 때문에 콘솔창에 **CORS 에러** (`Origin 'null' has been blocked by CORS policy`)가 발생하며 코드가 실행되지 않는다.

- **해결 방법**: 파일을 직접 더블 클릭하는 대신, **로컬 웹 서버**를 통해서 열어야 합니다.
- **추천 방법**: VS Code(Visual Studio Code) 에디터를 사용 중이시라면, 우측 하단의 **'Go Live'** 버튼을 누르는 **Live Server** 확장 프로그램을 설치해 실행하는 것이 가장 쉽고 간편합니다.
