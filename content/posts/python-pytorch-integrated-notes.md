---
title: "Python & PyTorch 핵심 개념 통합 정리"
date: 2026-12-27T09:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["Python", "PyTorch", "Deep Learning", "Quantization", "PTQ"]
summary: "Java와 비교해 이해하는 Python 핵심 문법(데코레이터, 컨텍스트 매니저, 생성자, 가변 인자, __call__)과 PyTorch 실전 개념(nn.Module, 텐서, 난수 생성, QConfig/Observer, PTQ 백엔드)을 정리합니다."
math: true
---

KD-PTQ(Knowledge Distillation + Post-Training Quantization) 실험 프로젝트의 소스코드 분석 및 학습 과정에서 정리한 Python·PyTorch 핵심 개념 통합 노트입니다.

---

## 1. Python 핵심 문법 (Java와 비교)

### 1.1 데코레이터 (`@`) vs 자바 애노테이션
- **자바 애노테이션 (`@Override`, `@Transactional` 등):** 기본적으로 코드에 붙이는 메타데이터(표식)입니다. 실행 동작을 바꾸려면 컴파일러나 Spring AOP 같은 외부 프레임워크가 개입해야 합니다.
- **파이썬 데코레이터 (`@torch.no_grad()`):** 언어 차원에서 함수를 다른 함수로 감싸(Wrapping) 바꿔치기하는 실행 문법입니다.
- `data_gpu.py`의 `@torch.no_grad()` 데코레이터는 메서드 본문 전체를 `with torch.no_grad():`로 감싼 것과 동일하게 동작합니다.

```python
@torch.no_grad()
def augment(self, x: torch.Tensor) -> torch.Tensor:
    ...

# 위 코드는 아래와 동일하게 동작
def augment(self, x: torch.Tensor) -> torch.Tensor:
    with torch.no_grad():
        ...
```

### 1.2 `with` 키워드 (컨텍스트 매니저)
- 특정 블록의 시작과 끝에서 준비·정리 작업을 자동으로 처리해 주는 문법입니다.
- 자바의 <strong><code>try-with-resources</code></strong>와 비슷하며, 내부적으로 `try ... finally`를 간결하게 표현한 것입니다.
  - 블록 진입 시: `__enter__()` 실행 (열기, 설정 변경, 락 획득 등)
  - 블록 종료 시: `__exit__()` 실행 (닫기, 설정 복원, 락 해제 등 — **예외가 발생해도 무조건 실행**)

```python
# 1) 리소스 정리 (자바 try-with-resources와 동일)
with open("data.txt", "r") as f:
    text = f.read()
# 블록 종료 시 f.close() 자동 호출

# 2) 상태를 일시적으로 바꿨다가 원상 복구
with torch.no_grad():   # 진입: 자동 미분 끄기
    out = model(x)
# 종료: 자동 미분 상태를 원래대로 자동 복구
```

### 1.3 클래스 생성자: `__new__` vs `__init__`, `self`, 기본값 인자

Python에서 클래스를 호출(`MyClass()`)하면 **원칙적으로 해당 클래스의 인스턴스가 반환**되지만, 내부적으로는 두 단계를 거쳐 결정됩니다.

1. **`__new__(cls, ...)`:** 메모리에 새 객체를 생성하고 **반환**합니다.
2. **`__init__(self, ...)`:** `__new__`가 반환한 객체를 `self`로 받아 속성을 초기화합니다. (`None` 이외의 값을 반환하면 `TypeError` 발생)

- **예외 상황:** 실제 인스턴스 생성을 담당하는 **`__new__` 메서드를 오버라이딩**하면 기존 인스턴스를 재사용(싱글톤, 캐싱)하거나 **전혀 다른 타입의 객체**를 반환할 수 있습니다. (이 경우 `__init__`은 자동 호출되지 않습니다.)

`data_gpu.py`의 `GPUAugmenter.__init__` 정의와 `sanity_check.py`의 호출부 비교:

```python
# 정의 (매개변수 6개)
def __init__(self, mean, std, device, size: int = 32, pad: int = 4):

# 호출 (인자 3개)
augmenter = GPUAugmenter(mean=CIFAR10_MEAN, std=CIFAR10_STD, device=device)
```

- **`self`:** 자바의 `this`와 같은 역할입니다. 정의할 때는 첫 번째 매개변수로 명시해야 하지만, 호출할 때는 파이썬이 생성된 인스턴스를 자동으로 넘깁니다.
- **기본값 인자 (`size: int = 32`, `pad: int = 4`):** 자바처럼 생성자를 여러 개 오버로딩(Overloading)하는 대신, 기본값을 지정해 생략할 수 있게 합니다. 다른 값이 필요할 때만 명시적으로 넘기면 됩니다.

### 1.4 함수 인자의 `*`, `**`, 단독 `*`, 타입 힌트 `|`

함수 정의부와 호출부 중 어디에 쓰느냐에 따라 <strong>패킹(Packing)</strong>과 <strong>언패킹(Unpacking)</strong>으로 동작이 반대가 됩니다.

#### ① 함수 정의부 (Packing: 여러 인자를 하나로 묶음)
- **`*args` / `*size`:** 정해지지 않은 개수의 **위치 인자**들을 순서대로 **`tuple`** 하나로 묶어 받습니다. (자바의 가변 인자 `int...`와 유사)
  - 예: `torch.rand(16, 3, 32, 32, device=device)` → `size = (16, 3, 32, 32)`
  - (`torch.rand`는 `torch.rand((B, 1, 1, 1), ...)`처럼 튜플 하나를 넘기는 방식도 별도로 지원합니다.)
- **`**kwargs`:** `key=value` 형태의 **키워드 인자**들을 <strong><code>dict</code></strong>로 묶어 받습니다.

#### ② 함수 호출부 (Unpacking: 묶인 컬렉션을 풀어서 전달)
- **`*iterable`:** 리스트, 튜플, 세트 등 반복 가능 객체의 요소를 하나씩 풀어 개별 **위치 인자**로 전달합니다.
- **`**mapping`:** 딕셔너리의 키-값 쌍을 풀어 `key=value` 형태의 개별 **키워드 인자**로 전달합니다.

```python
def add(a, b, c):
    return a + b + c

nums = [10, 20, 30]
print(add(*nums))        # add(10, 20, 30)과 동일 -> 60

data = {"a": 1, "b": 2, "c": 3}
print(add(**data))       # add(a=1, b=2, c=3)과 동일 -> 6
```

#### ③ 단독 `*` (키워드 전용 인자 강제)와 타입 힌트 `|`
- **단독 `*` (이름 없는 `*`):** 인자가 아니라 **문법적 구분선**입니다. `*` 뒤에 오는 모든 매개변수는 반드시 `이름=값` 형태(키워드 인자)로만 전달하도록 강제합니다.
- 옵션 인자가 많을 때 `randint(0, 10, (64,), None, None, "cuda", True)`처럼 순서대로 넘기면 무슨 값인지 헷갈리고 실수하기 쉬우므로, **`*` 뒤의 옵션은 무조건 이름을 적도록 강제**해 가독성과 안전성을 높입니다.

실제 `torch.randint` 시그니처:

```python
def randint(
    low: int,
    high: int,
    size: _size,
    *,
    generator: Generator | None = None,
    dtype: dtype | None = None,
    device: DeviceLikeType | None = None,
    requires_grad: bool = False,
    pin_memory: bool = False
) -> Tensor
```

```python
# (O) low, high, size는 순서대로, * 뒤의 device는 이름으로 전달
torch.randint(0, 10, (64,), device="cuda")

# (X) * 뒤의 generator, dtype을 순서(위치)로 전달하면 TypeError 발생
torch.randint(0, 10, (64,), None, torch.int64)
```

- **타입 힌트 `|`:** 파이썬 타입 힌트에서 `|`는 "또는(OR)"을 뜻합니다. (예: `Generator | None`, `Tensor | None`)

### 1.5 매직 메서드 `__call__`과 함수 변수 대입

파이썬에서는 클래스에 `__call__` 메서드가 정의되어 있으면 인스턴스 자체를 함수처럼 `객체(...)` 형태로 호출할 수 있습니다.

`torch/nn/modules/module.py` 1918번 줄의 구문:

```text
__call__ : Callable[..., Any] = _wrapped_call_impl
  │              │                      │
  │              │                      └─ 실제 대입할 함수 (1775번 줄에 정의됨)
  │              └─ 타입 힌트: "아무 인자(...)나 받아서 아무 타입(Any)이나 반환하는 호출 가능 객체"
  └─ 메서드 이름
```

파이썬의 `이름: 타입힌트 = 값` 문법이며, 함수도 변수에 대입할 수 있으므로 `_wrapped_call_impl` 함수를 `__call__`에 직접 연결한 것입니다.

```python
# 사실상 아래와 같은 의미
def __call__(self, *args, **kwargs):
    return self._wrapped_call_impl(*args, **kwargs)
```

---

## 2. PyTorch 핵심 개념

### 2.1 신경망 모듈 (`torch.nn` vs `torch.nn.functional`)

`torch.nn`은 신경망(Neural Network)을 구축하고 학습하는 데 필요한 기본 구성 요소를 클래스 형태로 제공하는 핵심 모듈입니다.

| 분류 | 주요 클래스 예시 | 역할 |
| :--- | :--- | :--- |
| **기본 클래스** | `nn.Module` | 모든 신경망 모델과 계층이 상속받는 최상위 클래스. 파라미터 관리, GPU 이동(`.to()`), 학습/평가 모드 전환(`.train()`, `.eval()`) 제공 |
| **계층 (Layers)** | `nn.Linear`, `nn.Conv2d`, `nn.LSTM`, `nn.BatchNorm2d` | 선형 변환, 합성곱, 순환 신경망, 정규화 등 학습 가능한 가중치를 포함한 연산 단위 |
| **활성화 함수** | `nn.ReLU`, `nn.Sigmoid`, `nn.GELU`, `nn.Softmax` | 신경망에 비선형성을 부여하는 함수 |
| **손실 함수** | `nn.MSELoss`, `nn.CrossEntropyLoss`, `nn.BCELoss` | 모델의 예측값과 실제 정답 간의 오차를 계산 |
| **컨테이너** | `nn.Sequential`, `nn.ModuleList`, `nn.ModuleDict` | 여러 계층을 순차적 또는 리스트/딕셔너리 형태로 묶어 관리 |
| **파라미터** | `nn.Parameter` | `nn.Module` 내부에 할당 시 자동으로 학습 대상(`requires_grad=True`)으로 등록되는 텐서 래퍼 |

#### `torch.nn` vs `torch.nn.functional` (`F`)
- **`torch.nn` (클래스 기반):** 객체 생성 시 가중치(상태)를 내부에 저장하고 관리하므로 학습 파라미터가 있는 계층에 주로 사용합니다.
- **`torch.nn.functional` (함수 기반):** 상태를 저장하지 않는 순수 함수 형태로, 학습 파라미터가 없는 연산(`F.relu`, `F.max_pool2d` 등)에 주로 사용합니다.

### 2.2 `nn.Module` 호출 구조 (`kd_fn(...)` → `forward()`)

`sanity_check.py`에서 `DistillationLoss` 인스턴스인 `kd_fn`을 함수처럼 `kd_fn(student_logits, teacher_logits, labels)`로 호출해도 `losses.py`의 `forward()`가 실행되는 이유:

1. 파이썬에서 `__call__`이 정의된 클래스의 인스턴스는 함수처럼 호출할 수 있습니다.
2. `DistillationLoss`는 `nn.Module`을 상속합니다.
3. 호출 흐름:
   ```text
   kd_fn(student_logits, teacher_logits, labels)
     └─▶ nn.Module.__call__ (= _wrapped_call_impl)
           └─▶ _call_impl(*args, **kwargs)
                 └─▶ forward_call = self.forward   # 오버라이딩된 자식의 forward 선택
                       └─▶ DistillationLoss.forward(student_logits, teacher_logits, labels)
   ```
4. `_call_impl` 안에서 실행되더라도 **`self`는 `DistillationLoss` 인스턴스**이므로, 자바의 메서드 오버라이딩(다형성 / 템플릿 메서드 패턴)과 똑같이 자식이 재정의한 `forward()`가 호출됩니다.

> **표준 규칙:** `forward()`를 직접 호출하면 `nn.Module.__call__`이 처리하는 Hook, 양자화 Observer 등의 내부 기능이 건너뛰어지므로, 항상 `model(x)`, `kd_fn(...)`처럼 객체 자체를 호출해야 합니다.

### 2.3 텐서 형태 (`torch.Tensor.shape`)
- 텐서의 각 차원별 크기를 튜플 형태로 담고 있는 속성(`torch.Size` 타입)입니다. (`x.size()` 메서드와 동일한 결과)
- 자바의 다차원 배열(예: `float[16][3][32][32]`)에 대응됩니다.
- 이미지 텐서는 보통 `NCHW` / `(B, C, H, W)` 순서를 따르며, 파이썬 언패킹으로 한 번에 변수에 담을 수 있습니다.

```python
B, C, H, W = x.shape   # 예: (16, 3, 32, 32)
# B: 배치 크기(샘플 수), C: 채널(RGB), H: 높이, W: 너비
```

### 2.4 난수 텐서 생성 (`torch.rand`, `torch.randn`, `torch.randint`)

지정한 크기(shape)의 텐서를 무작위 난수로 채워 생성하는 함수들로, **확률 분포**와 **자료형**에 차이가 있습니다.

| 구분 | `torch.rand` | `torch.randn` | `torch.randint` |
| :--- | :--- | :--- | :--- |
| **값의 종류 (`dtype`)** | 실수 (`float32`) | 실수 (`float32`) | 정수 (`int64`) |
| **확률 분포** | **균등 분포** (Uniform) | **표준 정규 분포** ($\mathcal{N}(0, 1)$) | **균등 분포** (Uniform) |
| **값의 범위** | $[0, 1)$ (0 이상 1 미만) | $(-\infty, +\infty)$ (이론상 제한 없음) | `[low, high)` (`low` 이상 `high` 미만) |
| **평균($\mu$) / 분산($\sigma^2$)** | 평균 $0.5$, 분산 $1/12$ | 평균 $0$, 분산 $1$ | 범위에 따라 결정 |
| **특징** | 범위 내 모든 값이 나올 확률이 동일 | $0$에 가까울수록 나올 확률이 높음 (약 68%가 $[-1, 1]$ 구간) | 지정한 범위에서 무작위 정수 샘플링 |
| **주요 용도 / 프로젝트 예시** | 확률적 마스킹(Dropout 등), 특정 범위 샘플링, 정규화 전 이미지 픽셀 모사 | 가중치 초기화, 가우시안 노이즈 추가, 정규화된 더미 입력 (`torch.randn(4, 3, 32, 32, device=device)`) | 가짜 라벨 생성 (`torch.randint(0, 10, (64,))` — 0~9 라벨 64개) |

- **관련 메서드:**
  - `torch.rand_like(input)` / `torch.randn_like(input)`: 기존 텐서와 동일한 크기(`shape`), `dtype`, `device`를 가진 난수 텐서를 생성합니다.
- **참고:** `(64,)`는 요소가 1개인 파이썬 튜플 표기이므로 뒤에 쉼표(`,`)를 붙여야 합니다.

#### 왜 `torch.randn(32, 3, 32, 32)`가 "더미 이미지"가 되는가?

실제로 눈으로 볼 수 있는 그림(고양이·자동차 등)을 만드는 것이 아니라, **신경망(PyTorch 모델)이 "이미지 배치"로 인식하는 형식(모양 + 값의 범위)을 그대로 흉내 낸 숫자 배열**이기 때문입니다.

1. **모양(Shape)이 이미지 32장의 구조와 같다: `(32, 3, 32, 32)`**
   - 컴퓨터와 딥러닝 모델 입장에서 컬러 이미지 1장은 픽셀마다 R, G, B 밝기 숫자가 담긴 3차원 배열입니다.
   - PyTorch 이미지 모델(`nn.Conv2d` 등)은 입력을 항상 `(N, C, H, W)` 순서의 4차원 텐서로 받기로 약속되어 있습니다. (자바로 치면 `float[32][3][32][32]` 배열)

| 축 | 값 | 의미 |
| :--- | :---: | :--- |
| **`N` (Batch)** | `32` | 이미지 **32장** 묶음 |
| **`C` (Channel)** | `3` | 색상 채널 **3개** (R, G, B) |
| **`H` (Height)** | `32` | 이미지 세로 **32픽셀** |
| **`W` (Width)** | `32` | 이미지 가로 **32픽셀** |

   - 즉, `(32, 3, 32, 32)`는 CIFAR-10 같은 32×32 컬러 이미지 32장과 구조가 완전히 같습니다.

2. **값의 분포가 "정규화된 이미지"와 비슷하다: `randn`**
   - 눈으로 그려보면 무작위 노이즈이지만, 실제 이미지도 `0~255` 픽셀을 그대로 넣지 않고 `(x - mean) / std`로 <strong>정규화(평균 0, 표준편차 1 근처)</strong>해 입력합니다.
   - `torch.randn`이 생성하는 값도 평균 0, 표준편차 1의 표준 정규분포($\mathcal{N}(0, 1)$)를 따르므로, 전처리된 실제 이미지 배치와 크기·자료형(`float32`)·값의 스케일이 거의 같습니다.

3. **활용 목적**
   - `sanity_check.py` 같은 테스트 코드에서 정확도를 측정하려는 것이 아니라, **디스크에서 실제 데이터를 불러오지 않고도 입출력 차원 일치, GPU 이동, 손실 계산, 양자화가 에러 없이 동작하는지 빠르게 검증**하기 위해 사용합니다.

### 2.5 자동 미분 비활성화 (`@torch.no_grad()` / `with torch.no_grad():`)

PyTorch는 학습 시 역전파(Backpropagation)를 위해 연산 그래프(Computation Graph)를 기록하고 중간 텐서를 메모리에 보관합니다.

`torch.no_grad()` 구간에서는:
1. 연산 그래프를 생성하지 않습니다 (자동 미분 추적 중지).
2. GPU 메모리(VRAM)를 절약하고 연산 속도가 빨라집니다.

`data_gpu.py`에서 `augment`, `normalize_only`에 붙어 있는 이유:
- 이미지 증강(`flip`, `F.pad`, `torch.gather`)과 정규화(`(x - mean) / std`)는 학습 대상이 아니라 입력 데이터 가공입니다.
- 중간 배치 텐서(`x_flipped`, `x_pad`, `x_crop_h`, `x_aug`)가 연산 그래프에 잡혀 VRAM과 연산 시간을 낭비하는 것을 막고, 역전파 그래프가 모델 첫 레이어부터만 만들어지도록 분리합니다.

### 2.6 장치 이동 (`model.to(device)` / `.cpu()`)
- 모델(`nn.Module`)의 모든 파라미터(가중치·편향)와 버퍼(예: BatchNorm 통계량)를 지정한 장치(CPU/GPU)로 이동합니다. (필요 시 자료형 변환도 가능)
- PyTorch는 **모델과 입력 텐서가 반드시 같은 장치에 있어야** 연산할 수 있습니다 (`RuntimeError` 방지).
- **모델의 `.to()`:** 제자리(in-place)에서 이동하고 자기 자신을 반환하므로 `build_model(...).to(device)`처럼 체이닝할 수 있습니다.
- **텐서의 `.to()`:** 복사본을 새로 반환하므로 `x = x.to(device)`처럼 다시 변수에 받아야 합니다.
- `.cpu()`는 `.to("cpu")`의 축약형입니다.

### 2.7 평가 모드와 자동 미분 중지 비교 (`model.eval()` vs `torch.no_grad()`)

| 항목 | `model.eval()` | `torch.no_grad()` |
| :--- | :--- | :--- |
| **역할** | 레이어 동작 방식을 평가/추론 모드로 전환 (기본값: `train`) | 자동 미분(Autograd) 추적 중지 |
| **영향 대상** | Dropout(끄지 않고 전체 사용), BatchNorm(저장된 통계량 고정) | 연산 그래프 생성, 중간 텐서 메모리, 연산 속도 |

서로 다른 역할을 하므로 추론/검증 시에는 **항상 두 개를 세트로 사용**합니다.

```python
model.eval()
with torch.no_grad():
    out = model(dummy_input)
```

### 2.8 데이터 로딩 (`TensorDataset` & `DataLoader`)

- **`TensorDataset(x, y)`:** 입력 텐서와 라벨 텐서를 첫 번째 차원(샘플 수) 기준으로 1:1 매칭해 하나의 데이터셋으로 묶는 컨테이너입니다.
- **`torch.utils.data.DataLoader`:** 함수가 아니라 **클래스**로, 전체 데이터셋(`Dataset`)을 지정한 `batch_size`씩 쪼개 하나씩 꺼내 쓸 수 있게 해 주는 배치 공급기(이터러블)입니다.
  - 주요 기능: 미니배치 분할(`batch_size`), 셔플(`shuffle=True`), 병렬 로딩(`num_workers`)

```python
test_x = torch.randn(32, 3, 32, 32)
test_y = torch.randint(0, 10, (32,))
test_loader = DataLoader(TensorDataset(test_x, test_y), batch_size=16)
```

#### 라인별 상세 분석
1. **`test_x = torch.randn(32, 3, 32, 32)`**
   - 결과: 표준 정규 분포 난수로 채워진 `torch.float32` 텐서 (`shape: (32, 3, 32, 32)`)
   - 인자 의미 (`NCHW` 관례): 샘플 수 `32`개, 색상 채널 `3`개(RGB), 세로 `32`픽셀, 가로 `32`픽셀
2. **`test_y = torch.randint(0, 10, (32,))`**
   - 결과: `0` 이상 `10` 미만(`0`~`9`)의 정수 난수로 채워진 1차원 `torch.int64` 텐서 (`shape: (32,)`)
   - 인자 의미: 최솟값 `0`(포함), 최댓값 `10`(미포함), 크기 `(32,)` (32개 이미지에 대응하는 정답 레이블)
3. **`test_loader = DataLoader(TensorDataset(test_x, test_y), batch_size=16)`**
   - 결과: 데이터를 지정한 배치 단위로 순회할 수 있는 `DataLoader` 이터러블 객체
   - `TensorDataset(test_x, test_y)`: 입력(`test_x`)과 정답(`test_y`)을 샘플 수 32개 기준으로 1:1 매칭하여 묶음
   - `DataLoader(..., batch_size=16)`: 32개 데이터를 16개씩 나누므로 순회(`for x, y in test_loader:`) 시 총 **2번**의 배치(`(16, 3, 32, 32)`와 `(16,)`)를 반환

### 2.9 양자화 설정과 관찰자 (`QConfig` & `Observer`)

`ptq.py`에서 `QConfig`와 `Observer`는 <strong>FP32(32비트 실수) 모델을 INT8(8비트 정수)로 바꾸기 위한 "양자화 규칙서"와 "값 범위 측정기"</strong>입니다.

실수를 8비트 정수(256단계)로 압축하려면 각 텐서의 값 범위를 파악해 실수 ↔ 정수 변환 공식에 들어가는 <strong><code>scale</code>(눈금 간격)</strong>과 <strong><code>zero_point</code>(0의 위치)</strong>를 계산해야 하며, 이 과정을 담당합니다.

#### ① `QConfig()` — 양자화 설정서(레시피)
`QConfig(activation=..., weight=...)`는 신경망의 두 양자화 대상을 **어떤 규칙으로 측정·변환할지 한 쌍으로 묶어 두는 설정 객체**입니다.
- **`activation`**: 레이어를 통과하며 실시간으로 흐르는 입력/중간 출력 텐서(활성화 값)의 양자화 규칙
- **`weight`**: 레이어 내부에 저장된 학습 가중치 파라미터의 양자화 규칙

만든 `qconfig`를 `get_default_qconfig_mapping(backend).set_global(qconfig)`로 넘기면 모델 전체 레이어에 공통 적용됩니다.

#### ② `Observer` — 텐서 값의 분포를 기록하는 측정기
`Observer`는 지나가는 텐서의 통계량(최솟값·최댓값, 분포 등)을 관찰하고 기록하는 모듈입니다. `ptq.py`의 `apply_ptq_fx()`에서는 다음 3단계로 동작합니다.

1. **`prepare_fx(...)` (Observer 삽입):** `QConfig`에 지정한 Observer들을 각 레이어의 입출력·가중치 자리에 자동으로 부착합니다.
2. **캘리브레이션 (`for batch_x, _ in calib_loader: prepared_model(batch_x.cpu())`):** 실제 샘플 데이터를 모델에 흘려보내면 부착된 Observer들이 값의 범위를 측정·누적합니다. (`2.2`의 표준 규칙대로 `forward()`를 직접 부르지 않고 `model(x)`로 호출해야 Observer가 동작합니다.)
3. **`convert_fx(...)` (INT8 변환):** 기록된 통계량으로 `scale`과 `zero_point`를 확정하고, FP32 레이어를 INT8 레이어로 교체한 뒤 Observer를 제거합니다.

#### ③ `ptq.py`에 등장하는 3가지 Observer 비교

| Observer | 측정 방식 | 특징 |
| :--- | :--- | :--- |
| **`MinMaxObserver`** | 텐서 전체에서 <strong>최솟값(min)~최댓값(max)</strong>을 그대로 기록 | 가장 단순하지만 극단적인 이상치(outlier) 1개만 있어도 범위가 넓어져 정밀도가 떨어짐 |
| **`PerChannelMinMaxObserver`** | 텐서 전체가 아니라 **출력 채널(필터)별로 따로** min/max 측정 | 채널마다 가중치 크기 차이가 클 때 정확도 손실을 크게 줄임 |
| **`HistogramObserver`** | 값의 분포를 **히스토그램**으로 누적해 최적의 클리핑(잘라내기) 범위 탐색 | 활성화 값의 극단적 이상치를 잘라내 양자화 오차를 줄임 |

#### ④ `get_ptq_qconfig_mapping()`의 `P1` / `P2` / `P3` 설정 비교

| 설정 | `activation` Observer | `weight` Observer | 핵심 의도 |
| :---: | :--- | :--- | :--- |
| **`P1`** | `MinMaxObserver` (`per_tensor_affine`) | `MinMaxObserver` (`per_tensor_symmetric`) | 가장 단순한 텐서 단위 MinMax |
| **`P2`** | `MinMaxObserver` (`per_tensor_affine`) | `PerChannelMinMaxObserver` (`per_channel_symmetric`) | 가중치를 채널별로 정밀 양자화 (기본값) |
| **`P3`** | `HistogramObserver` (`per_tensor_affine`) | `PerChannelMinMaxObserver` (`per_channel_symmetric`) | `P2` + 활성화 이상치 클리핑 추가 |

#### ⑤ 함께 보이는 문법 포인트
1. **`.with_args(...)` 팩토리 패턴:** 지금 당장 Observer 객체 1개를 생성해 넘기면 모든 레이어가 같은 측정기를 공유해 통계가 섞입니다. `.with_args(...)`는 <strong>"이 옵션을 기억해 둔 생성 함수(팩토리)"</strong>를 넘겨, 나중에 `prepare_fx()`가 각 레이어마다 **독립된 새 Observer 인스턴스**를 만들어 붙이게 합니다.
2. **`dtype`과 `qscheme` 인자 의미:**
   - **활성화 (`quint8`, `per_tensor_affine`):** 부호 없는 8비트(`0~255`) + 비대칭 양자화. ReLU를 거친 값은 0 이상으로 한쪽에 치우치므로 `zero_point`를 옮겨 표현 구간을 효율적으로 사용합니다.
   - **가중치 (`qint8`, `per_tensor_symmetric` / `per_channel_symmetric`):** 부호 있는 8비트(`-128~127`) + 대칭 양자화(`zero_point = 0`). 가중치는 0을 중심으로 양·음수가 비교적 대칭이라 대칭 양자화가 정확도와 연산 속도 면에서 유리합니다.

### 2.10 텐서 원소별 비교 연산과 비율 계산 체이닝

`ptq.py` 139번 줄의 Flip Rate(예측 뒤집힘 비율) 계산 구문:

```python
flip_rate = (fp32_preds != int8_preds).float().mean().item() * 100.0
```

- **`(fp32_preds != int8_preds)`:** 두 텐서의 같은 위치 원소끼리 하나씩 비교해 `True` / `False`로 이루어진 불리언(Boolean) 텐서를 만듭니다.
- **괄호로 묶은 이유:** 뒤의 `.float()` 메서드가 `int8_preds`가 아니라 **비교 결과 텐서 전체**에 적용되도록 하기 위해서입니다.

#### 단계별 동작 예시
이미지 4장에 대한 두 모델의 예측 결과가 아래와 같다고 할 때:

```python
fp32_preds = tensor([3, 7, 1, 0])
int8_preds = tensor([3, 2, 1, 5])
```

1. **`(fp32_preds != int8_preds)`** → 예측이 달라진(뒤집힌) 자리만 `True`
   ```python
   tensor([False, True, False, True])
   ```
2. **`.float()`** → `True`는 `1.0`, `False`는 `0.0`으로 변환
   ```python
   tensor([0.0, 1.0, 0.0, 1.0])
   ```
3. **`.mean()`** → 평균 계산 (전체 중 `1.0`이 차지하는 비율)
   ```python
   tensor(0.5)
   ```
4. **`.item() * 100.0`** → 텐서에서 일반 파이썬 숫자를 꺼내 백분율(%)로 변환 → `50.0`

### 2.11 양자화 백엔드 (`backend`)

`ptq.py`에서 `backend`는 **INT8 양자화 연산(정수 합성곱·행렬곱 등)을 실제 CPU 하드웨어에서 고속으로 실행해 주는 저수준(C++/SIMD) 연산 엔진**을 지정하는 이름입니다. PyTorch는 겉의 파이썬 API만 제공하고, 실제 빠른 INT8 계산은 CPU 아키텍처에 맞춘 전용 라이브러리에 위임합니다.

#### ① 주요 양자화 백엔드 종류

| `backend` 값 | 대상 하드웨어 | 설명 |
| :--- | :--- | :--- |
| **`onednn`** (코드 기본값) | x86 CPU (Intel/AMD) | Intel oneDNN 라이브러리 기반. AVX2 / AVX-512 / VNNI 명령어 활용 |
| **`fbgemm`** | x86 CPU (서버/PC) | Meta가 만든 x86 전용 INT8 행렬곱(GEMM) 엔진 |
| **`x86`** | x86 CPU (최신 PyTorch 권장) | `fbgemm`과 `onednn` 커널을 상황에 맞게 조합해 쓰는 통합 x86 백엔드 |
| **`qnnpack`** | ARM CPU (모바일·임베디드) | 스마트폰·라즈베리파이 등 ARM 환경용 엔진 |

#### ② `ptq.py`에서 `backend`가 쓰이는 두 곳
1. **설정 뼈대 불러오기 — `get_default_qconfig_mapping(backend)` (`ptq.py` 32번 줄)**
   - 백엔드마다 하드웨어적으로 지원하는 양자화 규격(`dtype`, `qscheme`, 레이어별 처리 규칙)이 조금씩 다릅니다.
   - `get_default_qconfig_mapping(backend)`는 **해당 백엔드가 지원하는 기본 양자화 매핑 뼈대**를 가져오며, `P1` / `P2` / `P3`에서는 이 뼈대 위에 `.set_global(qconfig)`로 실험용 전역 규칙을 덮어씌워 사용합니다.
2. **실제 실행 엔진 지정 — `torch.backends.quantized.engine = args.backend` (`ptq.py` 190번 줄)**
   - `convert_fx()`로 변환된 INT8 모델이 추론(`model(batch_x)`)할 때, **실제로 어느 엔진의 INT8 커널을 호출할지** PyTorch 전역 설정을 맞춥니다.

> **핵심 포인트:** `get_default_qconfig_mapping(backend)`에 넘기는 값과 `torch.backends.quantized.engine`은 **같은 백엔드로 맞춰야** 호환성 오류 없이 INT8 추론이 동작합니다. (자바로 비유하면 JDBC 드라이버를 지정하는 것과 비슷합니다.)

### 2.12 PyTorch 저장 파일 확장자 (`.pt` vs `.pth`)

**`.pt`와 `.pth`는 내부 파일 형식이 완전히 같습니다.** 둘 다 `torch.save()`로 파이썬 객체나 텐서를 직렬화(ZIP + Pickle 기반)해 저장한 PyTorch 파일이며, `torch.load()`로 동일하게 읽어 들입니다. 다만 **안에 무엇을 저장했는지 구분하기 위한 관례**로 확장자를 다르게 사용합니다.

#### ① `checkpoints/*.pth` — 학습된 모델 체크포인트
`train.py`가 모델 학습 도중·종료 시 `torch.save()`로 저장한 **딕셔너리(`dict`)** 파일입니다.
- **`{run_name}.pth` (최종 모델 파일):** 학습 완료 후 저장되며, `model_state_dict`(학습된 가중치)와 실험 메타데이터(`arch`, `dataset`, `scheme`, `T`, `alpha`, `seed`, `final_acc` 등)만 포함합니다. `ptq.py`의 양자화 평가나 KD 학습 시 Teacher 모델 로드에 사용됩니다.
- **`{run_name}_latest.pth` / `_epoch{N}.pth` (중간·재개용 체크포인트):** 학습 중단 후 이어서(resume) 돌릴 수 있도록 모델 가중치 외에 `optimizer_state_dict`, `scheduler_state_dict`, `scaler_state_dict`까지 함께 저장합니다. (최종 `.pth`보다 용량이 약 **2배** 큼)

#### ② `data/*.pt` — 고정 캘리브레이션 인덱스 텐서
- 실제 파일: `calib_indices_cifar10_1000.pt`, `calib_indices_cifar100_1000.pt` (각 약 9.7 KB)
- `data_gpu.py`의 `get_or_create_calibration_indices()`가 저장한 <strong>길이 1,000짜리 1차원 정수 텐서(인덱스 목록)</strong>입니다.
- CIFAR 학습 데이터에서 시드 `42`로 클래스마다 균등하게(stratified) 뽑아 둔 1,000장의 번호표이며, **모든 PTQ 실험이 완전히 동일한 1,000장의 캘리브레이션 이미지를 공유**하도록 파일로 고정(캐싱)해 둔 것입니다.

#### ③ 한눈에 비교

| 구분 | `checkpoints/*.pth` | `data/*.pt` |
| :--- | :--- | :--- |
| **생성 코드** | `train.py` | `data_gpu.py` |
| **저장된 내용** | 모델 가중치(`state_dict`) + 실험 정보(+ 옵티마이저 상태) | 캘리브레이션용 이미지 인덱스 텐서 1개 (`1,000`개 정수) |
| **파일 크기** | 수 MB ~ 약 190 MB | 약 9.7 KB |
| **기술적 포맷 차이** | 없음 (`torch.save` / `torch.load` 동일) | 없음 (`torch.save` / `torch.load` 동일) |

> **참고:** 파이썬 생태계에서 원래 `.pth`는 경로 설정 파일(Path Configuration File) 확장자로 쓰이기 때문에 PyTorch 공식 문서는 충돌 방지를 위해 `.pt` 사용을 권장하지만, 관례적으로 모델 체크포인트에는 `.pth`를 많이 사용합니다.

---

## 3. 프로젝트 파일 구성 메모

KD-PTQ 실험 프로젝트에는 `pyproject.toml`, `setup.py`, `requirements.txt`, `README.md`, `config.yaml` 같은 표준 프로젝트 메타데이터·의존성·설정 파일은 별도로 두지 않고 스크립트 중심으로 구성했습니다.

관련 정보가 들어 있는 파일:
- `.vscode/settings.json` — 가상환경(`.venv`) 경로 설정
- `run_orchestrator.bat` — `.venv` 활성화 후 `code/src/orchestrator.py` 실행
- `code/src/orchestrator.py`, `train.py`, `ptq.py` 등 — 실험 설정이 코드 내부에 직접 정의됨
- `results/ptq_summary.csv` — 실행된 양자화(PTQ) 실험 결과 요약 테이블
