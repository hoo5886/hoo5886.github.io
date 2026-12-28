---
title: "ES 모듈의 동작 방식과 싱글톤(Singleton) 특성"
date: 2026-06-23T09:00:00+09:00
lastmod: 2026-06-29T09:00:00+09:00
draft: false
categories: ["JavaScript"]
tags: ["JavaScript", "ES Module", "Singleton"]
summary: "브라우저가 ES 모듈을 최초 1회만 평가하고 캐싱하여 싱글톤처럼 공유하는 방식과 전역 오염 방지, iframe 예외 케이스를 정리합니다."
---

- 동일한 HTML 문서 내에서 로드되는 모든 ES 모듈들은 동일한 상태(객체 인스턴스)를 공유한다.

## 1. ES 모듈은 싱글톤(Singleton)으로 평가된다.

브라우저는 동일한 경로의 모듈 파일을 여러 번 `import`하더라도, 최초 1회만 실행(Evaluation)하고 그 결과(메모리 참조)를 캐싱한다. 따라서 `peerReview_EditMode.js`나 `peerReview_rangy.js` 등 서로 다른 파일에서 `import { state } from './state.js'`를 하더라도 모두 메모리상의 동일한 `state` 객체를 가리키게 된다.

```js
// 어느 한 파일(예: EditMode.js)에서 값을 변경하면:
state.editMode = true;

// 다른 파일(예: rangy.js)에서 이를 참조할 때 변경된 값이 실시간으로 반영됩니다:
console.log(state.editMode); // true
```

## 2. 전역 오염 없이 안전하게 공유된다.

기존 방식처럼 `window.commentMap = ...`과 같이 전역 객체에 속성을 주입하여 공유하게 되면, 다른 Polarion 내장 스크립트나 써드파티 라이브러리가 실수로 같은 이름을 사용할 때 덮어씌워지는(네임스페이스 충돌) 위험이 있었다. ES 모듈 방식을 사용하면 `window` 영역을 더럽히지 않고, 오직 우리의 코멘트 관련 모듈들 사이에서만 안전하게 상태를 공유할 수 있다.

### 예외 케이스: 다른 iframe이나 페이지인 경우

만약 `commentTable.vm`과 `contact.vm`이 브라우저의 다른 창(탭)이나 서로 다른 `<iframe>` 내부에서 렌더링된다면 브라우저 컨텍스트 자체가 분리되므로 당연히 공유되지 않는다. 하지만 하나의 문서(`contact.vm`) 내에서 함께 동작하는 스크립트들 사이에서는 완벽하게 동일한 상태가 공유된다.
