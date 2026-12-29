---
title: "KD-PTQ 실험 파이프라인 코드 아키텍처 및 구현 명세"
date: 2026-10-18T17:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["Quantization", "Knowledge Distillation", "PyTorch", "Software Architecture"]
series: ["KD-PTQ 경계 조건 실증 분석"]
series_order: 6
summary: "Teacher 학습부터 다중 시드 학생 큐 오케스트레이션, FX Graph Mode 비동기 INT8 PTQ 스윕, 메커니즘 통계 분석까지의 모듈 아키텍처를 정리합니다."
math: true
---

> **프로젝트**: 지식 증류(KD) 기반 사후 양자화(PTQ)의 경계 조건 분석  
> **기준 문서**: [term_project_proposal.md](/posts/kd-ptq-research-proposal/), [experiment_plan.md](/posts/kd-ptq-experiment-plan/)  
> **실행 환경**: 로컬 머신 (Intel Core Ultra 9, RTX 5080 Laptop GPU 16GB, RAM 32GB, Windows 11)  
> **작업 디렉터리**: `D:\dev\kdptq\`  
> **동기화 타겟**: `<문서-보관함>/term-project/`

---

## 1. /grill-me 인터뷰를 통한 6대 핵심 설계 결정

1. **착수 전략**: 전체 모듈을 먼저 코드로 완결 구축한 후 단계별 실행 (사전 파이프라인 완결성 확보).
2. **GPU Concurrency**: GPU당 **최대 2개 프로세스 동시 병렬 실행** (VRAM 16GB 내 OOM 방지 및 랩탑 발열/서멀 쓰로틀링 방지).
3. **PTQ Sweep 구동 방식**: **비동기 파이프라인(Overlap)** 적용 (학생 모델 체크포인트 생성 즉시 백그라운드 CPU에서 PTQ 변환 및 `.npz` 덤프 병행).
4. **Latency 벤치마크**: **독립형 정밀 측정 도구**로 분리 (`psutil`을 통해 P-core 1개에 물리적 고정, 시스템 유휴 상태에서 단독 측정).
5. **스트레스 양자화(P4 W4A8)**: 코드 내에 Fake-Quantization 모듈을 기본 탑재하고 `--enable-p4` 플래그로 활성화 제어.
6. **결과물 자동 동기화**: `D:\dev\kdptq\results\`에 마스터 데이터를 생성하고, 최종 요약 CSV 및 시각화 그림을 Obsidian 프로젝트 디렉터리로 자동 복사.

---

## 2. 전체 시스템 아키텍처 및 데이터 흐름

```mermaid
flowchart TD
    subgraph DataPipeline ["데이터 & 하드웨어 최적화 파이프라인"]
        CIFAR["CIFAR-10 / CIFAR-100"] -->|통째 VRAM 적재 (data_gpu.py)| VRAM["GPU 텐서 (약 150MB)"]
        VRAM -->|GPU 고속 증강| AUG["GPUAugmenter (Crop+Flip)"]
        AUG --> CALIB["고정 캘리브레이션 1,000장"]
    end

    subgraph Phase1 ["Phase 1: Teacher 확보"]
        T_Script["train_teacher.py"] --> T_Weights["Teacher 체크포인트\n(ResNet-50 for C10/C100)"]
        T_Weights --> T_Diag["teacher_diagnostics.json\n(온도별 엔트로피, Logit Norm)"]
    end

    subgraph Phase2_3 ["Phase 2 & 3: Pilot & 큐 오케스트레이션"]
        T_Weights --> Queue["오케스트레이터: run_queue.py\n(GPU 2개 병렬, 멱등성 재개, Tier 순차)"]
        Queue --> StudentRuns["Tier 1~4 학생 모델 학습 (총 140+ run)\n{Vanilla, LS, KD-T1~16} x 2 Models x 5 Seeds"]
        StudentRuns --> Ckpts["체크포인트 저장 (.pth)"]
    end

    subgraph Phase4 ["Phase 4: PTQ Sweep & 벤치마크"]
        Ckpts -->|체크포인트 생성 즉시 비동기 트리거| PTQ_Runner["ptq_sweep.py (CPU 비동기)"]
        CALIB --> PTQ_Runner
        PTQ_Runner --> P_Eval["P1~P3 (옵션 P4) 정수 변환"]
        P_Eval --> Dump["예측/로짓 덤프 (.npz) 및 runs_summary.csv"]
        Ckpts -.->|유휴 상태 단독 실행| Latency["bench_latency.py (P-core 1개 고정)"]
    end

    subgraph Phase5_6 ["Phase 5 & 6: 메커니즘 분석 및 자동 동기화"]
        Dump --> Mech["analyze_mechanism.py\n(Kurtosis, 마진별 Flip Rate, Outlier)"]
        Dump --> Stats["generate_report.py\n(역 U자 2차항 회귀, 4분면 판정, 플롯 생성)"]
        Stats -->|자동 복사| Obsidian["Obsidian 프로젝트 디렉터리\n(runs_summary.csv, figures/)"]
    end
```

---

## 3. 구현 대상 전체 소스코드 명세

모든 소스코드는 `D:\dev\kdptq\code\src\` 경로에 위치합니다:

### 1) 기구현 모듈 (점검 및 유지보수)
* `models.py`: CIFAR 32x32 전용 stem이 적용된 ResNet-18, ResNet-50, MobileNetV3-Small.
* `losses.py`: Vanilla CE, Label Smoothing, Hinton KD ($T^2$ 보정 손실).
* `data_gpu.py`: GPU 메모리 직접 로딩 및 고속 배치 데이터 증강.
* `ptq.py`: FX Graph Mode 기반 P1(Per-tensor), P2(Per-channel), P3(Histogram), **[신규 추가] P4(W4A8 Fake-quant)** 구현.
* `train.py`: 단일 학생 모델 학습 실행기 (AMP, Cosine LR, 체크포인트 저장).
* `sanity_check.py`: 파이프라인 무결성 점검 스크립트.

### 2) 신규 구현 모듈 명세
* **`train_teacher.py`**:
  * CIFAR용 32×32 stem이 적용된 ResNet-50 CIFAR-10 ($\ge 95\%$) 및 CIFAR-100 ($\ge 78\%$) 100 에폭 Scratch 학습.
  * 온도 $T \in \{1, 2, 4, 8, 16\}$별 소프트 타겟 엔트로피 측정 및 진단 결과 저장.
* **`run_pilot.py`**:
  * ResNet-18 / CIFAR-100 / {Vanilla, KD-T4} 파일럿 4개 run 실행.
  * 1 run당 소요 시간 및 VRAM 측정, $|\Delta\Delta\text{Acc}|$ vs Seed 편차 비교를 통한 Gate 판정.
* **`run_queue.py`**:
  * GPU 2개 프로세스 병렬 관리 오케스트레이터.
  * Tier 1(60 run) $\to$ Tier 2(40 run) $\to$ Tier 3(40 run) $\to$ Tier 4(20 run) 큐 처리.
  * 체크포인트 존재 시 건너뛰는 멱등성 및 비동기 `ptq_sweep.py` 백그라운드 트리거 탑재.
* **`ptq_sweep.py`**:
  * 단일 체크포인트 또는 전체 체크포인트 디렉터리를 대상으로 P1, P2, P3 (옵션 P4) 정수 변환.
  * 10k test set 예측/로짓을 float16 `.npz`로 압축 저장 및 `results/runs_summary.csv` 실시간 업데이트.
* **`bench_latency.py`**:
  * `psutil` 기반 Intel Core Ultra 9 P-core 1개 고정 (`cpu_affinity`).
  * 2 아키텍처 $\times$ {FP32, INT8} 총 4개 구성에 대해 20회 warm-up 후 200회 측정 (중앙값 및 IQR 산출).
* **`analyze_mechanism.py`**:
  * 레이어별 가중치/활성화 Kurtosis 및 Outlier 비율 계산.
  * 마진($z_{(1)} - z_{(2)}$) 구간별 Flip Rate 곡선 계산.
* **`generate_report.py`**:
  * 온도 $T$에 따른 역 U자형 2차 회귀곡선 검정 및 플롯 생성.
  * 4분면 유리/불리 배포 의사결정 규칙표 산출.
  * 최종 산출물(CSV, figures/)을 Obsidian 디렉터리로 자동 복사.

---

## 4. 디렉터리 구성도

```text
D:\dev\kdptq\
├── .venv/                     # Python 3.11 + PyTorch cu128 가상환경
├── data/                      # CIFAR-10/100 원본 데이터
├── checkpoints/               # 학습된 체크포인트 (.pth)
│   ├── teacher/               # resnet50_cifar10.pth, resnet50_cifar100.pth
│   └── students/              # 학생 모델 체크포인트
├── results/                   # 실험 산출물
│   ├── logits/                # sample-level .npz 덤프
│   ├── runs_summary.csv       # 통합 결과 테이블
│   └── figures/               # 시각화 그래프
└── code/
    └── src/
        ├── models.py
        ├── losses.py
        ├── data_gpu.py
        ├── ptq.py             (P4 W4A8 추가)
        ├── train.py
        ├── sanity_check.py
        ├── train_teacher.py   [신규]
        ├── run_pilot.py       [신규]
        ├── run_queue.py       [신규]
        ├── ptq_sweep.py       [신규]
        ├── bench_latency.py   [신규]
        ├── analyze_mechanism.py [신규]
        └── generate_report.py [신규]
```
