---
title: "Java BiConsumer와 람다 익명 함수 콜백 패턴"
date: 2026-06-18T09:00:00+09:00
lastmod: 2026-06-21T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "Lambda", "BiConsumer", "Callback"]
summary: "Java의 BiConsumer 함수형 인터페이스와 람다식을 활용해 공통 조회·트랜잭션 템플릿과 비즈니스 수정 로직을 분리하는 콜백 패턴을 코드 예시와 시퀀스 다이어그램으로 정리합니다."
---

```java
public boolean resolveComment(String commentId, String workitemId, String projectId, boolean resolveFlag) {
    IWorkItem prItem = trackerService.getWorkItem(projectId, workitemId);
    return parseTableComment(prItem, commentId, (l, r) -> {
        ListIterator<IRow> it = l.listIterator();
        while (it.hasNext()) {
            IRow rr = it.next();
            if (rr.equals(r)) {
                Comment c = Comment.deserialize(rr);
                c.setHighlightedText(resolveFlag ? "true" : "false");
                it.set(Comment.serialize(c, prItem));
            }
        }
    });
}

private boolean parseTableComment(IWorkItem workItem, String commentId, BiConsumer<List<IRow>, IRow> consumer) {
    ITable partInfoTable = (ITable) workItem.getCustomField("part_info");

    if (partInfoTable == null) {
        return false;
    }

    List<IRow> rows = partInfoTable.getRows();
    IRow targetRow;
    try {
        targetRow = rows.stream().filter(row -> {
            Text idField = (Text) ((List<Text>) row.getValue("values")).get(0); // 0번이 id
            if (idField == null) throw new IllegalArgumentException("Invalid Comment ID");
            return commentId.equals(idField.getContent());
        }).findFirst().orElseThrow();
    } catch (Exception e) {
        return false;
    }

    consumer.accept(rows, targetRow); /* consumer 호출 */
    partInfoTable.setRows(rows);
    workItem.setCustomField("part_info", partInfoTable);
    txService.beginTx();

    try {
        workItem.save();
        txService.commitTx();
    } catch (Exception e) {
        txService.rollbackTx();
        return false;
    }

    return true;
}
```

## 1. `consumer.accept(rows, targetRow)` 호출 시점

`resolveComment` 메서드 내부에서 `parseTableComment`를 호출할 때 람다식(익명 함수)을 인자로 전달합니다. 이 람다식이 `parseTableComment` 정의부의 `BiConsumer<List<IRow>, IRow> consumer` 매개변수에 할당됩니다.

따라서 `parseTableComment` 내부에서 조회를 마친 후 **`consumer.accept(rows, targetRow);`가 실행되는 바로 그 시점에, `resolveComment`에서 작성한 람다식의 바디(루프를 돌며 값을 변경하는 로직)가 실행**됩니다.

## 2. 인자의 매핑 관계

`BiConsumer<T, U>`는 두 개의 인자를 받아서 소비(처리)하는 함수형 인터페이스입니다. 인자는 정의된 순서대로 정확하게 매핑되어 전달됩니다.

- `parseTableComment`에서 호출할 때: `consumer.accept(rows, targetRow);`
- `resolveComment`에서 받을 때: `(l, r) -> { ... }`

즉, 변수명은 다르지만 실제 힙 메모리 상의 같은 객체를 가리키는 관계는 다음과 같습니다.

- **`l`** = `parseTableComment`에서 전달한 테이블의 전체 행 리스트 (**`rows`**)
- **`r`** = 조건 필터링을 통해 찾아낸 특정 행 (**`targetRow`**)

```mermaid
sequenceDiagram
    autonumber
    participant R as resolveComment
    participant P as parseTableComment
    participant C as BiConsumer (Lambda)

    R->>P: 1. parseTableComment 호출 (람다식 전달)
    Note over P: 2. 테이블 조회 및 targetRow 필터링
    P->>C: 3. consumer.accept(rows, targetRow) 실행
    Note over C: 4. 전달받은 l(rows), r(targetRow)로<br>반복문을 돌며 데이터 수정 (c.setHighlightedText)
    C-->>P: 5. 람다 작업 완료 후 복귀
    Note over P: 6. 수정된 rows를 테이블에 다시 세팅<br>7. 트랜잭션 시작 및 workItem.save()
    P-->>R: 8. 성공 여부(true/false) 반환
```

결과적으로 `parseTableComment`는 **"데이터를 조회하고, 트랜잭션을 걸어 저장하는 공통 틀(템플릿)"** 역할을 하고, `resolveComment`는 그 틀 안에서 "조회된 데이터를 어떻게 수정할 것인가에 대한 구체적인 비즈니스 로직(전략)"을 람다식으로 주입하는 깔끔한 콜백(Callback) 구조로 동작하고 있습니다.
