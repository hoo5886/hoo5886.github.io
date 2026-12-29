---
title: "양자화 & 지식 증류 핵심 논문 2편(Jacob 2018, Polino 2018) 리딩 가이드"
date: 2026-10-18T10:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["Quantization", "Knowledge Distillation", "PTQ", "Paper Review"]
series: ["KD-PTQ 경계 조건 실증 분석"]
series_order: 2
summary: "정수 연산 전용 양자화(Jacob et al., 2018)와 양자화 결합 지식 증류(Polino et al., 2018) 핵심 논문 2편의 수식·기호·독해 로드맵을 정리합니다."
math: true
---

> **대상 논문**
> 1. **Jacob et al. (2018, CVPR)**: *Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference* (02_Jacob2018)
> 2. **Polino et al. (2018, ICLR)**: *Model Compression via Distillation and Quantization* (03_Polino2018)

---

## 💡 들어가며: 왜 이 두 논문을 함께 읽어야 할까? (전체 큰 그림)

2018년은 딥러닝 모델 경량화(Model Compression) 역사에서 매우 중요한 분기점이었습니다. 당시 연구자들은 <strong>"무거운 FP32(32비트 실수) 모델을 어떻게 스마트폰이나 임베디드 기기에 넣을까?"</strong>라는 같은 고민을 안고 있었지만, 이 두 논문은 <strong>전혀 다른 방향(하드웨어 시스템 vs. 수학적 최적화/학습법)</strong>에서 해답을 내놓았습니다.

```mermaid
flowchart LR
    subgraph Jacob2018 ["논문 1: Jacob et al. (2018) - Google"]
        direction TB
        J1["목표: 실제 모바일 CPU(ARM)에서 추론 속도 가속"]
        J2["핵심: 가중치 + 활성화 모두 INT8 정수로만 연산"]
        J3["방법: 아핀 매핑(Scale, Zero-point) + Fake Quantization(QAT)"]
        J1 --> J2 --> J3
    end

    subgraph Polino2018 ["논문 2: Polino et al. (2018) - ETH / DeepMind"]
        direction TB
        P1["목표: 2~4비트의 극단적 저비트 압축 시 정확도 방어"]
        P2["핵심: 깊이(Depth)는 지식증류(KD)로, 너비(Bit)는 양자화로 동시 압축"]
        P3["방법: Quantized Distillation + Differentiable Quantization"]
        P1 --> P2 --> P3
    end

    Jacob2018 <-->|"상호 보완적 시각<br>(시스템 구현 vs 알고리즘 결합)"| Polino2018
```

| 비교 항목 | Jacob et al. (2018) | Polino et al. (2018) |
| :--- | :--- | :--- |
| **연구 주체 및 성향** | Google (TensorFlow Lite 개발팀) — **시스템·하드웨어 엔지니어링 중심** | ETH Zürich & DeepMind — **이론·알고리즘·수학적 증명 중심** |
| **양자화 대상** | **가중치(Weights) + 활성화(Activations)** 모두 (편향은 INT32) | 주로 **가중치(Weights)** 중심 (모델 저장 용량 압축에 초점) |
| **목표 비트 수** | **8-bit (INT8 / UINT8)** — 모바일 CPU 명령어에 딱 맞는 규격 | **2-bit, 4-bit** 초저비트 + 8-bit |
| **성능 회복 비결** | 학습 중 양자화 오차를 흉내 내는 **Simulated Quantization (QAT)** | 큰 교사 모델의 지식을 전수받는 **Knowledge Distillation (KD)** |
| **논문 읽을 때 느낌** | C++ 코드, 비트 시프트, CPU 레지스터 얘기가 나와서 **컴퓨터구조/시스템** 논문 같음 | 기댓값, 분산, 중심극한정리(CLT), 편미분 수식이 나와서 **통계/수학** 논문 같음 |

---

# PART 1. Jacob et al. (2018) 완벽 가이드
### *Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference*

## 1.1 읽을 때 먼저 알고 있어야 할 사전 맥락 (Background Context)

이 논문을 읽기 전에 다음 **4가지 배경지식**을 머릿속에 넣고 시작하면 막히는 구간이 80% 이상 사라집니다.

### ① "용량만 줄이는 양자화" vs "실제로 빨라지는 양자화"
이 논문 이전의 양자화 연구들은 대부분 <strong>가중치만 양자화(Weight-only quantization)</strong>하거나, 가중치를 $0$ 또는 $2$의 거듭제곱으로 만들어 비트 시프트(Bit-shift)로 계산하려 했습니다. 하지만 구글 엔지니어들이 실제 스마트폰 CPU(ARM)에서 돌려보니 **속도가 전혀 빨라지지 않았습니다.**
* **이유**: 가중치를 8비트로 줄여도, 입력값(활성화 값, Activation)이 32비트 실수(FP32)이면 곱셈을 할 때 결국 다시 FP32로 변환해서 실수 연산기(FPU)를 써야 하기 때문입니다.
* **이 논문의 해법**: <strong>처음부터 끝까지 실수(Float)를 단 하나도 쓰지 않고 오직 정수(Integer) 덧셈·곱셈·비트시프트만으로 추론(Integer-Arithmetic-Only Inference)</strong>하는 체계를 세계 최초로 정립해 TensorFlow Lite의 표준으로 만들었습니다.

### ② 아핀 양자화 (Affine Quantization) 수식 하나면 2장 끝!
실수 $r$ (real value)과 8비트 정수 $q$ (quantized value)를 연결하는 공식은 논문 전체를 통틀어 **식 (1)** 하나뿐입니다.
$$r = S(q - Z)$$
* **$S$ (Scale, 눈금 간격)**: 정수 $1$칸이 실제로는 얼마만큼의 실수 크기인지를 나타내는 양의 실수(Float).
* **$Z$ (Zero-point, 영점)**: **실수 $0.0$이 정수 몇 번에 해당하는지**를 나타내는 정수(`uint8`과 같은 타입).
  * **왜 $Z$가 꼭 필요할까?** CNN에서는 이미지 테두리에 $0$을 채워 넣는 <strong>제로 패딩(Zero-padding)</strong>을 필수적으로 씁니다. 만약 실수 $0.0$이 정수로 딱 떨어지지 않고 반올림 오차가 생기면, 테두리 패딩 부분에서 엉뚱한 값이 계산되어 정확도가 무너집니다.

### ③ 왜 곱셈 결과는 32비트(`int32`)에 담고, 다시 8비트(`uint8`)로 줄일까?
8비트 정수 두 개(예: $200 \times 200 = 40,000$)를 곱하면 8비트 한계($255$)를 순식간에 넘어버립니다(오버플로). 게다가 행렬 곱셈은 곱한 값들을 수백~수천 번 더해야 합니다.
* 따라서 <strong>곱해서 더하는 과정(Accumulation)은 넉넉한 32비트 정수 그릇(<code>int32</code> Accumulator)</strong>에서 수행합니다.
* 다 더한 뒤, 편향(Bias, 역시 `int32`)을 더하고, 다음 레이어의 입력으로 넘겨주기 위해 <strong>스케일을 줄여(Scale down, 승수 $M = \frac{S_1 S_2}{S_3}$ 곱하기) 다시 8비트(<code>uint8</code>)로 변환(Cast down)</strong>합니다.
* 이때 실수인 $M$조차 실수 연산을 안 쓰려고 $M = 2^{-n} M_0$로 쪼개어 <strong>정수 곱셈($M_0$) + 우측 비트 시프트($2^{-n}$)</strong>로 처리하는 것이 2.2절의 핵심입니다.

### ④ 왜 학습할 때는 가짜 양자화(Simulated / Fake Quantization)를 쓸까?
처음부터 가중치를 8비트 정수로만 저장하고 학습(역전파)시키면 어떻게 될까요? 경사하강법이 가중치를 `0.0001`만큼 조금씩 수정(nudge)하려고 해도, 8비트 정수 눈금에서는 반올림되어 변화량이 `0`이 되어버립니다(**학습 불능**).
* **해법 (3장)**: 학습할 때는 모든 가중치를 **FP32 실수로 보관하고 업데이트**합니다. 단, **순전파(Forward pass)를 할 때만** 그래프 중간에 `wt quant`, `act quant` 노드를 끼워 넣어 <strong>"양자화되었다가 다시 실수로 돌아온 것처럼 반올림 오차(Clamping & Rounding)만 강제로 발생"</strong>시킵니다. 그래야 모델이 "아, 추론할 때 이만큼 반올림 오차가 생기니까 그걸 감안해서 가중치를 조정해야겠다!"라고 스스로 적응합니다.

---

## 1.2 생소한 영어 단어 및 학술 표현 사전 (사전적 의미 + 논문 맥락)

| 영단어 / 표현 | 사전적 의미 | 논문 속 맥락적 의미 (등장 위치) |
| :--- | :--- | :--- |
| **daunting** | 기를 죽이는, 벅찬, 엄두가 안 나는 | 모바일 기기에서 딥러닝 모델을 돌릴 때 직면하는 **감당하기 힘들 만큼 막대한** 연산 비용 (초록: *daunting computational cost*) |
| **appraised** | 평가된, 감정된 | AlexNet 이후 현대 CNN 모델들이 오직 정확도 기준으로만 **가치가 평가되어 왔다**는 뜻 (1절: *primarily been appraised according to...*) |
| **burgeoning** | 급증하는, 싹트는, 급성장하는 | 모델 크기와 추론 시간을 줄이려는 연구가 **폭발적으로 늘어나고 있는 신흥 연구 분야** (1절: *a burgeoning field of research*) |
| **sizable** | 상당한 크기의, 적지 않은 | AlexNet, VGG처럼 비대한 모델은 조금만 손대도 **상당한 수준의 압축률**을 쉽게 얻을 수 있음 (1절: *obtain sizable compression*) |
| **stringent** | 엄격한, 가혹한, 빡빡한 | 1비트 양자화(BNN)는 모델의 표현력에 **지나치게 가혹한(빡빡한) 제약**을 가함 (1절: *overly stringent on model representation*) |
| **eschew** | (의도적으로) 피하다, 삼가다 | SIMD 하드웨어에서 속도가 느린 룩업 테이블(Lookup table) 방식을 **의도적으로 배제하고 쓰지 않는다** (2.1절: *we eschew implementations requiring lookup tables*) |
| **unambiguous conveyance** | 모호하지 않은 전달 | C++ 문법을 빌려 데이터 구조를 설명하는 이유가 자료형(Type)을 **오해의 여지 없이 명확하게 전달**하기 위함 (2.1절) |
| **lends itself well to ~** | ~에 매우 적합하다, ~하기에 안성맞춤이다 | 정규화된 승수 $M_0$가 고정소수점 정수로 **표현하기에 딱 좋은 성질을 가진다** (2.2절: *lends itself well to being expressed as...*) |
| **albeit** | 비록 ~일지라도 (비격식체: although) | $2^{-n}$을 곱하는 건 효율적인 비트 시프트로 구현할 수 있지만, **비록 올바른 반올림 처리가 필요하긴 할지라도** (2.2절: *albeit one that needs to...*) |
| **mandates** | 명령하다, 강제하다, 의무화하다 | 2절의 설계 규격상 한 레이어의 모든 채널을 동일한 해상도로 양자화하도록 **강제(요구)한다** (3절: *section 2 mandates that...*) |
| **nudged (by)** | 팔꿈치로 슬쩍 찌르다, 조금씩 움직이다 | ① 역전파 시 미세한 기울기 값으로 가중치가 **조금씩 미세 조정되다** (3절)<br>② 실수 $0.0$이 정수로 딱 떨어지도록 양자화 구간 $[a, b]$ 양 끝점을 **살짝 밀어 조정하다** (3.1절) |
| **subsumed (in)** | (더 큰 범주나 규칙에) 흡수되다, 포괄되다 | ReLU6 같은 활성화 함수의 클리핑 역할이 `uint8` 포화 형변환($[0, 255]$ 자르기) 과정 속에 **완전히 포함되어 흡수되어 버리다** (따로 연산할 필요가 없어짐, 2.4절) |
| **saturating cast** | 포화 형변환 | 32비트 정수를 8비트(`uint8`)로 줄일 때, $255$보다 크면 $255$로, $0$보다 작으면 $0$으로 **상·하한선에 딱 붙여 고정하는 형변환** (오버플로로 숫자가 뒤집히는 현상 방지, 2.4절) |
| **folded into** | ~속으로 접혀 들어가다 (통합되다) | 추론 시 배치 정규화(BatchNorm)를 따로 계산하지 않고, 앞선 합성곱 레이어의 **가중치($w$)와 편향($b$) 수식 안에 미리 곱해서 하나로 합쳐 넣다** (3.2절: *Batch normalization folding*) |
| **staircase fashion** | 계단식 형태 | 학습률(Learning rate)을 매끄럽게 줄이지 않고, 30 에폭마다 $0.1$배씩 **계단처럼 뚝뚝 떨어뜨리는 방식** (부록 D.1) |

---

# PART 2. Polino et al. (2018) 완벽 가이드
### *Model Compression via Distillation and Quantization*

## 2.1 읽을 때 먼저 알고 있어야 할 사전 맥락 (Background Context)

이 논문은 현재 작성 중이신 텀프로젝트(**KD + PTQ/Quantization 결합**)의 직접적인 선조 격인 논문입니다. 다음 **4가지 핵심 맥락**을 알고 읽으면 수식과 논리가 한눈에 들어옵니다.

### ① "깊이(Depth)"와 "너비/정밀도(Width/Precision)"의 이중 압축 (Compound Compression)
저자들은 모델을 압축하는 두 가지 질문을 던집니다.
* **지식 증류(KD)**: 깊은 교사 모델(Teacher)을 얕은 학생 모델(Shallow Student)로 줄여준다 (**깊이 압축**). 하지만 학생 모델을 너무 작게 줄이면 정확도가 무너진다.
* **양자화(Quantization)**: 가중치 비트 수를 줄여준다 (**너비/용량 압축**). 하지만 2비트, 4비트 같은 초저비트로 가면 양자화 노이즈 때문에 정확도가 폭락한다.
* **핵심 아이디어**: **"학생 모델의 비트 수를 줄이면서(양자화), 동시에 교사 모델의 부드러운 확률 분포(Distillation Loss)를 보고 배우게 하면, 2~4비트에서도 정확도가 안 떨어지지 않을까?"** -> 이것이 논문에서 제안하는 첫 번째 기법인 <strong>Quantized Distillation (QD)</strong>입니다.

### ② 양자화 버킷팅 (Bucketing) = 오늘날의 Group Quantization
전체 가중치 벡터 $v$에 스케일링 인자($\alpha, \beta$)를 딱 하나만 쓰면, 가중치 중 값 하나만 크게 튀어도(Magnitude imbalance) 나머지 작은 가중치들이 전부 $0$으로 뭉개집니다.
* 이를 막기 위해 가중치를 일정 개수(예: $k=256$개 또는 $512$개)씩 **양동이(Bucket)로 묶어서 버킷마다 따로 스케일($\alpha, \beta$)을 매기는 방식**을 씁니다. (최근 LLM 양자화인 GPTQ, AWQ에서 쓰는 Group-wise quantization과 완전히 같은 개념입니다!)

### ③ 왜 확률적 양자화(Stochastic Quantization)는 "가우시안 노이즈"를 더하는 것과 같을까? (2.2절 & 부록 B)
2.2절에서 갑자기 통계학(베르누이 분포, 랴푸노프 중심극한정리)이 나와서 당황하기 쉽습니다. 맥락은 아주 간단합니다!
* 어떤 값 $0.3$을 $0$과 $1$로 양자화할 때, 무조건 가까운 $0$으로 보내는 게 **결정론적(Deterministic) 양자화**입니다.
* 반면, $30\%$ 확률로 $1$로 보내고 $70\%$ 확률로 $0$으로 보내면(즉, $\text{Bernoulli}(0.3)$), 평균(기댓값)을 내보면 정확히 원래 값 $0.3$이 됩니다(**Unbiased estimator, 비편향 추정량**).
* 이렇게 확률적으로 반올림된 가중치 $Q(v)$와 입력 $x$를 내적($Q(v)^T x$)하면, 수천 개의 독립적인 반올림 오차들이 더해지면서 **중심극한정리(Central Limit Theorem)에 의해 평균이 $0$인 정규분포(Gaussian) 잡음 $\varepsilon$을 더한 것과 수학적으로 똑같아진다**는 뜻입니다.
* **왜 이 증명을 했을까?** "은닉층에 가우시안 노이즈를 살짝 섞어주면 과적합을 막는 정규화(Regularizer) 효과가 난다"는 기존 연구들과 양자화를 이론적으로 연결하고, 버킷 크기($k$)와 구간 수($s$)로 이 노이즈의 크기를 조절할 수 있음을 보이기 위해서입니다.

### ④ 두 번째 제안 기법: 미분 가능한 양자화 (Differentiable Quantization, 4장)
균일 양자화(Uniform Quantization)는 눈금 간격이 똑같습니다. 하지만 가중치들이 몰려 있는 곳에는 눈금을 촘촘히 배치하고, 가중치가 없는 곳에는 눈금을 성글게 배치(**비균일 양자화, Non-uniform Quantization**)하면 훨씬 정확하겠죠?
* 문제는 "어떤 가중치를 어느 눈금으로 보낼지" 결정하는 함수는 계단 모양이라 미분값이 $0$($\frac{\partial Q(v, p)}{\partial v} = 0$)이어서 역전파가 안 됩니다.
* **저자들의 발상의 전환**: 가중치 $v$로 미분하지 말고, **눈금의 위치 $p = (p_1, \dots, p_s)$ 자체를 변수로 놓고 $p$로 미분하자!** 눈금 $p_j$에 할당된 가중치들의 기울기를 모으면 $\frac{\partial Q(v, p)_i}{\partial p_j} = \alpha_i$가 되어 미분이 가능해집니다. 즉, **경사하강법(SGD)으로 최적의 양자화 눈금 위치 $p$를 직접 학습**하는 기법입니다.

---

## 2.2 생소한 영어 단어 및 학술 표현 사전 (사전적 의미 + 논문 맥락)

| 영단어 / 표현 | 사전적 의미 | 논문 속 맥락적 의미 (등장 위치) |
| :--- | :--- | :--- |
| **overcomplete representations** | 과완비 표현 (기저 벡터가 차원보다 많은 상태) | 모델이 문제를 푸는 데 필요한 최소한의 크기보다 **훨씬 더 많은 파라미터와 뉴런을 가진 여유로운(과파라미터화된) 표현 구조** (1절) |
| **compound (동사)** | 결합하다, 가중시키다, 복리로 늘리다 | 깊이 방향의 압축(KD)과 너비 방향의 압축(Quantization)을 **하나로 결합하여 압축 효과를 배가시키다** (1절 Contribution: *compound compression*) |
| **privileged information** | 특권 정보 (소수에게만 특별히 주어지는 정보) | 일반 학습에서는 정답 레이블만 주지만, 지식 증류에서는 학생 모델에게 <strong>교사 모델의 출력(Soft target)이라는 '특별한 추가 힌트'</strong>를 제공하며 학습시킨다는 이론적 틀 (1절 Related Work) |
| **magnitude imbalance** | 크기의 불균형 | 하나의 가중치 벡터 안에 아주 큰 값(Outlier)과 아주 작은 값들이 섞여 있어, 전체를 하나로 스케일링하면 작은 값들이 전부 $0$으로 뭉개지는 현상 (2.1절) |
| **unbiased estimator** | 비편향 추정량 (불편 추정량) | 확률적 반올림을 여러 번 시행했을 때 그 **기댓값(평균)이 원래의 실수 값 $v_i$와 오차 없이 정확히 일치하는 성질** ($\mathbb{E}[Q(v)] = v$, 2.1절) |
| **asymptotically normally distributed** | 점근적으로 정규분포를 따르는 | 벡터의 차원 $n$(가중치 개수)이 무한히 커질수록, 양자화 내적 오차 $\varepsilon$의 분포가 **점점 가우시안 정규분포 $\mathcal{N}(0, 1)$에 가까워진다**는 통계적 성질 (2.2절) |
| **intermediary activations** | 중간의 활성화 값들 | 입력층과 최종 출력층 사이에 있는 **은닉층(Hidden layers)들의 출력값** (2.2절) |
| **projected gradient descent** | 투영 경사하강법 | 실수 공간에서 경사하강법으로 한 발짝 이동한 뒤, 허용된 해 집합(양자화된 이산적인 점들) 위로 **강제로 수선의 발을 내려(투영하여) 맞추는 최적화 기법** (3절) |
| **almost everywhere** | 거의 모든 곳에서 (해석학·측도론 수학 용어) | 불연속점(계단이 꺾이는 유한 개의 점)을 제외한 **나머지 모든 실수 구간에서** 미분값이 $0$이거나 잘 정의된다는 수학적 엄밀한 표현 (4.1절) |
| **degeneracies** | 퇴화, 변질 (수학/물리에서 서로 다른 상태가 하나로 겹쳐 구별이 안 되는 현상) | 비균일 양자화 점 $p_i$들을 학습시키다가 잘못되어 **모든 가중치가 단 하나의 양자화 점으로만 몰빵되어 버리는(표현력이 붕괴되는) 극단적 실패 현상** (4.2절) |
| **delineated** | 윤곽을 그리다, 상세히 기술하다 | 바로 위(Algorithm 2)에서 **상세히 설명된(그려진)** 알고리즘 (4.2절: *In the algorithm delineated above*) |
| **ballpark figure** | 어림수, 대략적인 추정치 (야구장 안에 들어올 정도의 대략적인 범위라는 관용구) | 논문에서 계산한 압축률 수치는 실제 하드웨어 구현 시의 부가 비용을 뺀 <strong>대략적인 어림잡은 수치(기준치)</strong>로만 봐야 한다는 뜻 (5절: *use these compression numbers as a ballpark figure*) |
| **PM ("post-mortem") quantization** | 사후(부검) 양자화 | 의학/법학에서는 사망 후 '부검'을 뜻하지만, 이 논문에서는 <strong>"모델 학습이 완전히 끝난(죽은) 뒤에, 추가 재학습 없이 가중치를 곧바로 균일 양자화하는 방식"</strong>을 재치 있게 부른 말. 오늘날의 <strong>PTQ(Post-Training Quantization)</strong>와 100% 똑같은 뜻! (6.1절) |
| **quantiles** | 분위수 (분포를 동일한 개수로 쪼개는 기준점) | 가중치들을 크기순으로 줄 세운 뒤, 각 양자화 점마다 **동일한 개수의 가중치가 배정되도록 등분한 지점** (4.2절) |

---

# PART 3. ⚠️ 가장 헷갈리는 다의어 완벽 비교
### (일상 영어 vs 일반 CS/수학 vs Jacob 2018 vs Polino 2018)

논문을 읽을 때 **"분명 아는 단어인데 왜 문장 해석이 이상하지?"** 싶은 순간은 대부분 아래 단어들이 **분야별·논문별로 전혀 다른 뜻**으로 쓰였기 때문입니다.

### 1. `Scale` / `Scaling`
* **일상/비즈니스**: 규모, 저울, 등급 (예: *large-scale dataset* = 대규모 데이터셋)
* **Jacob (2018)에서의 `Scale` ($S$)**: **양자화 눈금 간격(Step size / Resolution)**. 정수 1칸이 실수 얼마에 해당하는지 나타내는 비례 상수 ($r = S(q - Z)$).
  * *Down-scaling / Scale down*: 32비트 누산기에 쌓인 큰 정수 값을 다음 레이어의 8비트 스케일($S_3$)에 맞추기 위해 승수 $M$을 곱해 숫자의 크기를 줄이는 작업.
* **Polino (2018)에서의 `Scaling function` ($sc$)**: **정규화 함수(Min-Max Normalization)**. 임의의 범위에 있는 가중치 벡터 $v$를 $[0, 1]$ 구간 안으로 쏙 들어오도록 압축해 주는 함수 ($sc(v) = \frac{v - \beta}{\alpha}$). 여기서 스케일링 인자는 $\alpha = \max v - \min v$ (전체 폭)와 $\beta = \min v$ (최솟값) 두 개를 의미합니다.

### 2. `Bias`
* **일상/사회**: 편견, 선입견
* **딥러닝 레이어 구조 (Jacob 2.4절 전반부)**: **편향 파라미터 벡터 ($b$)**. $y = Wx + b$에서 가중치 곱셈 뒤에 더해주는 학습 가능한 상수 벡터. (Jacob 논문에서는 이를 32비트 정수 `int32`로 양자화함).
* **통계/신호처리 오차 (Jacob 2.4절 후반부, 부록 B & Polino 2.2절)**: **치우침 오차 (평균이 0이 아닌 계통 오차)**.
  * Jacob 2.4절: *"any quantization error in the bias-vector tends to act as an **overall bias** (i.e. an error term with nonzero mean)"* -> 편향 벡터에 양자화 오차가 생기면 모델 전체 출력이 한쪽으로 쏠리는 <strong>치우침 오차(overall bias)</strong>로 작용한다!
  * Jacob 부록 B: ARM의 `RSHL` 명령어는 반올림 시 무조건 위쪽으로 올림 처리하여 <strong>상향 치우침(upward bias)</strong>을 유발한다.
  * Polino 2.1절: *"**unbiased** estimator"* -> 확률적 양자화를 하면 한쪽으로 쏠리는 치우침(bias)이 없이 평균 오차가 $0$이 된다.

### 3. `Granularity` / `Bucket` / `Channel`
* **일반 CS**: 입도, 시스템을 쪼개는 단위의 세밀함.
* **현재 작성 중인 텀프로젝트 보고서 & 현대 양자화 논문**: **스케일($S$)을 공유하는 가중치 묶음 단위**. 레이어 전체가 하나를 쓰면 *Per-Tensor*, 채널마다 따로 쓰면 *Per-Channel*.
* **Jacob (2018) 2.4절의 `granularity`**: **"추론 엔진에서 연산자들을 하나로 합치는(Fused) 경계 단위"**. Conv + Bias + ReLU6를 어디서부터 어디까지 한 덩어리로 묶어 8비트 입출력을 만들지의 단위. (참고로 Jacob 2018은 레이어 전체에 스케일 1개만 쓰는 Per-Tensor 방식을 사용했습니다!)
* **Polino (2018) 2.1절의 `bucketing`**: 가중치 벡터를 일정한 개수($k=256$)씩 잘라 스케일($\alpha, \beta$)을 따로 매기는 방식. 오늘날의 **Per-Group (Group-wise) Granularity**에 해당합니다.

### 4. `Projection` / `Projected`
* **일반 수학/선형대수**: 정사영 (어떤 벡터를 부분공간 위로 그림자 내리듯 수직으로 내리는 것).
* **Jacob (2018) 4.2.2절 (`1x1 projection`)**: MobileNet의 Depthwise Separable Convolution에서 채널들을 섞고 차원을 맞춰주는 **$1 \times 1$ Pointwise 합성곱 레이어**를 부르는 신경망 아키텍처 용어.
* **Polino (2018) 3절 (`projected gradient descent`)**: 최적화 이론 용어. 실수 공간에서 업데이트된 가중치를 <strong>가장 가까운 양자화 눈금(이산적인 점들의 집합)으로 반올림하여 매핑(투영)</strong>한다는 뜻.

### 5. `Width` vs `Depth`
* **일반 기하학**: 폭(너비)과 깊이.
* **신경망 아키텍처 맥락 (Polino 1절, 6.2절)**:
  * **Depth (깊이)**: 신경망의 **레이어(Layer) 층수** (예: ResNet-34에서 ResNet-18로 줄이는 것은 Depth 감소).
  * **Width (너비)**: 한 레이어 안에 있는 **채널(필터) 수 또는 은닉 유닛 개수** (예: `2xResNet18`은 필터 수를 2배로 늘린 Wide 모델).
* **양자화 비트 맥락 (Jacob & Polino 공통)**:
  * **Bit-depth (Jacob)** = **Bit-width (Polino)**: 둘 다 똑같이 <strong>"하나의 숫자를 표현하는 데 쓰는 비트 수(예: 8-bit, 4-bit)"</strong>를 뜻합니다! Jacob은 주로 *bit-depth*라고 쓰고, Polino는 주로 *bit-width*라고 씁니다.
  * ⚠️ **주의 (Polino 1절 Contribution)**: Polino가 *"compression in terms of width, by quantizing the weights..."*라고 할 때는 채널 수 축소와 가중치 비트 폭(Bit-width) 축소를 합쳐서 '너비 방향의 압축'이라고 중의적으로 표현한 것입니다.

### 6. `Normal` / `Normalized`
* **Polino 6.1절 (`normal model`, `normal loss`)**: 지식 증류(Distillation)나 양자화를 적용하지 않은 <strong>'일반적인(표준적인) 기본 학습 모델 / 기본 크로스 엔트로피 손실 함수(Vanilla)'</strong>를 뜻합니다.
* **Polino 2.2절 (`normally distributed`)**: 통계학의 <strong>'정규분포(Gaussian distribution)를 따르는'</strong>이라는 뜻입니다.
* **Jacob 2.2절 (`normalized form` $M = 2^{-n} M_0$)**: 부동소수점 수를 유효숫자($M_0 \in [0.5, 1)$)와 지수부($2^{-n}$)로 규격화한 <strong>'정규화 표현형'</strong>을 뜻합니다.

### 7. `Fold` / `Folding`
* **일반 머신러닝**: 교차 검증할 때 데이터를 쪼개는 등분 단위 (예: *5-fold cross validation*), 또는 몇 배를 뜻하는 접미사 (예: *4-fold reduction* = 4배 감소).
* **Jacob (2018) 3.2절 (`Batch normalization folding`)**: 추론 그래프를 최적화할 때, 배치 정규화(BatchNorm)의 평균($\mu$), 분산($\sigma^2$), 스케일($\gamma$), 시프트($\beta$) 연산을 독립된 레이어로 두지 않고 **앞선 합성곱 레이어의 가중치($w_{\text{fold}}$)와 편향에 대수적으로 곱하고 더해서 하나의 연산으로 합쳐버리는(접어 넣는) 기법**입니다.

### 8. `Saturation` / `Saturate`
* **Jacob (2018) 2.4절 (`saturating cast`)**: **자료형 범위 상·하한선 클리핑**. 숫자가 `[0, 255]`를 넘어가면 오버플로가 나지 않도록 `0`이나 `255`로 꽉 채워 고정하는 연산.
* **Polino (2018) 6.3절 (`not wide enough to saturate the GPU`)**: **하드웨어 연산 자원 100% 가동**. 모델의 레이어 너비(채널 수)가 충분히 넓지 않아서, GPU의 수천 개 코어를 **빈틈없이 꽉 채워 돌리지(포화시키지) 못한다**는 뜻 (그래서 채널 수를 2배 늘린 `2xResNet18`을 돌려도 GPU가 남아돌아 `ResNet18`과 실행 시간이 똑같이 걸렸다는 맥락).

---

## 🎯 논문 읽을 때 추천 순서 (석사 2학기 실전 팁)

1. **Jacob et al. (2018)**
   * **1순위 필독**: **1절(Introduction)** $\rightarrow$ **그림 1.1** $\rightarrow$ **2.1절(식 1)** $\rightarrow$ **3절 & 3.1절 & 3.2절(Simulated Quantization & BN Folding)**
   * **2순위 (개념만 파악)**: **2.2절 ~ 2.4절**은 "실수 곱셈 $M$을 정수 곱셈과 비트 시프트로 바꾸고, 편향은 32비트로 처리한다"는 결론만 챙기면 충분합니다.
   * **과감히 스킵해도 되는 곳**: <strong>부록 B (ARM NEON 어셈블리 명령어 <code>SQRDMULH</code>, <code>RSHL</code> 등)</strong>는 하드웨어 컴파일러 개발자가 아니면 읽지 않아도 무방합니다!
2. **Polino et al. (2018)**
   * **1순위 필독**: **1절(Introduction)** $\rightarrow$ **2.1절(Scaling, Bucketing, Uniform/Non-uniform 수식)** $\rightarrow$ **3절(Quantized Distillation & 그림 1)** $\rightarrow$ **6.1절 & 6.3절(Distillation Loss vs Normal Loss 실험 결과)**
   * **2순위 (아이디어 위주 파악)**: <strong>4절(Differentiable Quantization)</strong>은 "양자화 눈금 위치 $p$를 경사하강법으로 학습하며, 그래디언트 노름이 큰 중요한 레이어에 비트를 더 많이 배분한다(4.2절)"는 핵심 아이디어만 잡으세요.
   * **과감히 스킵해도 되는 곳**: <strong>부록 B (2~3차 적률 계산 및 랴푸노프 중심극한정리 수학적 증명 과정)</strong>는 본문 2.2절의 결론("확률적 양자화 내적 오차는 가우시안 노이즈와 같다")만 이해하고 넘어가셔도 텀프로젝트와 연구에 아무 지장이 없습니다.
