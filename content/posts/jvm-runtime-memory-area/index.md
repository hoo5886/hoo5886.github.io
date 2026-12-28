---
title: "JVM 런타임 메모리 영역 구조"
date: 2026-06-27T09:00:00+09:00
lastmod: 2026-06-28T09:00:00+09:00
draft: false
categories: ["Java & Spring"]
tags: ["Java", "JVM", "Memory"]
summary: "JVM 런타임 데이터 영역을 스레드 공유 영역(Method Area, Heap)과 스레드 프라이빗 영역(JVM Stack, PC Register, Native Method Stack)으로 나누어 각 저장 데이터와 특징을 정리합니다."
---

## 1. JVM 런타임 데이터 영역 구조

![JVM 런타임 메모리 영역](jvm-runtime-memory.png)

```mermaid
graph TD
    subgraph Shared [모든 스레드 공유 영역]
        MethodArea[메서드 영역 Method Area<br>Runtime Constant Pool 포함]
        Heap[힙 영역 Heap]
    end

    subgraph ThreadPrivate [스레드별 독립 영역]
        subgraph Thread1 [스레드 1]
            PC1[PC 레지스터]
            Stack1[JVM 스택]
            NativeStack1[네이티브 메서드 스택]
        end
        subgraph Thread2 [스레드 2]
            PC2[PC 레지스터]
            Stack2[JVM 스택]
            NativeStack2[네이티브 메서드 스택]
        end
    end
```

## 2. 스레드 공유 영역 (Thread-Shared Area)

프로세스가 시작될 때 생성되며, 모든 스레드가 접근할 수 있다. 가비지 컬렉션(GC)의 주요 대상이다.

### 2.1 메서드 영역 (Method Area)

**모든 스레드가 공유하는 영역으로, JVM이 읽어 들인 클래스의 구조적 정보를 저장한다.**

#### 저장 데이터

- **타입 정보**: 클래스, 인터페이스, 열거형의 이름, 수식어, 슈퍼 클래스 정보
- **필드 정보**: 필드 이름, 타입, 수식어
- **메서드 정보**: 메서드 이름, 반환 타입, 매개변수 타입, 수식어, 메서드의 바이트코드
- **JIT 컴파일러**: 컴파일된 코드 캐시
- **런타임 상수 풀(Runtime Constant Pool)**: 클래스 파일에 포함된 리터럴 상수, 기호 참조(Symbolic Reference)가 로드되어 실제 메모리 주소(Direct Reference)로 번역된 값이 저장된다.
- **참고(HotSpot VM 구현 기준)**: Java 7까지는 PermGen(영구 세대)이라 불렸으나, Java 8부터는 제거되고 Native Memory 영역인 Metaspace로 변경되었다.

### 2.2 힙 영역 (Heap)

**가상 머신이 시작될 때 생성되며, JVM이 관리하는 메모리 중 가장 큰 부피를 차지한다. 오직 객체 인스턴스를 저장하기 위한 공간이다.**

#### 저장 데이터

- `new` 연산자로 생성된 모든 객체 인스턴스
- 배열(Array) 객체
- **특징**: reference 타입의 변수들이 실제 가리키는 대상이 존재한다. 더 이상 참조되지 않는 객체는 GC에 의해 소멸된다.

## 3. 스레드 프라이빗 영역 (Thread-Private Area)

각 스레드의 수명 주기와 일치한다. 스레드가 시작될 때 생성되고 스레드가 종료되면 소멸하며, 스레드 간 동기화 문제가 발생하지 않는다.

### 3.1 JVM 스택 (JVM Stack)

**각 스레드가 메서드를 호출할 때마다 하나의 스택 프레임(Stack Frame)[^1]이 생성되어 Push되고, 메서드가 종료(리턴)되면 Pop된다.**

#### 저장 데이터 (스택 프레임 내부 구성)

- **지역 변수 테이블(Local Variable Table)**: 메서드 매개변수와 메서드 내부에서 선언된 지역 변수를 저장한다. 기본 데이터 타입(`int`, `double` 등)의 실제 값과 참조 타입(`reference`)의 객체 주소값이 저장된다.
- **피연산자 스택(Operand Stack)**: 바이트코드 명령어가 연산을 수행할 때 데이터를 임시로 저장하는 작업 공간이다.
- **동적 링크(Dynamic Linking)**: 메서드 내부에서 호출하는 다른 메서드나 필드에 대한 기호 참조를 런타임 상수 풀의 직접 참조로 변경하기 위한 정보이다.
- **메서드 반환 주소(Method Return Address)**: 메서드가 종료된 후 돌아갈 호출자의 실행 위치 정보이다.

### 3.2 PC 레지스터 (Program Counter Register)

현재 스레드가 실행하고 있는 JVM 바이트코드 명령어의 주소(라인 번호)를 가리키는 카운터이다.

#### 저장 데이터

- 현재 실행 중인 바이트코드 명령어의 메모리 주소.
  단, 현재 실행 중인 메서드가 네이티브 메서드(C/C++)인 경우, PC 레지스터의 값은 정의되지 않음(Undefined) 상태가 된다.

### 3.3 네이티브 메서드 스택 (Native Method Stack)

Java 언어가 아닌 다른 언어(주로 C/C++)로 작성된 네이티브 코드를 실행할 때 사용하는 스택 영역이다.

#### 저장 데이터

- JNI(Java Native Interface)를 통해 호출되는 C/C++ 메서드의 매개변수, 지역 변수 등.
- 참고: HotSpot VM을 포함한 많은 현대적 JVM 구현에서는 JVM 스택과 네이티브 메서드 스택을 물리적으로 하나로 통합하여 관리한다.

[^1]: JVM 런타임 데이터 영역 중 JVM 스택(JVM Stack) 내부에 생성되는 제어 구조체. Java에서 메서드가 호출될 때마다 하나의 스택 프레임이 생성(Push)되어 스택의 최상단에 쌓이고, 메서드 실행이 끝나면 소멸(Pop)된다. 즉, **스택 프레임은 메서드의 실행 상태를 완벽하게 캡슐화하여 저장하는 독립된 메모리 공간**이다. 오직 스택의 최상단에 있는 프레임(현재 실행 중인 메서드)만 활성화되며, 이를 현재 프레임(Current Frame)이라고 부른다.
