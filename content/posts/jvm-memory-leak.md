---
title: "JVM 메모리 누수 원인과 대표적인 유형"
date: 2026-06-27T09:00:00+09:00
lastmod: 2026-06-28T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "JVM", "GC", "Memory Leak"]
summary: "Java 환경에서 논리적 메모리 누수가 발생하는 원리를 도달 가능성(Reachability) 관점에서 설명하고, static 변수 남용, 리소스 누락, 컬렉션, ThreadLocal 등 대표 유형과 OOM까지의 영향을 정리합니다."
---

> [!NOTE]
> 관련 글: [Reference Chain & GC Roots](/posts/reference-chain-gc-roots/)

## 1. JVM에서의 메모리 누수 정의

Java에서 메모리 누수는 "더 이상 애플리케이션에서 사용하지 않는 객체지만, 유효한 참조(Reference Chain)가 남아 있어 가비지 컬렉터(GC)가 메모리에서 회수하지 못하고 지속적으로 누적되는 현상"을 말한다.

- **C/C++의 메모리 누수**: `free()`나 `delete`를 호출하지 않아 메모리가 OS로 반환되지 않는 물리적 누수
- **Java(JVM)의 메모리 누수**: 개발자가 명시적으로 메모리를 해제할 수 없으며, GC가 참조 관계를 추적하는 과정에서 '사용 중'이라고 오판하여 메모리에 방치되는 논리적 누수

## 2. 발생 원인: Reachability (도달 가능성)

JVM의 GC는 도달 가능성(Reachability) 알고리즘을 사용해 객체의 유효성을 판단한다. `GC Roots`라고 불리는 기준점으로부터 참조 사슬(Reference Chain)을 따라가며 연결된 객체는 '살아있는 객체(Reachable)'로 판정하고, 연결되지 않은 객체는 '죽은 객체(Unreachable)'로 판정해 회수한다.
메모리 누수는 개발자의 실수로 인해 실제로는 쓸모없는 객체가 GC Roots와 연결된 상태를 유지할 때 발생한다.

```mermaid
graph TD
    subgraph GC_Roots [GC Roots]
        A[스레드 로컬 변수 & static 변수]
    end

    subgraph Live_Objects [살아있는 객체]
        A --> B(사용 중인 객체 1)
        B --> C(사용 중인 객체 2)
    end

    subgraph Memory_Leak [메모리 누수 구역]
        C --> D(사용이 끝났으나 참조가 안 끊긴 객체)
        D --> E(그 객체가 참조하는 무거운 데이터)
    end

    subgraph Garbage [정상 GC 대상]
        F(참조가 끊긴 쓸모없는 객체)
    end

    style Memory_Leak fill:#ffcccc,stroke:#333,stroke-width:2px
    style Garbage fill:#d4edda,stroke:#333,stroke-width:2px
```

## 3. 대표적인 발생 유형

1. **Static 변수의 남용**
   `static` 필드에 주입된 객체는 클래스 로더가 해제되지 않는 한 애플리케이션의 수명 주기와 함께 가므로, 여기에 대용량 컬렉션 등을 바인딩하고 비우지 않으면 누수가 발생한다.
2. **자원(Resource) 해제 누락**
   `InputStream`, `OutputStream`, `Connection` 등 외부 리소스를 사용한 후 `close()`를 호출하지 않으면 관련 내부 객체들이 메모리에 남는다. (Java 7 이후로는 `try-with-resources`로 방지)
3. **잘못된 컬렉션 관리 (예: `HashMap`)**
   `Map` 객체에 데이터를 지속적으로 `put`만 하고 적절히 `remove`하지 않거나, Key 객체의 `equals()`와 `hashCode()`를 올바르게 오버라이딩하지 않아 동일 객체로 인식되지 못하고 계속 쌓이는 경우이다.
4. **ThreadLocal 변수 미제거**
   톰캣(Tomcat) 같은 WAS 환경에서는 스레드 풀을 사용하므로 스레드가 재사용된다. `ThreadLocal`에 데이터를 저장한 후 `remove()`를 호출하지 않으면, 해당 스레드가 계속 살아서 다음 요청을 처리할 때 과거의 데이터가 메모리에 남아 있게 된다.

## 4. 결과 및 영향

메모리 누수가 지속되면 힙(heap) 메모리의 여유 공간이 점차 줄어들고, 이로 인해 JVM은 메모리를 확보하기 위해 Full GC를 더 자주 수행하게 되며, 이는 애플리케이션이 멈추는 Stop-The-World(STW) 시간을 증가시켜 성능 저하를 일으킨다. 결국 확보 가능한 메모리가 한계에 도달하면 `java.lang.OutOfMemoryError: Java heap space`(OOM) 에러를 발생시키며 프로세스가 강제 종료된다.
