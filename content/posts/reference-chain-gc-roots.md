---
title: "Reference Chain & GC Roots: JVM 도달 가능성 분석"
date: 2026-06-28T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "JVM", "GC", "Memory"]
summary: "JVM 가비지 컬렉터가 객체 생존 여부를 판단하는 도달 가능성 분석(Reachability Analysis)의 핵심인 참조 사슬(Reference Chain)과 GC Roots의 종류 및 동작 과정을 정리합니다."
---

> [!NOTE]
> 관련 글: [JVM 메모리 누수](/posts/jvm-memory-leak/), [JVM 런타임 메모리 영역](/posts/jvm-runtime-memory-area/)

참조 사슬(Reference Chain)은 JVM의 <strong>가비지 컬렉터(GC)가 메모리에서 어떤 객체를 유지/회수할지 결정하기 위해 추적하는 객체들 간의 인용 및 연결 관계(선형 경로)</strong>를 의미한다.
가비지 컬렉션의 동작 원리인 도달 가능성 분석 알고리즘(Reachability Analysis Algorithm)을 설명할 때 핵심이 되는 개념이다.

## 1. Reference Chain

### 1.1 참조 사슬의 핵심 개념

JVM은 메모리가 부족할 때 쓸모없는 객체를 찾아내기 위해 '도달 가능성 분석'을 수행한다. 이때 기준점이 되는 특수한 참조들을 GC Roots라고 부른다.

- **참조 사슬의 형성**: GC Roots에 있는 어떤 변수가 A 객체를 가리키고, A 객체의 인스턴스 변수가 B 객체를 가리키고, B 객체가 다시 C 객체를 가리키고 있다면, `[GC Roots] -> [A] -> [B] -> [C]` 형태로 연결이 구조화된다. 이 연결 고리 전체를 참조 사슬이라고 한다.
- **도달 가능(Reachable)**: GC Root로부터 참조 사슬을 따라 어떻게든 도달할 수 있는 객체는 현재 프로그램에서 사용 중인 '살아있는 객체'로 판단하여 메모리에서 유지한다.
- **도달 불가능(Unreachable)**: 참조 사슬이 끊어져서 GC Roots로부터 연결될 수 없는 객체는 '죽은 객체'로 판단하여 GC의 회수 대상이 된다.

### 1.2 참조 사슬의 구체적인 예시 (코드와 메모리 구조)

이해를 돕기 위해 간단한 자바 코드가 메모리 내부에서 어떻게 참조 사슬을 만드는지 도식화해보자.

```java
public class Main {
    public static void main(String[] args) {
        // 1. 스택 영역의 지역 변수 'node1'이 힙 영역의 노드 객체를 참조 (GC Root 시작)
        Node node1 = new Node("첫 번째 데이터");
        Node node2 = new Node("두 번째 데이터");
        Node node3 = new Node("세 번째 데이터");

        // 2. 객체 내부 필드를 통해 연결 관계 형성
        node1.next = node2;
        node2.next = node3;

        // 3. 변수 할당 해제 또는 끊기
        node2 = null;
        node3 = null;
    }
}

class Node {
    String data;
    Node next; // 다른 Node 객체를 가리키는 기호/직접 참조
    Node(String data) { this.data = data; }
}
```

위 코드가 실행될 때, 메모리상의 참조 사슬은 다음과 같이 유지된다.

```mermaid
graph LR
    subgraph Stack_Frame [JVM 스택 변수]
        GCRoot["지역 변수 node1<br>(GC Root)"]
    end

    subgraph Heap_Area [JVM 힙 영역]
        Obj1["Node 객체 1<br>(data: 첫 번째)"]
        Obj2["Node 객체 2<br>(data: 두 번째)"]
        Obj3["Node 객체 3<br>(data: 세 번째)"]
    end

    GCRoot -->|참조| Obj1
    Obj1 -->|next 필드 참조| Obj2
    Obj2 -->|next 필드 참조| Obj3

    style GCRoot fill:#f9f,stroke:#333
```

코드 3번 라인에서 `node2 = null; node3 = null;`을 실행하여 스택 직접 참조는 끊어졌지만, Node 1번 객체가 2번을 가리키고, 2번 객체가 3번을 가리키는 참조 사슬(`node1 -> obj1 -> obj2 -> obj3`)이 여전히 유효하기 때문에 세 객체 모두 GC에 의해 회수되지 않고 메모리에 안전하게 살아남는다.

### 1.3 참조 사슬과 메모리 누수(Memory Leak)의 관계

이 참조 사슬이 개발자의 실수로 인해 끊어지지 않고 유지될 때 메모리 누수가 발생한다.
실제 비즈니스 로직에서 `obj1`이 애플리케이션의 시작부터 끝까지 살아있는 전역 변수(예: `static` 필드 또는 싱글톤 빈)라고 가정해보자.
더 이상 `obj2`와 `obj3`에 담긴 데이터가 필요 없어졌음에도 불구하고, `obj1.next = null;`처럼 참조 사슬을 명시적으로 끊어주지 않는다면, JVM은 "GC Roots와 연결된 참조 사슬이 존재하므로 이 객체들은 지금도 사용 중이다"라고 판단하여 힙 메모리에 영구히 방치하게 된다.

이것이 Java의 논리적 메모리 누수가 발생하는 핵심 메커니즘이다.

## 2. GC Root

JVM 가비지 컬렉터가 도달 가능성 분석을 시작할 때 사용하는 참조 사슬의 출발점이 되는 특수한 참조 변수들을 의미한다.

### 2.1 GC Roots가 될 수 있는 대표적인 대상

JVM 명세상 다음과 같은 영역에 위치한 참조 변수들이 GC Roots의 자격을 얻는다.

#### a. JVM 스택 내의 지역 변수 및 매개변수

- 현재 실행 중인 모든 스레드의 스택 프레임(Stack Frame)에 포함된 지역 변수 테이블(Local Variable Table)에 존재하는 참조 변수들이다.
- 메서드가 실행되는 동안 임시로 참조하는 객체들이 여기에 해당한다.

#### b. 메서드 영역(Method Area) 내의 클래스 정적 변수 (`static`)

- 클래스 정의 시 `static` 키워드로 선언된 참조형 변수이다.
- 이 변수들이 가리키는 객체는 클래스가 언로드(Unload)되지 않는 한 애플리케이션의 전역(Global)에서 접근 가능하므로 GC Roots가 된다.

#### c. 메서드 영역 내의 상수 (`final static`)

- `final static`으로 정의된 문자열 리터럴 상수 풀 인터닝 주소나 상수가 참조하는 객체이다.

#### d. 네이티브 메서드 스택(Native Method Stack) 내의 JNI 참조

- Java 언어가 아닌 C/C++ 등으로 작성된 네이티브 코드가 JNI(Java Native Interface)를 통해 할당받아 참조하고 있는 오프힙(Off-heap) 영역의 자바 객체들이다.

#### e. JVM 내부적인 참조 변수

- JVM 시스템 내부에서 기본적으로 사용하는 객체들이다. (예: 시스템 클래스 로더, 기본 예외 클래스 객체인 `NullPointerException`, `OutOfMemoryError`, 가상 머신 구동용 스레드 등)

### 2.2 가비지 컬렉션의 동작 프로세스 (Tracer)

GC Roots를 기반으로 가비지 컬렉터가 작동하는 과정은 다음과 같이 이해할 수 있다.

```mermaid
graph TD
    subgraph Roots [GC Roots 집합]
        R1[스택의 지역 변수]
        R2[메서드 영역의 static 변수]
    end

    subgraph Heap [JVM 힙 메모리 영역]
        O1(객체 A)
        O2(객체 B)
        O3(객체 C)
        O4(객체 D - 고립됨)
        O5(객체 E - 고립됨)
    end

    R1 -->|참조| O1
    O1 -->|참조| O2
    R2 -->|참조| O3
    O4 -->|참조| O5

    style R1 fill:#f9f,stroke:#333
    style R2 fill:#f9f,stroke:#333
    style O1 fill:#bbf,stroke:#333
    style O2 fill:#bbf,stroke:#333
    style O3 fill:#bbf,stroke:#333
    style O4 fill:#ffcccc,stroke:#333
    style O5 fill:#ffcccc,stroke:#333
```

1. **마킹(Marking) 시작**: GC가 발생하면 JVM은 모든 실행 스레드를 잠시 멈추고(Stop-The-World), 현재 활성화된 GC Roots 목록을 확보한다.
2. **참조 추적**: GC Roots가 가리키는 힙 영역의 객체 A, 객체 C로 이동하여 '사용 중(Alive)'이라는 마크(Mark)를 남긴다.
3. **사슬 이동**: 객체 A가 참조하고 있는 객체 B로 사슬을 타고 이동하여 똑같이 마크를 남긴다.
4. **스윕(Sweep)**: 추적이 끝나면 마크가 없는 객체 D와 객체 E를 찾아낸다. 비록 객체 D와 E가 서로를 참조(`D <-> E`)하고 있더라도, GC Roots로부터 시작되는 참조 사슬이 없기 때문에(도달 불가능하므로) 가비지 컬렉터는 이들을 쓰레기로 판단하여 메모리에서 제거한다.
