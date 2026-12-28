---
title: "SOLID 객체지향 설계 원칙"
date: 2026-05-04T09:00:00+09:00
draft: false
categories: ["Software Engineering"]
tags: ["SOLID", "OOP", "Software Engineering", "Java", "Python"]
summary: "객체지향 설계의 5대 원칙인 SRP, OCP, LSP, ISP, DIP의 의미와 나쁜 예·좋은 예 코드 사례를 함께 정리합니다."
---

- 객체지향의 설계원칙인 SOLID에 대해 조사하고 정리한 자료.
- **구체적인 설계 사례를 통해 각각의 원칙의 의미를 명확하고 쉽게 이해하는 것에 초점을 맞추어 작성.**

- SRP (Single Responsibility Principle)
- OCP (Open/Closed Principle)
- LSP (Liskov Substitution Principle)
- ISP (Interface Segregation Principle)
- DIP (Dependency Inversion Principle)

### 참고 자료
- [Single Responsibility in SOLID Design Principle - GeeksforGeeks](https://www.geeksforgeeks.org/system-design/single-responsibility-in-solid-design-principle/)
- [위키독스 - SOLID 원칙](https://wikidocs.net/347333)
- [Open–closed principle - Wikipedia](https://en.wikipedia.org/wiki/Open%E2%80%93closed_principle)
- [Liskov Substitution Principle - Nesoy Blog](https://nesoy.github.io/blog/Liskov-Substitution-Principle)
- [ISP - Huisam Blog](https://huisam.tistory.com/entry/ISP)
- [인터페이스 분리 원칙 - 위키백과](https://ko.wikipedia.org/wiki/%EC%9D%B8%ED%84%B0%ED%8E%98%EC%9D%B4%EC%8A%A4_%EB%B6%84%EB%A6%AC_%EC%9B%90%EC%B9%99)
- [Dependency inversion principle - Wikipedia](https://en.wikipedia.org/wiki/Dependency_inversion_principle)

## SOLID 원칙을 지향하면 얻게 되는 이점
1. 복잡한 문제를 작고 관리 가능한 조각들로 나눌 수 있음.
2. 코드에 대한 의존성을 감소시킴으로써 미래에 어떤 코드들이 변경되었을 때 다른 코드들에 영향을 미치지 않게 한다.
3. 강하게 서로 연결되어 있는 코드들을 느슨하고, 유연하고 유지보수가 용이하게 바꿔준다.

각 원칙은 독립된 규칙처럼 보이지만, 실제로는 "변화에 강한 코드"라는 공통 목표를 다섯 각도에서 본 것이다. 코드가 잘못 짜여 있을 때 SOLID 중 하나 이상이 어김없이 깨져 있다.

## SRP (Single Responsibility Principle)

1. 클래스 또는 메서드가 변경될 때에는 오로지 한 가지 이유가 있어야 한다.
2. 클래스 또는 메서드는 오로지 한 가지 책임을 갖는다.

프로그램을 설계할 때 모든 기능을 하나의 코드에 넣지 않는다. 코드를 복잡하게 만들고 유지보수하기가 어려워진다. 또한 이렇게 프로그램을 작성할 경우 다른 기능에 영향을 미칠 가능성도 높아지며 기능을 수정할 때 조정하기가 어렵게 된다.

"책임"은 "변경되어야 할 이유"로 바꿔 읽으면 명확해진다. 한 클래스에 변경 이유가 여러 개라면 책임이 섞여 있다는 신호다.

```python
# 나쁜 예: User가 자기 정보 + DB 저장 + 이메일 발송까지 떠안음
class User:
    def __init__(self, name, email):
        self.name = name
        self.email = email

    def save_to_db(self):
        # DB 저장 로직
        ...

    def send_welcome_email(self):
        # SMTP 발송 로직
        ...

# 좋은 예: 책임을 셋으로 분리
class User:
    def __init__(self, name, email):
        self.name = name
        self.email = email

class UserRepository:
    def save(self, user):
        # DB 저장 로직
        ...

class EmailService:
    def send_welcome(self, user):
        # SMTP 발송 로직
        ...
```

## OCP (Open/Closed Principle)
*"software entities (classes, modules, functions, etc.) should be open for extension, but closed for modification"*

새로운 요구사항이 생길 때 기존 코드는 건드리지 않고 새 코드만 더해 해결할 수 있다면 OCP를 지킨 것이다. 다형성과 추상화를 활용해 변화 가능성이 있는 부분을 인터페이스 뒤로 숨긴다.

- 이 원칙을 지킬 경우
  1. 기존 코드에 버그가 생기는 위험을 줄일 수 있다.
  2. 애플리케이션의 유지보수와 확장을 더 쉽게 할 수 있다.
  3. 명확하고 변경에 강하며 재사용 가능한 설계를 유도한다.

```python
# 나쁜 예: 결제 수단이 늘 때마다 process()를 수정해야 함
def process(payment_type, amount):
    if payment_type == "card":
        # 카드 결제 처리
        ...
    elif payment_type == "bank":
        # 계좌이체 처리
        ...
    elif payment_type == "kakao_pay":
        # 카카오페이 처리
        ...
    # 새 결제 수단이 생길 때마다 여기에 분기 추가

# 좋은 예: 추상화 + 다형성으로 확장
from abc import ABC, abstractmethod

class Payment(ABC):
    @abstractmethod
    def pay(self, amount):
        ...

class CardPayment(Payment):
    def pay(self, amount):
        # 카드 결제
        ...

class BankPayment(Payment):
    def pay(self, amount):
        # 계좌이체
        ...

def process(payment: Payment, amount):
    payment.pay(amount)
```

## LSP (Liskov Substitution Principle)
자식 클래스는 최소한 자신의 부모 클래스에서 가능한 행위는 수행할 수 있어야 한다.
서브 클래스의 오버라이드된 메서드는 동일 입력 파라미터 값을 수퍼 클래스의 메서드의 것으로 받아들여야 한다.
LSP가 깨지게 되면, 1. 조건절 분기 증가. 2. 다형성 붕괴. 3. 코드 확장 시 버그 발생하여 OCP도 같이 무너진다.

```java
class Rectangle {
    private int width;
    private int height;

    public void setHeight(int height) {
        this.height = height;
    }

    public int getHeight() {
        return this.height;
    }

    public void setWidth(int width) {
        this.width = width;
    }

    public int getWidth() {
        return this.width;
    }

    public int area() {
        return this.width * this.height;
    }
}

class Square extends Rectangle {
    @Override
    public void setHeight(int value) {
        this.width = value;
        this.height = value;
    }

    @Override
    public void setWidth(int value) {
        this.width = value;
        this.height = value;
    }
}

class Test {
    static boolean checkAreaSize(Rectangle r) {
        r.setWidth(5);
        r.setHeight(4);

        if (r.area() != 20) { // Error Size
            return false;
        }

        return true;
    }

    public static void main(String[] args) {
        Test.checkAreaSize(new Rectangle()); // true
        Test.checkAreaSize(new Square()); // false
    }
}
```

위의 예제는 LSP를 위반한 케이스로, 자식 클래스 `Square`가 부모 클래스 `Rectangle`의 `area()` 기능을 제대로 하지 못하고 있는 경우이다.

## ISP (Interface Segregation Principle)
클라이언트가 자신이 이용하지 않는 메서드에 의존하지 않아야 한다는 원칙.
큰 덩어리의 인터페이스들을 구체적이고 작은 단위로 분리시킴으로써 클라이언트들이 꼭 필요한 메서드들만 이용할 수 있게 한다. 이와 같은 작은 단위들을 역할 인터페이스라고도 부른다.
ISP를 통해 내부 의존성을 약화시켜 리팩토링, 수정, 재배포를 쉽게 할 수 있다.

예를 들어 갤럭시1이라는 객체에 전화, MP3, 인터넷 기능이 존재했다. 버전이 업그레이드하면서 갤럭시2를 출시했는데 MP3가 빠지고 동영상 기능이 들어가서 전화, 동영상, 인터넷 기능만 존재하게 됐다.

```java
public interface SmartPhone {
    String telephone();
    String mp3();
    String internet();
}

public class Galaxy1 implements SmartPhone {
    @Override
    public String telephone() {
        return "ring ring";
    }
    @Override
    public String mp3() {
        return "play mp3";
    }
    @Override
    public String internet() {
        return "connect complete!";
    }
}

public class Galaxy2 implements SmartPhone {
    @Override
    public String telephone() {
        return "ring ring";
    }
    @Override
    public String mp3() {
        return "play mp3";
    }
    @Override
    public String internet() {
        return "connect complete!";
    }
    public String video() {
        return "play video";
    }
}
```

이미 갤럭시2는 `SmartPhone` 인터페이스에 의존하고 있다. 이럴 때 인터페이스를 분리하면 갤럭시1과 갤럭시2에 다중 구현이 가능해져 좀 더 명확하게 설계할 수 있다.

```java
public interface SmartPhone {
    String telephone();
    String internet();
}

public interface Galaxy1Function {
    String mp3();
}

public interface Galaxy2Function {
    String video();
}

public class Galaxy1 implements SmartPhone, Galaxy1Function {
    @Override
    public String telephone() {
        return "ring ring";
    }
    @Override
    public String mp3() {
        return "play mp3";
    }
    @Override
    public String internet() {
        return "connect complete!";
    }
}

public class Galaxy2 implements SmartPhone, Galaxy2Function {
    @Override
    public String telephone() {
        return "ring ring";
    }
    @Override
    public String internet() {
        return "connect complete!";
    }
    public String video() {
        return "play video";
    }
}
```

ISP를 준수하여 코드를 작성하니 클래스의 책임을 줄이고 불필요한 기능에 의존하지 않게 되어 확장성에 용이하게 되었다.

## DIP (Dependency Inversion Principle)
느슨하게 결합된 소프트웨어 모듈에 대한 구체적 설계 원칙. 이 원칙을 따를 시 고수준, 정책 설정 모듈에서 저수준 의존성 모듈로 만들어진 기존의 의존 관계는 뒤집히고 저수준 모듈의 세부 구현 사항에 영향을 받지 않는 고수준 모듈로 만드는 것이다.
1. 고수준 모듈은 저수준 모듈에서 임포트하지 않는다. 고수준 모듈과 저수준 모듈 둘 다 추상화(예를 들어, 인터페이스)에 의존한다.
2. 추상화는 구현체에 의존하지 않는다. 구현체는 추상화에 의존한다.

```java
class OrderService {
    private MySQLDatabase db = new MySQLDatabase();

    void save() {
        db.insert();
    }
}
```

위 코드의 문제점은 `OrderService`가 `MySQL`에 직접 의존하고 있어 DB 변경 시 코드 수정이 필요하다는 것이다. (강한 결합)

```java
interface Database {
    void insert();
}

class MySQLDatabase implements Database {
    public void insert() {}
}

class OrderService {
    private Database db;

    public OrderService(Database db) {
        this.db = db;
    }

    void save() {
        db.insert();
    }
}
```

예를 들어, 위 코드는 `MySQLDatabase`가 `Database`에 의존한다. 즉 세부사항이 추상화에 의존한다. 의존 방향이 구체 → 추상으로 역전되었다.
이를 통해 결합도가 감소하여 코드 변경 시 상위 로직에 영향을 줄일 수 있고, 새로운 기능이 추가될 경우 기존 코드 수정이 없어진다.
