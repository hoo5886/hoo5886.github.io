---
title: "디자인 패턴 핵심 정리: Factory Method, Adapter, Observer"
date: 2026-04-26T09:00:00+09:00
draft: false
categories: ["Software Engineering"]
tags: ["Design Pattern", "OOP", "Software Engineering", "Python", "Java"]
summary: "생성·구조·행위 패턴의 대표 사례인 Factory Method, Adapter, Observer 패턴의 사용 시기, 비유, Python/Java 구현 예제를 정리합니다."
---

## 목적
다음 디자인 패턴을 생성(creational), 구조(structural), 행위(behavioral) 패턴으로 분류하고, **어떠한 경우에 사용하는 패턴**인지 **구체적인 예**와 코드 사례를 함께 정리한다.

- Abstract Factory
- **Factory Method (생성)**
- Singleton
- **Adapter (구조)**
- Composite
- Decorator
- Proxy
- Command
- **Observer (행위)**
- Strategy
- Template Method

---

## 팩토리 메서드 패턴 (Factory Method)

### 생성형 패턴
팩토리 패턴은 객체지향을 지원하는 현대적 프로그래밍에서 가장 폭넓게 사용되는 패턴.
클래스를 상위와 하위로 나누어 상위는 클래스의 추상화된 골격 구조를 담당하며 상세한 구현은 하위 클래스로 위임하여 작성한다. 위임을 통해 분리된 하위 클래스는 실제 내용을 자유롭게 변경하거나 처리할 수 있는 느슨한 관계를 갖게 된다.

### 사용 시기
1. **OCP(Open-Closed Principle) 준수**: 기존 코드 수정 없이 새로운 타입의 객체를 시스템에 도입해야 하는 경우 사용한다. 이때 새로운 서브 클래스를 생성 후 팩토리 메서드를 오버라이딩하면 된다.
2. **객체 생성 로직의 캡슐화**: 객체 생성 로직이 복잡하거나 특정 조건에 따라 달라질 때, 이를 별도의 메서드로 분리하여 코드의 가독성, 유지보수성을 높일 때 유용.
3. **라이브러리나 프레임워크의 확장성을 제공해야 할 때**: 프레임워크 설계자가 사용자로 하여금 내부 컴포넌트를 확장할 수 있도록 허용할 때 유용하다. 프레임워크는 팩토리 메서드를 호출하여 동작하고, 사용자는 해당 프레임워크의 클래스를 상속받아 팩토리 메서드를 오버라이딩함으로써 자신이 정의한 객체를 프레임워크 내부로 주입할 수 있다.

### 비유
회사 내에 부장(추상화된 상위 클래스)이 중간에 위치한 과장(구체화된 하위 클래스)에게 일을 위임하고 과장이 사원들에게 업무를 배분(행동).

### 사용 예시

```python
from abc import ABC, abstractmethod

# 1. Product (제품 인터페이스)
class Transport(ABC):
    @abstractmethod
    def deliver(self) -> str:
        pass

# 2. Concrete Products (구체적인 제품 클래스)
class Truck(Transport):
    def deliver(self) -> str:
        return "트럭을 통해 육로로 배달합니다."

class Ship(Transport):
    def deliver(self) -> str:
        return "배를 통해 해상으로 배달합니다."

# 3. Creator (생성자 추상 클래스)
class Logistics(ABC):
    @abstractmethod
    def create_transport(self) -> Transport:
        """팩토리 메서드. 서브클래스에서 오버라이딩하여 구현합니다."""
        pass

    def plan_delivery(self) -> str:
        """팩토리 메서드를 호출하여 객체를 얻은 후 비즈니스 로직을 수행합니다."""
        transport = self.create_transport()
        return f"물류 계획: {transport.deliver()}"

# 4. Concrete Creators (구체적인 생성자 클래스)
class RoadLogistics(Logistics):
    def create_transport(self) -> Transport:
        return Truck()

class SeaLogistics(Logistics):
    def create_transport(self) -> Transport:
        return Ship()

# 클라이언트 코드
def client_code(logistics: Logistics) -> None:
    print(logistics.plan_delivery())

if __name__ == "__main__":
    client_code(RoadLogistics())  # 출력: 물류 계획: 트럭을 통해 육로로 배달합니다.
    client_code(SeaLogistics())   # 출력: 물류 계획: 배를 통해 해상으로 배달합니다.
```

---

## Adapter Pattern

### 구조형 패턴
OOP에서 사용하는 구조형 패턴. 호환되지 않는 인터페이스를 가진 객체들이 협업할 수 있도록 기존 클래스의 인터페이스를 클라이언트가 기대하는 다른 인터페이스로 변환.

### 사용 시기
- **기존 클래스를 활용해야 하지만 인터페이스가 맞지 않을 때**: 이미 개발 및 검증이 완료된 레거시 코드나 서드파티 라이브러리를 새로운 시스템에 통합해야 하지만, 요구하는 인터페이스 규격이 다를 경우 사용.
- **소스 코드를 직접 수정할 수 없을 때**: 외부 라이브러리 등 제공된 코드를 변경할 권한이 없거나 수정 시 부작용이 우려되는 경우, 어댑터를 통해 기존 코드를 감싸서(Wrapping) 호환성을 확보.
- **특정 인터페이스에 종속되지 않는 재사용 가능한 코드를 작성할 때**: 어댑터를 통해 인터페이스 변환 로직을 분리함으로써, 비즈니스 로직이 외부 시스템의 구체적인 구현에 강하게 결합되는 것을 방지.

### 사용 예시

```java
// 1. Target (클라이언트가 기대하는 표준 인터페이스)
public interface Target {
    String request();
}

// 2. Adaptee (기존 시스템 또는 서드파티 클래스 - 연동이 필요하지만 호환되지 않음)
public class Adaptee {
    public String specificRequest() {
        return "Adaptee의 고유한 데이터 형식";
    }
}

// 3. Adapter (어댑터 클래스)
public class Adapter implements Target {
    private final Adaptee adaptee;

    // 객체 합성(Composition)을 통해 Adaptee의 인스턴스를 주입받음
    public Adapter(Adaptee adaptee) {
        this.adaptee = adaptee;
    }

    @Override
    public String request() {
        // Adaptee의 메서드를 Target 인터페이스 규격에 맞게 변환 및 가공하여 호출
        String result = adaptee.specificRequest();
        return "어댑터가 변환함: [" + result + "]";
    }
}

// 4. Client (클라이언트 코드)
public class Client {
    public static void main(String[] args) {
        // 기존 객체 생성
        Adaptee adaptee = new Adaptee();

        // 어댑터를 통해 Target 인터페이스 규격으로 변환
        Target target = new Adapter(adaptee);

        // 클라이언트는 Target 인터페이스의 메서드만 호출하여 기존 객체의 기능을 사용
        System.out.println(target.request());
        // 출력: 어댑터가 변환함: [Adaptee의 고유한 데이터 형식]
    }
}
```

---

## Observer Pattern

### 행동형 패턴
수동적으로 상태값을 관찰자(Observer)들에게 전달하여 처리하는 패턴. 상태 변화가 발생할 때마다 대상 객체가 직접 관찰자에게 통지하도록 한다.

```mermaid
graph LR
    A[주체] --> B("통보 객체(Observer)") & C("통보 객체(Observer)") & D("통보 객체(Observer)")
```

### 사용 시기
1. **객체 간의 1:N 의존 관계가 존재할 때**: 한 객체(Subject)의 상태가 변경되면 이에 의존하는 여러 객체(Observer)들이 자동으로 갱신되어야 하는 경우에 사용.
2. **객체 간의 결합도를 낮춰야 할 때**: Subject는 Observer의 구체적인 구현 클래스를 알 필요 없이 인터페이스만 알면 되므로, 느슨한 결합(Loosely Coupled)을 유지할 수 있다.
3. **이벤트 주도(Event-Driven) 시스템 설계 시**: GUI 프레임워크의 이벤트 핸들러나 모델-뷰-컨트롤러(MVC) 아키텍처에서 모델(Model)의 변경 사항을 뷰(View)에 반영할 때 주로 활용.

### 비유
한 구독자가 유튜브 채널을 알림 설정을 해놓으면 채널의 새로운 동영상이 업로드될 때 통지를 받는다.

### 사용 예시

```java
import java.util.ArrayList;
import java.util.List;

// 1. Observer (관찰자 인터페이스)
public interface Observer {
    void update(String news);
}

// 2. Subject (주제 인터페이스)
public interface Subject {
    void attach(Observer observer);
    void detach(Observer observer);
    void notifyObservers();
}

// 3. Concrete Subject (구체적인 주제 클래스)
public class NewsPublisher implements Subject {
    private List<Observer> observers = new ArrayList<>();
    private String latestNews;

    @Override
    public void attach(Observer observer) {
        observers.add(observer);
    }

    @Override
    public void detach(Observer observer) {
        observers.remove(observer);
    }

    @Override
    public void notifyObservers() {
        for (Observer observer : observers) {
            observer.update(latestNews);
        }
    }

    // 상태 변경 및 통지 트리거
    public void publishNews(String news) {
        this.latestNews = news;
        System.out.println("--- 뉴스 발행: " + news + " ---");
        notifyObservers();
    }
}

// 4. Concrete Observers (구체적인 관찰자 클래스들)
public class EmailSubscriber implements Observer {
    private String name;

    public EmailSubscriber(String name) {
        this.name = name;
    }

    @Override
    public void update(String news) {
        System.out.println(name + "님에게 이메일 전송됨: " + news);
    }
}

public class SMSSubscriber implements Observer {
    private String name;

    public SMSSubscriber(String name) {
        this.name = name;
    }

    @Override
    public void update(String news) {
        System.out.println(name + "님에게 SMS 전송됨: " + news);
    }
}

// 5. Client Code (클라이언트 실행)
public class Main {
    public static void main(String[] args) {
        NewsPublisher publisher = new NewsPublisher();

        Observer emailSub = new EmailSubscriber("UserA");
        Observer smsSub = new SMSSubscriber("UserB");

        // 구독자 등록
        publisher.attach(emailSub);
        publisher.attach(smsSub);

        // 상태 변경에 따른 자동 알림 발생
        publisher.publishNews("새로운 디자인 패턴 가이드 출시");
        // 출력:
        // --- 뉴스 발행: 새로운 디자인 패턴 가이드 출시 ---
        // UserA님에게 이메일 전송됨: 새로운 디자인 패턴 가이드 출시
        // UserB님에게 SMS 전송됨: 새로운 디자인 패턴 가이드 출시

        // 구독자 해지 후 새로운 뉴스 발행
        publisher.detach(smsSub);
        publisher.publishNews("옵서버 패턴 적용 사례");
        // 출력:
        // --- 뉴스 발행: 옵서버 패턴 적용 사례 ---
        // UserA님에게 이메일 전송됨: 옵서버 패턴 적용 사례
    }
}
```
