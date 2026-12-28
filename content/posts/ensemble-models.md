---
title: "앙상블 모델(Ensemble Model)의 원리와 딥러닝 활용"
date: 2026-10-09T09:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["AI", "Deep Learning", "Ensemble", "Knowledge Distillation"]
summary: "편향-분산 트레이드오프 관점에서의 앙상블 원리, 보팅·배깅·부스팅·스태킹 4대 기법, Deep Ensembles·SWA·TTA 및 지식 증류(Teacher-Student)와의 연결고리를 정리합니다."
math: true
---

Ensemble 모델은 하나의 강력한 모델 대신 여러 개의 개별 모델(Base Learner)을 결합하여 더 우수한 예측 성능과 일반화 능력을 얻는 머신러닝/딥러닝 기법.

흔히 "백지장도 맞들면 낫다" 혹은 "집단지성의 원리(Wisdom of Crowds)"로 비유된다. 여러 전문가가 각자의 관점에서 의견을 내고 이를 종합하면, 한 명의 독단적인 판단보다 오류가 줄어드는 원리와 같다.

## 1. 왜 앙상블을 쓰면 성능이 좋아지는가? (이론적 배경)
앙상블의 수학적 핵심은 **편향-분산 트레이드오프(Bias-variance Tradeoff)** 와 **오차의 독립성(Uncorrelated Errors)** 에 있다.
- **오차 감소 효과**
  - 각 모델이 범하는 오차가 서로 독립적이라면, $N$개의 모델을 평균낼 때 분산(오버피팅 위험)은 이론적으로 최대 $\frac{1}{N}$ 수준으로 감소한다. 즉, A 모델이 틀리더라도 B, C 모델이 맞히면 전체 예측은 정답에 가까워진다.
- **일반화 성능(Generalization) 극대화**
  - 단일 모델은 특정 훈련 데이터 노이즈에 과적합(Overfitting)되기 쉽지만, 서로 다른 특성을 가진 모델들을 결합하면 노이즈에 강건해진다.

## 2. 대표적인 앙상블 기법 네 가지

| 기법 | 핵심 메커니즘 | 목표 | 대표 알고리즘/예시 |
| :--- | :--- | :--- | :--- |
| 보팅 / 애버리징 (Voting / Averaging) | 서로 다른 알고리즘들을 독립적으로 학습 후 다수결(Hard) 또는 확률 평균(Soft)으로 결합 | 단순 분산 감소 | ResNet + EfficientNet + ViT 출력 평균 |
| 배깅(Bagging) | 데이터를 복원 추출(Bootstrap)하여 만든 여러 부분 집합으로 병렬 학습 후 집계 | 분산(Variance) 감소 (오버피팅 방지) | Random Forest |
| 부스팅(Boosting) | 이전 모델이 틀린 샘플에 가중치를 주며 모델을 <strong>순차적(Sequential)</strong>으로 이어붙임 | **편향(Bias) 감소** (언더피팅 해결) | XGBoost, LightGBM, CatBoost |
| 스태킹(Stacking) | 여러 모델의 예측값을 새로운 입력 피처(Feature)로 삼아 <strong>메타 모델(Meta-Learner)</strong>을 학습 | 복합적인 예측력 확보 | 대회(Kaggle 등) 상위권 파이프라인 |

## 3. 현대 딥러닝에서의 앙상블 기법
전통적인 트리 모델과 달리, 딥러닝은 모델 1개를 학습시키는 데에도 많은 자원이 들기 때문에 다음과 같은 효율적인 앙상블 방식들을 주로 사용한다.

### 1. Deep Ensembles
- 동일한 구조의 신경망을 서로 다른 Random Seed(초기 가중치 및 데이터 셔플링 순서)로 3~5개 독립 학습한 뒤 Softmax 확률을 평균한다.
- 단순하지만 성능 향상 및 **불확실성 추정(Uncertainty Estimation)** 에서 가장 신뢰성 높은 베이스라인으로 꼽힌다.

### 2. Snapshot Ensembles / SWA (Stochastic Weight Averaging)
- 하나의 모델을 학습시키는 과정에서 Cosine Annealing 같은 주기적 러닝 레이트(Cyclical LR)를 적용해 여러 로컬 미니마(Local Minima)를 순회하며 가중치를 저장하거나 평균 낸다.
- **추가 학습 비용 없이 1번의 학습으로 앙상블 효과**를 낸다.

### 3. TTA (Test-Time Augmentation)
- 모델을 여러 개 만드는 대신, 테스트할 이미지 1장을 좌우 반전, 크기 조절, 크롭 등 여러 버전으로 변형하여 모델에 넣고 그 예측값들을 평균한다.

## Teacher-Student 모델과의 연결고리
앞서 다룬 **Teacher-Student(지식 증류)** 와 앙상블은 매우 밀접한 관계가 있다.
- 현실의 딜레마: 대회나 연구에서 최고 성능을 찍으려면 앙상블을 쓰면 되지만, 서비스 환경에서는 모델 5~10개를 동시에 추론할 수 없다. (속도 저하, 메모리 부족)
- 해결책
  - Teacher = 거대한 앙상블 모델들(성능 극대화)
  - Student = 단 하나의 가벼운 단일 모델 (속도 극대화)
  - 앙상블 모델 전체의 예측 확률(Soft Target)을 단일 Student 모델 하나에 학습시켜 **앙상블 수준의 높은 성능을 가진 단일 경량 모델**을 만들어내는 것이 지식 증류(Geoffrey Hinton 논문)의 시초였다.
