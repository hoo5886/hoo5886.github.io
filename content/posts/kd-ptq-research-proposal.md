---
title: "KD-PTQ 경계 조건 분석 연구계획서"
date: 2026-10-18T13:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["Quantization", "Knowledge Distillation", "PTQ", "Experiment Design"]
series: ["KD-PTQ 경계 조건 실증 분석"]
series_order: 4
summary: "지식 증류(KD)가 INT8 사후 양자화(PTQ) 강건성에 유리하게 작동하는 조건과 불리하게 작동하는 경계 조건을 규명하기 위한 연구 가설 및 실험 설계서입니다."
math: true
---

## 지식 증류(KD) 기반 사후 양자화(PTQ)의 경계 조건 분석: 모델 구조, 온도, 태스크 복잡도에 따른 성능 보존 및 붕괴 요인 규명
### (Empirical Boundary Analysis of Knowledge Distillation for Post-Training Quantization)

---

### [지도교수 피드백 반영 요약 (Revision Log)]

> **교수님 피드백**:  
> *"보완 후 진행 - KD가 PTQ의 정확도 손실을 줄이는지 검증한다는 연구 주제는 많은 관심을 받고 있는 적절한 주제이며, 데이터, 모델, 구현 경로도 비교적 구체적으로 사료됨. 그러나 다음과 같은 사항이 고려되어야 함.  
> - 증류와 양자화의 결합은 이미 선행연구가 있으므로, 동일한 결합이 주요 주제가 되기 어려움.  
> - 따라서 KD가 PTQ에 유리한 조건과 그렇지 않은 조건을 밝히는 것과 같이 연구 주제에 대한 변경이 필요해보임."*

#### 핵심 보완 및 연구 방향 피벗 (Pivot)
1. **단순 결합 검증 ➔ '경계 조건(Boundary Conditions)' 규명 연구로 전환**:  
   단순히 "KD+PTQ 결합 시 성능이 향상되는가"라는 기지의 사실 검증에서 벗어나, **"어떤 조건에서 KD가 PTQ의 성능 손실을 방어(유리)하고, 어떤 조건에서는 KD의 효과가 미미하거나 오히려 성능 붕괴/역효과를 초래(불리)하는가?"** 를 밝히는 조건부 실증 분석으로 연구 범위를 고도화함.
2. **3대 다차원 경계 축(Boundary Axes) 설정**:
   - **[축 1: 모델 아키텍처]** 표준 합성곱(ResNet-18) vs 깊이별 분리 합성곱(MobileNetV3-Small)
   - **[축 2: 증류 온도 및 스무딩 강도]** $T \in \{1, 2, 4, 8, 16\}$ (무완화 ~ 초고온 5단계) + Label Smoothing 대조군
   - **[축 3: 태스크 난이도 및 클래스 입도]** 10개 클래스(CIFAR-10) vs 100개 클래스(CIFAR-100)
3. **학술적/실용적 최종 성과물**:  
   엣지 AI 배포 환경에서 불필요한 연산 낭비를 막고 양자화 붕괴를 예방할 수 있는 **"KD-PTQ 적용 적합성 판별 의사결정 가이드라인(Decision Tree / Rule of Thumb)"** 도출.

#### 실험 환경 변경 (2026-10-12)
- 학습 환경을 Google Colab(T4)에서 **로컬 PC(RTX 5080 Laptop GPU, Core Ultra 9, RAM 32 GB)** 로 바꿔, 학습·양자화·벤치마크를 한 머신에서 수행.
- 늘어난 계산 자원에 맞춰 seed를 5개로, 온도를 5단계로 확장하고 Label Smoothing 대조군과 PTQ 설정 축(per-tensor/per-channel)을 추가 (§4.1, §5.1, §7 반영).

---

### 1. 프로젝트 개요 (Overview)
- **과목명**: 딥러닝 특론 (Advanced Deep Learning)
- **제출자**: 정보과학과 대학원 석사과정
- **프로젝트 주제**: 지식 증류(KD)를 적용한 경량 비전 신경망의 사후 정수 양자화(PTQ INT8) 적합성 경계 조건(Favorable vs. Unfavorable Conditions) 분석
- **실험 환경 (로컬 단일 머신)**: 
  - 하드웨어: Intel Core Ultra 9 (3세대, P-core/E-core 하이브리드), NVIDIA GeForce RTX 5080 Laptop GPU (VRAM 16 GB), RAM 32 GB, SSD 1 TB
  - 학습: PyTorch 2.x (Blackwell GPU를 지원하는 CUDA 12.8 이상 빌드), AMP 혼합 정밀도
  - 양자화 및 추론 벤치마크: 동일 머신 CPU, PyTorch FX Graph Mode PTQ (Intel oneDNN INT8 엔진), P-core 1개 고정 single-thread 측정

---

### 2. 연구 배경 및 문제의식 (Background & Problem Formulation)

최근 온디바이스 AI 및 엣지 컴퓨팅의 확산으로 **지식 증류(Knowledge Distillation, KD)** 와 **사후 정적 양자화(Post-Training Static Quantization, PTQ)** 의 결합은 필수적인 경량화 파이프라인으로 자리 잡았습니다.

선행연구(Polino et al., 2018; Li et al., 2022 등)는 KD가 제공하는 부드러운 로짓 분포(Dark Knowledge)가 일종의 정규화(Regularization) 역할을 수행하여 양자화 비트 수 축소에 따른 정보 손실을 일정 부분 완화할 수 있음을 보고하였습니다.

그러나 이러한 결합 효과는 **모든 신경망 구조와 모든 조건에서 일관되게 유효하지 않습니다**:
1. **아키텍처 불일치(Architecture Mismatch)**: Depthwise Separable Convolution을 사용하는 초경량 모델(MobileNetV3 등)은 채널별 활성화 편차와 가중치 이상치(Outlier)가 극심하여, 표준 합성곱(ResNet 등)과 달리 <u>채널별 스케일링(Per-channel)</u> 없는 단순 로짓 KD만으로는 PTQ 시의 급격한 정확도 붕괴(Accuracy Collapse)를 방어하지 못하는 현상이 관측됩니다.
2. **증류 온도에 따른 결정 경계 마진 왜곡(Logit Margin Distortion)**: 온도 파라미터($T$)는 추론이 아닌 학습 시 손실 함수에만 작용하는데, 고온($T \ge 8$)에서는 Hinton KD의 그래디언트가 Logit Matching($\frac{1}{2NT^2}(z_s - z_t)^2$) 형태로 수렴하며 Student의 로짓 동적 범위와 내부 활성화 통계량을 변형시킵니다. 이로 인해 클래스 간 분류 마진($z_{(1)} - z_{(2)}$)이 축소되거나 이상치 제어가 왜곡될 경우, INT8 균일 양자화 노이즈에 대한 내성이 약화되어 바닐라 모델보다 <strong>양자화 정확도</strong> 하락이 심화되는 역전 현상이 발생할 수 있습니다.
3. **태스크 복잡도에 따른 양자화 노이즈 임계치 한계(Task Granularity & Noise Floor)**: CIFAR-100과 같이 클래스 수가 많은 고차원 태스크에서는 정답 및 인접 오답 클래스 간의 로짓 마진 간격이 극도로 조밀해집니다. 이 환경에서는 Jacob et al.(2018)의 INT8 균일 양자화로 인해 발생하는 반올림 오차($\epsilon \sim U(-S/2, S/2)$)가 조밀해진 마진을 침범하여 <strong>클래스 예측 순위가 뒤바뀌는 현상(Prediction Flip)</strong>이 급증하며, 그 결과 KD가 전달한 정교한 다중 클래스 상대 관계 지식의 보존 효과가 양자화 노이즈 바닥에 묻혀 상쇄됩니다.

따라서 **"KD와 PTQ의 무조건적 결합"을 가정하는 기존 접근법을 탈피하여, "어떠한 조건에서 KD가 PTQ에 실질적으로 유리(Favorable)하며, 어떤 조건에서 무효하거나 불리(Unfavorable)한가?"라는 한계선(Boundary)을 규명하는 것은 엣지 배포 엔지니어링 및 딥러닝 경량화 학술 분야에서 매우 시급하고 중요한 연구 과제입니다.**

---

### 3. 연구 목표 및 가설 (Research Objectives & Hypotheses)

```mermaid
flowchart TD
    subgraph Boundary_Axes ["3대 경계 조건 분석 축 (Boundary Axes)"]
        Axis1["축 1. 아키텍처 특성\n(ResNet-18 vs MobileNetV3)"]
        Axis2["축 2. 증류 온도 강도\n(T = 1, 2, 4, 8, 16 + LS 대조군)"]
        Axis3["축 3. 태스크 복잡도\n(CIFAR-10 vs CIFAR-100)"]
    end

    subgraph Pipeline ["경량화 파이프라인"]
        Teacher["Teacher: ResNet-50"] --> KD["Hinton KD 학습"]
        KD --> PTQ["PyTorch PTQ (INT8)"]
    end

    subgraph Evaluation ["정량적 검증 및 의사결정 규칙"]
        Delta["양자화 손실폭 비교:\nΔAcc = Acc(FP32) - Acc(INT8)"]
        Kurtosis["가중치/활성화 분포 분석\n(Outlier 비율, Kurtosis)"]
        Rule["최종 배포 가이드라인\n(Decision Tree for KD-PTQ)"]
    end

    Boundary_Axes --> Pipeline --> Evaluation
```

#### 3.1 핵심 연구 목표
1. **아키텍처별 KD-PTQ 감응도 규명**: 일반 합성곱 기반 ResNet-18과 깊이별 분리 합성곱 기반 MobileNetV3-Small 간의 PTQ 정확도 보존율 차이를 측정하고, KD가 특정 레이어의 가중치 이상치 억제에 미치는 영향 분석.
2. **온도 파라미터($T$)에 따른 양자화 강건성 임계점(Critical Point) 도출**: $T \in \{1, 2, 4, 8, 16\}$ 및 $\alpha$ 변화에 따른 활성화 분포의 왜도(Skewness)/첨도(Kurtosis) 변화와 양자화 손실폭($\Delta \text{Acc} = \text{Acc}_{\text{FP32}} - \text{Acc}_{\text{INT8}}$) 간의 상관관계 규명.
3. **태스크 복잡도에 따른 증류 보존 한계선 분석**: 저차원(10개 클래스) 대비 고차원(100개 클래스) 환경에서 양자화 비트 해상도 한계가 KD 전이 정보에 미치는 병목 효과 검증.
4. **KD-PTQ 적용 의사결정 트리(Decision Tree) 제시**: 실험 결과를 바탕으로 모델 구조와 태스크 특성에 따라 KD 사전 적용이 권장되는 조건과 지양되어야 하는 조건을 정량적 체크리스트로 정립.

#### 3.2 연구 가설 (Testable Hypotheses)
- **가설 1 (아키텍처 경계 조건)**:  
  *표준 Conv 구조(ResNet-18)에서는 KD가 PTQ의 정확도 손실폭($\Delta \text{Acc}$)을 바닐라 대비 50% 이상 유의미하게 축소(유리한 조건)시키는 반면, Depthwise Separable Conv 구조(MobileNetV3)에서는 채널별 이상치 문제로 인해 단순 Logit KD만으로는 양자화 붕괴를 유의미하게 방어하지 못할 것이다(불리/한계 조건).*
- **가설 2 (온도 파라미터의 비단조성, Inverted-U Hypothesis)**:  
  *온도 $T \in \{1, 2, 4, 8, 16\}$와 PTQ 정확도 보존율 사이에는 역 U자형(Inverted-U) 관계가 존재할 것이다. 즉, 적정 온도($T \approx 2 \sim 4$)에서는 이상치 스무딩과 분류 경계 안정화로 최적의 PTQ 강건성을 보이나, 과도한 고온($T \ge 8$)에서는 로짓 매칭 수렴에 따른 분류 마진 축소로 인해 바닐라 모델보다도 PTQ 정확도 하락폭($\Delta \text{Acc}$) 및 예측 뒤집힘 비율(Flip Rate)이 심화되는 역효과(Unfavorable condition)가 나타날 것이다.*
- **가설 3 (태스크 복잡도 한계)**:  
  *CIFAR-10에서는 KD 적용 모델의 PTQ 손실 방어 효과가 뚜렷하지만, CIFAR-100과 같이 다중 클래스 간 로짓 마진($z_{(1)} - z_{(2)}$)이 극도로 좁은 환경에서는 INT8 정수 반올림 노이즈가 마진을 침범하여 예측 역전(Flip)이 급증하므로, KD의 PTQ 보존 이점이 급격히 감소할 것이다.*

---

### 4. 제안 방법론 및 세부 수식 (Methodology)

#### 4.1 지식 증류 손실 함수 및 온도 스케일링
$$\mathcal{L}_{total} = (1 - \alpha)\mathcal{L}_{CE}(y, \sigma(z_s)) + \alpha T^2 \mathcal{L}_{KL}\left(\sigma\left(\frac{z_s}{T}\right), \sigma\left(\frac{z_t}{T}\right)\right)$$
- <strong>Teacher 모델</strong>: CIFAR용 32×32 stem(3×3 conv1, maxpool 제거)이 적용된 <strong>ResNet-50</strong>을 동일 표준 프로토콜(100 에폭)로 처음부터(Scratch) 학습하여 확보 (데이터셋별 1개, 가중치 Freeze)
- <strong>Student 모델</strong>: <strong>ResNet-18</strong> 및 <strong>MobileNetV3-Small</strong> (CIFAR용 stem, 처음부터 100 에폭 학습)
- 실험 변수: $T \in \{1, 2, 4, 8, 16\}$ (주 실험 $\alpha=0.5$ 고정), 보조 ablation $\alpha \in \{0.3, 0.7\}$ ($T=4$), 대조군 Vanilla(CE) 및 Label Smoothing($\varepsilon=0.1$)

#### 4.2 사후 정적 양자화(PTQ INT8) 및 이상치 보정
학습 완료된 FP32 Student 가중치($W$)와 캘리브레이션 세트(1,000장)를 통과시켜 수집한 활성화($X$) 통계량을 기반으로 Jacob et al.(2018) 및 PyTorch oneDNN 표준에 따라 정수 사상을 수행합니다:

1. **가중치 양자화 (Symmetric Signed INT8, `qint8`)**:
   $$q_w = \text{clip}\left(\left\lfloor \frac{w}{S_w} \right\rceil, -128, 127\right), \quad S_w = \frac{\max(|w|)}{127}, \quad Z_w = 0$$
   - Per-tensor 및 Per-channel(출력 채널별 독립 스케일링) 2가지 방식을 비교 적용.

2. **활성화 양자화 (Affine Unsigned INT8, `quint8`)**:
   $$q_x = \text{clip}\left(\left\lfloor \frac{x}{S_x} \right\rceil + Z_x, 0, 255\right)$$
   $$S_x = \frac{r_{\max} - r_{\min}}{255}, \quad Z_x = \text{round}\left(- \frac{r_{\min}}{S_x}\right)$$
   - MinMax 및 Histogram(이상치 분위수 클리핑) Observer를 통해 $r_{\min}, r_{\max}$ 결정.

- **캘리브레이션 관찰 지표**:
  - 활성화 텐서의 첨도(Kurtosis) 및 상위 0.1% 이상치(Outlier) 비율
  - FP32 대비 INT8 양자화 시 발생하는 코사인 유사도(Cosine Similarity) 저하율 및 Logit SQNR(dB)

---

### 5. 실험 설계 및 비교 매트릭스 (Experimental Setup)

#### 5.1 실험 구성 (Ablation Matrix)
**학습 축**: 2 (모델) $\times$ 2 (데이터셋) $\times$ 7 (학습 기법) $\times$ 5 (seed) = **140회 학습** + α ablation 20회 + Teacher 2회. 우선순위 Tier로 나누어 진행합니다 (세부는 [experiment_plan.md](/posts/kd-ptq-experiment-plan/) §4).

| 조건 그룹             | 모델 아키텍처                 | 데이터셋           | 학습 기법 (Training Scheme)               | 양자화 정밀도           | 검증 목적 (Hypothesis Check)                  |
| :---------------- | :---------------------- | :------------- | :------------------------------------ | :---------------- | :---------------------------------------- |
| **Control**       | ResNet-18 / MobileNetV3 | CIFAR-10 / 100 | Vanilla (CE Loss)                     | FP32 / INT8 (PTQ) | 기준 베이스라인 성능 및 바닐라 양자화 손실폭 측정              |
| **Control-LS**    | ResNet-18 / MobileNetV3 | CIFAR-10 / 100 | Label Smoothing ($\varepsilon=0.1$)   | FP32 / INT8 (PTQ) | KD 효과가 Teacher 지식 때문인지, 단순 타깃 스무딩 때문인지 분리 |
| **Exp 0 (무완화)**   | ResNet-18 / MobileNetV3 | CIFAR-10 / 100 | KD ($T=1.0, \alpha=0.5$)              | FP32 / INT8 (PTQ) | 온도 곡선의 하한 기준점                             |
| **Exp 1 (온도 저온)** | ResNet-18 / MobileNetV3 | CIFAR-10 / 100 | KD ($T=2.0, \alpha=0.5$)              | FP32 / INT8 (PTQ) | 저온 스무딩의 양자화 방어 효과                         |
| **Exp 2 (온도 적정)** | ResNet-18 / MobileNetV3 | CIFAR-10 / 100 | KD ($T=4.0, \alpha=0.5$)              | FP32 / INT8 (PTQ) | 최적 완화 지점에서의 PTQ 손실 방어율 검증                 |
| **Exp 3 (온도 고온)** | ResNet-18 / MobileNetV3 | CIFAR-10 / 100 | KD ($T=8.0, \alpha=0.5$)              | FP32 / INT8 (PTQ) | **[불리 조건 검증]** 과도한 스무딩에 따른 양자화 붕괴 여부      |
| **Exp 4 (초고온)**   | ResNet-18 / MobileNetV3 | CIFAR-10 / 100 | KD ($T=16.0, \alpha=0.5$)             | FP32 / INT8 (PTQ) | 온도 곡선의 상한, logit matching 극한에서의 역 U자 검증   |
| **Aux (α)**       | ResNet-18 / MobileNetV3 | CIFAR-100      | KD ($T=4.0, \alpha \in \{0.3, 0.7\}$) | FP32 / INT8 (PTQ) | 증류 가중치의 보조 영향                             |

**양자화 축 (재학습 없이 모든 체크포인트에 적용)**: 가중치 per-tensor vs per-channel, Observer MinMax vs Histogram, 캘리브레이션 seed 3개. INT8 손실폭이 지나치게 작으면 W4A8 fake-quant stress 조건을 추가합니다. 깊이별 분리 합성곱 구조의 양자화 붕괴가 KD 때문인지 양자화 granularity 때문인지 구별하기 위한 장치입니다.

#### 5.2 핵심 평가 지표 (Evaluation Metrics)
1. **양자화 정확도 보존율 (Accuracy Retention Rate, ARR)**:
   $$\text{ARR} = \frac{\text{Top-1 Acc}_{\text{INT8}}}{\text{Top-1 Acc}_{\text{FP32}}} \times 100 \quad (\%)$$
2. **양자화 정확도 하락폭 (Quantization Degradation Gap, $\Delta \text{Acc}$)**:
   $$\Delta \text{Acc} = \text{Top-1 Acc}_{\text{FP32}} - \text{Top-1 Acc}_{\text{INT8}} \quad (\%p)$$
   - *유리한 조건 판별 기준*: $\Delta \text{Acc}_{\text{KD}} < \Delta \text{Acc}_{\text{Vanilla}}$ (차이가 통계적으로 유의미한 경우)
   - *불리한 조건 판별 기준*: $\Delta \text{Acc}_{\text{KD}} \ge \Delta \text{Acc}_{\text{Vanilla}}$ (KD가 오히려 양자화 손실을 키우거나 차이가 없는 경우)
3. **양자화 민감 지표**:
   - Flip rate (FP32 대비 INT8에서 예측이 바뀐 test 샘플 비율), Logit SQNR(dB) ➔ ΔAcc가 작을 때 차이를 더 민감하게 포착
4. **가중치/활성화 통계 지표**:
   - 레이어별 최대 활성화 값($\max |X|$), 첨도(Kurtosis) ➔ 이상치 밀집도 정량화
5. **실제 하드웨어 지연 시간 및 압축비**:
   - 로컬 CPU(Intel Core Ultra 9) **P-core 1개 고정**, single-thread 단일 배치 추론 시간(ms, warm-up 20회 후 200회 측정의 중앙값과 IQR). 보조로 E-core 고정 측정값도 보고
   - 동일 아키텍처라면 학습 방식(KD/Vanilla)에 따라 latency가 달라지지 않으므로, **2 아키텍처 × {FP32, INT8}** 4개 구성만 측정
   - 모델 파일 크기(MB, FP32 대비 INT8 압축률 약 75% 달성 여부)

---

### 6. 주차별 추진 일정 (6주 기준 계획)

| 주차 | 단계명 | 세부 마일스톤 및 수행 작업 | 산출물 (Deliverables) |
| :--- | :--- | :--- | :--- |
| **1주차** | **연구 설계 및 파이프라인 셋업** | - 로컬 PC(RTX 5080 Laptop) PyTorch(CUDA 12.8 이상 빌드) 환경 구성 및 FX Graph Mode PTQ 런타임 검증<br>- GPU 메모리 기반 CIFAR-10/100 파이프라인, CIFAR용 stem ResNet-18 / MobileNetV3-Small 검증 및 Teacher(ResNet-50) 학습 시작 | 환경 검증 로그(`requirements.txt`)<br>Sanity check 결과 |
| **2주차** | **Teacher 확보, Pilot 및 Tier 1 착수** | - Teacher 2개 성능 및 온도별 soft target 엔트로피 검증<br>- Pilot(ResNet-18/CIFAR-100, Vanilla vs KD-T4)으로 학습 시간, 동시 실행 수, ΔAcc 크기 측정 및 stress 축 포함 여부 결정<br>- Tier 1(Vanilla/LS/KD-T2·4·8, seed 0~2) 학습 착수 | Teacher 가중치(`.pth`)<br>Pilot 결과 및 Gate 결정 기록 |
| **3주차** | **KD 온도($T$)별 증류 실험** | - Tier 1~3 학습 진행($T \in \{1, 2, 4, 8, 16\}$, seed 0~4)<br>- 완료된 체크포인트부터 PTQ sweep 병행 | KD 학습 로그<br>가중치 히스토그램 플롯 |
| **4주차** | **사후 양자화(PTQ) 및 경계 조건 측정** | - Tier 4(α ablation) 완료<br>- 전체 체크포인트에 동일 캘리브레이션 프로토콜로 PTQ 설정(P1~P3, 필요 시 P4) 적용, ARR / ΔAcc / Flip rate 산출<br>- P-core 고정 CPU Latency 측정 | 양자화 결과 CSV 및 logit `.npz`<br>Ablation Matrix 결과표 |
| **5주차** | **다차원 통계 분석 및 파레토 분석** | - 아키텍처별 / 온도별 / 데이터셋별 / PTQ 설정별 유리·불리 조건 통계 검정(혼합모델, 온도 곡선 2차항 검정)<br>- Accuracy vs Latency 파레토 곡선 도출 | 파레토 프론티어 산점도<br>KD-PTQ 적용 규칙표 |
| **6주차** | **최종 보고서 작성 및 결론 도출** | - 텀프로젝트 최종 보고서(.docx / .pdf) 작성<br>- 실험 결과 고찰 및 엣지 배포 실무 가이드라인 완성 | 최종 연구 보고서<br>발표 슬라이드 |

---

### 7. 로컬 단일 머신 환경에서의 실현 가능성 (Feasibility Strategy)

1. **단일 머신 통합 파이프라인**:  
   학습(GPU), PTQ 변환, INT8 평가, Latency 측정(CPU)을 모두 같은 로컬 PC와 같은 소프트웨어 스택에서 수행하여, 클라우드와 로컬을 오가며 생기는 환경 차이를 없애고 재현성을 높임. 코드, 데이터, 체크포인트는 클라우드 동기화 폴더 밖의 로컬 SSD 영문 경로에 두고, 최종 결과표와 그림만 문서 폴더로 옮김.
2. **Teacher 기준 모델 학습**:  
   Teacher(ResNet-50)는 Student와 동일하게 CIFAR용 32×32 stem(3×3 conv1, maxpool 제거)을 적용한 뒤 표준 프로토콜(100 에폭, SGD Nesterov, Cosine Annealing)로 처음부터(Scratch) 학습하고, 데이터셋별로 1개씩 고정(Freeze)하여 모든 Student 실험에 공통으로 사용.
3. **GPU 처리량 최적화**:  
   CIFAR 전체를 GPU 메모리(VRAM 16 GB)에 올리고 데이터 증강(augmentation)도 순수 GPU 벡터화 연산(`F.pad` + `torch.gather`)으로 이미지별 독립 처리하여 CPU 데이터 로딩 및 CPU-GPU 동기화 병목을 제거하고, 경량 모델 2~3개를 동시에 학습시켜 GPU 활용도를 높임. Student는 모든 조건에서 동일하게 100 에폭(pilot에서 확정) 학습.
4. **우선순위(Tier) 기반 실행**:  
   전체 약 160회 학습을 필수(Tier 1, 60 run) → 통계 강화(Tier 2) → 온도 곡선 확장(Tier 3) → α ablation(Tier 4) 순서로 진행. 연속 가동 시 약 1~2일 소요(추정, pilot에서 측정 후 갱신)로 보며, 시간이 부족하면 하위 Tier부터 줄여도 핵심 결론은 유지되도록 설계.
5. **Latency 측정 통제**:  
   하이브리드 CPU(P-core/E-core)이므로 측정 프로세스를 P-core 하나에 고정하고, GPU 학습을 멈추고 AC 전원과 고정 전원 모드에서 측정. 고성능 노트북 CPU는 엣지 기기가 아니므로, Latency는 "x86 CPU에서의 INT8 대 FP32 상대 속도"를 보여주는 대리 지표로 해석하며, 보조로 E-core 고정 측정값을 함께 보고.

> 세부 실행 절차는 [experiment_plan.md](/posts/kd-ptq-experiment-plan/) 참조.

---

### 8. 기대 효과 및 학술적 기여 (Expected Outcomes)

- **학술적 기여 (Novelty)**:  
  단순한 "KD + PTQ 조합"의 반복 실험을 탈피하여, **"어떤 네트워크 구조와 하이퍼파라미터 조건에서 KD가 PTQ의 정밀도 붕괴를 실질적으로 방어하며, 어떤 조건에서는 무효하거나 유해한가"** 라는 학술적 경계 조건(Boundary Conditions)을 실증적으로 증명.
- **실용적 기여 (Practical Impact)**:  
  엣지 디바이스 및 모바일 환경에 딥러닝 모델을 배포하려는 엔지니어들에게 <strong>"무작정 KD를 적용하기 전에 확인해야 할 모델 구조별·태스크별 사전 체크리스트와 최적 온도 설정 가이드(Rule of Thumb)"</strong>를 제공.

---

### 9. 주요 참고 문헌 (References)

1. Hinton, G., Vinyals, O., & Dean, J. (2015). *Distilling the Knowledge in a Neural Network*. arXiv preprint arXiv:1503.02531.
2. Jacob, B., et al. (2018). *Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference*. IEEE/CVF CVPR.
3. Polino, A., Pascanu, R., & Alistarh, D. (2018). *Model Compression via Distillation and Quantization*. International Conference on Learning Representations (ICLR).
4. Howard, A., et al. (2019). *Searching for MobileNetV3*. IEEE/CVF International Conference on Computer Vision (ICCV).
5. Gholami, A., et al. (2022). *A Survey of Quantization Methods for Efficient Neural Network Inference*. Low-Power Computer Vision, CRC Press.
6. Li, Y., et al. (2022). *Q-ViT: Fully Quantized Vision Transformer with Distillation*. Advances in Neural Information Processing Systems (NeurIPS), 35.
