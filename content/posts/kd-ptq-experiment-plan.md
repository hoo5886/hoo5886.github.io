---
title: "KD-PTQ 실험 수행 계획서 (60 Checkpoints × 3 PTQ Sweep)"
date: 2026-10-18T15:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["Quantization", "Knowledge Distillation", "PTQ", "PyTorch"]
series: ["KD-PTQ 경계 조건 실증 분석"]
series_order: 5
summary: "ResNet-18과 MobileNetV3-Small을 대상으로 온도(T), Label Smoothing 대조군, 3종 PTQ 옵저버(P1·P2·P3) 교란 요인을 통제하는 단계별 실험 수행 명세입니다."
math: true
---

## KD 기반 PTQ의 경계 조건 분석: 실행 설계서

> 기준 문서: [term_project_proposal.md](/posts/kd-ptq-research-proposal/), [paper_summary.md](/posts/kd-ptq-paper-summary/)
> 상태: **Draft v2.2 (GPU 증강 벡터화 및 Teacher Scratch 학습 프로토콜 반영 완료, pilot 결과에 따라 수정 예정)**

| 버전 | 일시 (날짜/시간) | 구분 | 변경 내용 |
| :--- | :--- | :--- | :--- |
| **v1** | 2026-10-12 | 최초 작성 | 최초 작성 (Colab T4에서 학습, 로컬 CPU에서 PTQ) |
| **v2** | 2026-10-12 | 환경 통합 | **실험 환경을 로컬 PC 하나로 통합.** 계산 자원이 늘어난 만큼 seed 3→5, T 3→5단계, LS 대조군 정식 포함, α ablation 확대, 학습 Tier 도입. 작업 경로 분리, GPU 메모리 기반 데이터 처리, P-core 고정 latency 측정 추가 |
| **v2.1** | 2026-10-18 15:23 | 정합성 보완 | **제안서(proposal) 최신본과 불일치 항목 동기화**: (1) Phase 0 작업 경로 통일(`D:\dev\kdptq\code`), (2) PTQ 엔진 표기(`onednn`/`x86`) 제안서와 정합화, (3) 참고문헌 6번(Li et al., 2022 Q-ViT) 반영 상태 갱신 |
| **v2.2** | 2026-10-18 19:10 | 파이프라인 최적화 | **(1) GPU 데이터 증강 벡터화(`F.pad` + `torch.gather`)**: CPU-GPU 동기화 병목 및 `transforms_v2` 배치 동일 크롭 문제를 해결하고 배치 내 이미지별 독립 증강 보장 (~0.14 ms/batch), **(2) Teacher 학습 방식 통일**: CIFAR용 32×32 stem이 적용된 ResNet-50을 동일 표준 프로토콜(100 epoch Scratch)로 학습하도록 코드·제안서 정합화 |

> [!NOTE]
> 문서 안의 수치 예측(예상 ΔAcc 크기, 학습 시간 등)은 **출처 없는 사전 추정치**이며 〔추정〕으로 표시했습니다. Phase 2 pilot에서 실제로 측정한 값으로 바꿔야 합니다.

---

## 0. 한 줄 요약

**"Teacher는 고정하고, Student 학습 방식(Vanilla / LS / KD-T1·2·4·8·16)만 바꾼다. 학습된 체크포인트 하나에 PTQ 설정 여러 개를 적용한다. 이렇게 '학습이 만든 분포'와 '양자화 방식'의 영향을 따로 떼어서 측정한다."**

PTQ는 재학습이 필요 없고 CPU에서 몇 초면 끝납니다. 그래서 <strong>비용이 드는 축(학습)</strong>은 Tier로 나눠 우선순위대로 돌리고, <strong>비용이 거의 없는 축(PTQ 설정, 캘리브레이션)</strong>은 넓게 탐색합니다.

---

## 1. 실험 환경 (로컬 단일 머신)

### 1.1 하드웨어

| 구성 | 사양 | 실험에서의 역할 |
|---|---|---|
| GPU | NVIDIA GeForce RTX 5080 Laptop, VRAM 16 GB (driver 591.74 확인) | Teacher, Student 학습. 2~3개 run 동시 실행 |
| CPU | Intel Core Ultra 9 (3세대, P-core/E-core 하이브리드) | PTQ 변환, INT8 추론 평가, latency 측정 |
| RAM | 32 GB | CIFAR 전체를 메모리에 올리고, 분석 시 logit `.npz` 로딩 |
| 저장장치 | 1 TB SSD | 체크포인트(run당 수십 MB), logit `.npz`(float16 기준 전체 수 GB) |

학습과 양자화를 **같은 머신, 같은 소프트웨어 스택**에서 수행하므로 v1의 "Colab ↔ 로컬 환경 차이" 위험이 사라집니다.

### 1.2 소프트웨어

- **PyTorch는 CUDA 12.8 이상으로 빌드된 버전 필수.** RTX 50 시리즈(Blackwell, compute capability 12.0)는 예전 CUDA 빌드에서 인식되지 않습니다. (2026-10-12 확인: PyTorch 2.11.0+cu128 정상 설치 완료)
  ```powershell
  cd D:\dev\kdptq
  .\.venv\Scripts\Activate.ps1
  python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_capability(), torch.backends.quantized.supported_engines)"
  ```
  - 통과 기준: capability가 `(12, 0)`이고, quantized engine 목록에 `onednn`이 있어야 함
  - 설치한 버전은 `requirements.txt`에 고정 (`pip freeze`)
- OS는 **Windows 네이티브로 실행**합니다. `torch.compile`은 Windows에서 Triton 지원이 제한적이라 사용하지 않고, AMP와 `channels_last`만으로 속도를 확보합니다. 컴파일이 꼭 필요해지면 그때 WSL2를 검토합니다.

### 1.3 작업 경로 분리

> [!IMPORTANT]
> 현재 Obsidian 폴더(`<클라우드-동기화-폴더>\...`)는 **Google Drive 동기화 폴더**이고 경로에 한글과 공백이 있습니다. 여기에 체크포인트나 `.npz`를 쓰면 동기화 부하, 파일 잠금, 경로 인코딩 오류가 생길 수 있습니다.

| 위치 | 내용 |
|---|---|
| `D:\dev\kdptq\` (로컬 SSD, 영문 경로) | 코드(git 저장소), 데이터셋, 체크포인트, `.npz`, 로그 |
| Obsidian `term project/` | 계획서, 최종 결과표(`runs_summary.csv`), 그림(`figures/`), 보고서 |

### 1.4 장시간 실행 시 노트북 설정

- AC 전원 연결, Windows 전원 모드 "최고 성능", **절전/최대 절전 비활성화**
- Windows Update 자동 재시작 일시 중지
- `nvidia-smi --query-gpu=temperature.gpu,clocks.sm,power.draw --format=csv -l 60`로 온도와 클럭을 기록. 열 때문에 클럭이 떨어지면(thermal throttling) 학습 시간은 늘어나지만 결과에는 영향이 없습니다. 단, latency 측정에는 영향을 주므로 §4 Phase 4에서 따로 통제합니다.

---

## 2. 실험 전에 계획서에서 정리할 점 (Pre-flight Fixes)

| #   | 위치                    | 문제                                                                         | 수정 제안                                                                      | 반영 상태         |
| --- | --------------------- | -------------------------------------------------------------------------- | -------------------------------------------------------------------------- | ------------- |
| F1  | proposal §4.1 vs §5.1 | α 값이 서로 다름                                                                 | 본 실험은 α=0.5로 고정, α는 보조 ablation                                            | ✅ proposal 반영 |
| F2  | 가설 2 근거               | T는 학습할 때 loss 안에서만 쓰이므로 "INT8 언더플로우" 설명은 맞지 않음                             | <strong>"T가 Student의 logit 스케일과 활성화 분포를 바꾸고, 그 분포가 PTQ 오차를 결정한다"</strong>로 다시 서술 (§3.2) | ✅ proposal 반영 |
| F3  | 가설 3 근거               | 양자화되는 것은 soft target이 아니라 Student 네트워크                                     | <strong>"logit margin이 좁아지면 양자화 노이즈 때문에 예측이 뒤집히는 비율(flip)이 늘어난다"</strong>로 다시 서술 (§3.2) | ✅ proposal 반영 |
| F4  | 가설 1                  | ResNet-18 INT8 ΔAcc는 매우 작을 가능성〔추정: <0.5%p〕                                 | flip rate와 logit SQNR을 함께 주지표로 사용, 필요하면 W4A8 stress 축 추가                   | 본 계획에 반영      |
| F5  | MobileNetV3 붕괴        | per-tensor 가중치 양자화 탓일 수 있음 (Krishnamoorthi 2018; Nagel et al. 2019 ※검증 필요) | PTQ granularity를 2차 축으로 추가                                                 | ✅ proposal 반영 |
| F6  | "유리" 정의               | 강건성과 배포 효용은 서로 다른 개념                                                       | D1/D2 4분면 판정 (§3.3)                                                        | 본 계획에 반영      |
| F7  | Latency               | 같은 아키텍처라면 KD와 Vanilla의 latency는 동일함. 하이브리드 CPU라 어느 코어에서 도는지에 따라 측정값이 흔들림   | 2 아키텍처 × {FP32, INT8}만 측정하고 **P-core에 고정**                                 | ✅ proposal 반영 |
| F8  | 의사결정 트리               | 셀 수가 적어 트리를 학습하면 과적합                                                       | 신뢰구간이 붙은 규칙표로 제시                                                           | 본 계획에 반영      |
| F9  | 참고문헌 6                | Kim et al. (2021) Q-ViT 서지 정보 미확인 (Li et al. 2022 계열로 추정 ※검증 필요)           | Li et al. (2022) NeurIPS 원문 정보로 수정                                         | ✅ proposal 반영 |
| F10 | proposal §4.2 수식      | 가중치(qint8)와 활성화(quint8)의 표현 범위를 구분하지 않음                                    | 가중치(대칭)와 활성화(비대칭) 수식 분리                                                    | ✅ proposal 반영 |
| F11 | proposal §1, §7       | "저사양 랩탑 / Colab" 전제가 실제 환경과 맞지 않음. 고성능 노트북 CPU는 엣지 기기가 아님                  | 환경 서술 교체. latency는 "x86 CPU에서의 INT8 상대 속도"라는 대리 지표로 명시하고, 보조로 E-core 고정 측정 | ✅ proposal 반영 |

---

## 3. 가설의 조작적 정의 (Operationalization)

### 3.1 통제 변수 / 독립 변수 / 종속 변수

| 구분                       | 항목              | 값                                                                   |
| ------------------------ | --------------- | ------------------------------------------------------------------- |
| **독립 (학습 축)**            | 아키텍처 A          | ResNet-18 (CIFAR stem), MobileNetV3-Small (CIFAR stem)              |
|                          | 데이터셋 D          | CIFAR-10, CIFAR-100                                                 |
|                          | 학습 방식 S         | Vanilla(CE), **LS(ε=0.1)**, KD-T{**1**, 2, 4, 8, **16**} (α=0.5)    |
| **독립 (PTQ 축, 비용 거의 없음)** | 가중치 granularity | per-tensor, per-channel                                             |
|                          | Observer        | MinMax, Histogram                                                   |
|                          | 비트 (stress)     | W8A8 (주), W4A8 fake-quant (보조)                                      |
| **통제**                   | Teacher         | 데이터셋마다 **ResNet-50 1개로 고정**                                         |
|                          | 학습 예산           | 에폭 수, optimizer, LR schedule, augmentation, batch size를 모든 S에서 동일하게 |
|                          | Seed            | **{0, 1, 2, 3, 4}**를 모든 조건에 똑같이 적용                                  |
|                          | 캘리브레이션 세트       | train split에서 클래스별 층화 추출 1,000장. 인덱스를 파일로 고정                        |
| **종속**                   | 정확도             | Acc_FP32, Acc_INT8, ΔAcc, ARR                                       |
|                          | 민감 지표           | Flip rate, Logit SQNR, KL(FP32‖INT8)                                |
|                          | 메커니즘 지표         | 레이어별 가중치·활성화 kurtosis, max/σ 비율, logit norm, logit margin           |

> [!IMPORTANT]
> **Label Smoothing(LS) 대조군**: 고온 KD의 효과가 Teacher의 dark knowledge 때문인지, 타깃을 부드럽게 만든 정규화(smoothing) 때문인지 구별하는 장치입니다. LS ≈ KD라면 "효과의 원인은 smoothing", KD > LS라면 "Teacher 정보가 따로 기여한다"고 해석합니다. 교수님이 요구한 "기존 연구와의 차별성"을 뒷받침하는 핵심 근거입니다.

### 3.2 가설 재정의 (측정 가능한 형태)

**H1 (아키텍처)**
- **측정 방법**: 각 PTQ 설정 p에서 $\Delta\text{Acc}_{A,p} = \Delta\text{Acc}_{\text{Van}} - \Delta\text{Acc}_{\text{KD}}$ 를 계산하고, **A × p 교호작용**을 검정.
- **예상 패턴**: MobileNetV3 + per-tensor 조건에서 Vanilla, KD 모두 크게 붕괴하고, per-channel에서는 둘 다 회복. 이 경우 결론은 "KD가 아니라 양자화 granularity가 경계를 결정한다"가 되며, 이것도 의미 있는 경계 조건 결과입니다.

**H2 (온도, 역 U자형)**
- Hinton 논문 Sec. 2.1과 연결: T가 높으면 KD gradient는 $\frac{1}{NT^2}(z_i - v_i)$ 에 가까워집니다. 즉 **logit matching**에 가까워지므로 Student의 logit 스케일이 Teacher를 따라갑니다. T가 낮으면 확률만 맞추면 되므로 logit 스케일이 상대적으로 자유롭습니다.
- 그래서 **T → Student의 logit norm, 활성화 범위 → PTQ 오차**로 이어지는 경로를 측정합니다.
- 측정 방법: $T \in {1, 2, 4, 8, 16}$ (5점, log₂ 척도로 같은 간격)에서 ΔAcc와 flip rate를 seed 5개 기준으로 그립니다. `metric ~ log2(T) + log2(T)^2` 회귀에서 **2차항 계수의 부호와 95% CI**로 역 U자 여부를 판정합니다. 꼭짓점이 T 범위 안에 있는지도 확인합니다.
- Vanilla와 LS는 T 곡선 밖의 기준선(수평선)으로 표시합니다.

**H3 (태스크 복잡도)**
- Jacob 논문과 연결: 균일 양자화의 반올림 오차는 대략 $\epsilon \sim U(-S/2, S/2)$, 분산은 $S^2/12$ 입니다. 이 노이즈가 logit에 전달되었을 때 **margin $m(x)=z_{(1)}-z_{(2)}$ 이 작은 샘플일수록 예측이 뒤집힙니다.**
- 측정 방법: 데이터셋별 margin 분포와 **margin 구간별 flip rate 곡선**을 비교합니다. KD가 margin 분포를 넓히는지 좁히는지가 핵심 증거입니다.

### 3.3 "유리 / 불리"의 판정 기준 (4분면)

$$
\text{D1 (강건성)}:\ \Delta\text{Acc}_{\text{KD}} < \Delta\text{Acc}_{\text{Van}} \qquad
\text{D2 (배포 효용)}:\ \text{Acc}^{\text{INT8}}_{\text{KD}} > \text{Acc}^{\text{INT8}}_{\text{Van}}
$$

| | D2 충족 | D2 미충족 |
|---|---|---|
| **D1 충족** | ✅ **유리** (KD 권장) | ⚠️ 강건하지만 최종 정확도 이득 없음 |
| **D1 미충족** | 🔶 **조건부 유리**: 양자화 손실은 더 크지만 FP32 이득이 커서 INT8에서도 우세 | ❌ **불리** (KD 지양) |

---

## 4. 실험 매트릭스

### 4.1 학습 매트릭스 (GPU) — Tier 구조

시간이 부족해지면 **아래 Tier부터 잘라내도** 상위 Tier의 결론은 그대로 유지되도록 설계했습니다.

| Tier | 내용 | 계산 | run 수 | 누적 |
|---|---|---|---|---|
| **T0** | Teacher ResNet-50 (CIFAR-10, CIFAR-100) | 2 | 2 | 2 |
| **T1 (필수)** | {Van, LS, KD-T2, KD-T4, KD-T8} × 2 arch × 2 ds × seed {0,1,2} | 5×2×2×3 | 60 | 62 |
| **T2 (통계 강화)** | T1 조건에 seed {3,4} 추가 | 5×2×2×2 | 40 | 102 |
| **T3 (H2 곡선 확장)** | KD-T1, KD-T16 × 2 arch × 2 ds × seed {0~4} | 2×2×2×5 | 40 | 142 |
| **T4 (α ablation)** | α ∈ {0.3, 0.7} × KD-T4 × 2 arch × CIFAR-100 × seed {0~4} | 2×2×5 | 20 | **162** |

### 4.2 PTQ 매트릭스 (CPU, 재학습 없음)

학습된 체크포인트 **각각**에 대해:

| 설정 ID | 가중치 | 활성화 | Observer | 용도 |
|---|---|---|---|---|
| P1 | per-tensor sym qint8 | per-tensor affine quint8 | MinMax | Jacob 2018 방식에 가까운 기준선 |
| P2 | **per-channel** sym qint8 | per-tensor affine quint8 | MinMax | F5 교란 변수 분리 |
| P3 | per-channel sym qint8 | per-tensor affine quint8 | Histogram | 이상치 clipping 효과 |
| P4 (stress) | per-channel **4-bit** (fake-quant) | 8-bit | MinMax | INT8 차이가 너무 작을 때 경계를 드러내기 위함 |

캘리브레이션 seed 3개 × P1~P4 = 체크포인트당 12개 결과. 160개 체크포인트 기준 약 1,900회 PTQ 평가가 필요합니다. CPU 여러 프로세스로 병렬 처리하고, 학습이 끝나는 대로 이어서 실행합니다.

---

## 5. 단계별 실행 계획 (Phases)

```mermaid
flowchart TD
    P0["Phase 0: 환경 구축과 PTQ 파이프라인 검증"] --> P1["Phase 1: Teacher 2개 확보"]
    P1 --> P2["Phase 2: Pilot (시간 측정과 ΔAcc 크기 확인)"]
    P2 --> G{"Gate: INT8 ΔAcc가 seed 노이즈보다 큰가?"}
    G -- "예" --> P3["Phase 3: Tier 1~4 학습 (GPU 병렬)"]
    G -- "아니오" --> P3S["Phase 3 + P4 stress 축 정식 포함"]
    P3 --> P4["Phase 4: PTQ sweep (CPU 병렬)"]
    P3S --> P4
    P4 --> P5["Phase 5: 메커니즘 분석"]
    P5 --> P6["Phase 6: 통계 검정과 규칙표"]
    P6 --> P7["Phase 7: 보고서 작성"]
```

### Phase 0 — 환경 구축과 파이프라인 검증 (1주차 전반)

1. **환경 구축**: §1.2 절차를 따르고, 코드 저장소는 `D:\dev\kdptq\code`에 만들어 git으로 관리합니다.
2. **양자화 API**: PyTorch **FX Graph Mode PTQ** (`torch.ao.quantization.quantize_fx.prepare_fx / convert_fx`)
   - 이유: `torchvision.models.quantization`에는 MobileNetV3-Small이 없음〔※ 버전별 확인〕. FX 방식을 쓰면 두 모델을 같은 코드로 양자화할 수 있음
   - `torch.ao.quantization`은 PT2E 방식으로 넘어가는 중이라 deprecation 경고가 나올 수 있음. 버전을 고정해서 대응
   - 엔진: PyTorch Intel oneDNN INT8 엔진 (`torch.backends.quantized.engine = "onednn"` 또는 `"x86"`, 백엔드 미지원 시 `"fbgemm"`)
3. **CIFAR용 stem 수정**: ResNet-18/50은 conv1을 3×3 stride 1로 바꾸고 maxpool 제거. MobileNetV3-Small은 첫 conv stride를 1로. 세 모델 모두 같은 원칙으로 수정했다는 점을 보고서에 명시합니다.
4. **GPU 메모리 기반 데이터 파이프라인** (로컬 환경의 핵심 최적화)
   - CIFAR train 50k장(float32/uint8)을 **GPU 텐서로 통째로 올리고**, random crop(pad 4, reflect)과 horizontal flip을 `F.pad` + `torch.gather` 기반 **순수 GPU 벡터화 연산**으로 배치 내 이미지마다 독립적으로(i.i.d., ~0.14 ms/batch) 처리합니다.
   - 이유: 32×32 이미지는 GPU 연산이 너무 빨라서 CPU DataLoader나 파이썬 루프 슬라이싱(암묵적 `.item()` GPU-CPU 동기화)이 치명적인 병목이 됩니다. 또한 `transforms_v2`를 4D 텐서에 그대로 적용하면 배치 전체가 같은 오프셋으로 잘리는 문제가 있어 `torch.gather` 커널을 사용합니다.
   - Seed를 고정해 augmentation 난수까지 재현되게 합니다.
5. **Sanity check (모두 통과해야 다음 단계로)**
   - [ ] `torch.cuda.get_device_capability() == (12, 0)`이고 AMP 학습 1 epoch가 정상 동작
   - [ ] INT8 모델의 모듈이 실제로 `QuantizedConv2d` 등으로 바뀌었는지 출력해서 확인
   - [ ] BN folding / Conv-BN-ReLU fusion 적용 확인
   - [ ] MobileNetV3의 Hardswish, SE가 양자화되는지, 아니면 dequant 경계로 남는지 확인
   - [ ] 모델 파일 크기가 FP32 대비 약 1/4인지 확인
   - [ ] 동일 입력에서 FP32와 INT8의 logit 코사인 유사도 0.99 이상
6. **결과 저장 형식 고정**:

```
run_id, tier, arch, dataset, scheme, T, alpha, seed, ptq_cfg, calib_seed,
acc_fp32, acc_int8, delta_acc, arr, flip_rate, logit_sqnr_db, kl_fp32_int8,
logit_norm_mean, margin_median, train_time_s, gpu_name, torch_version, git_commit
```

### Phase 1 — Teacher 확보 (1주차 후반)

- **방식**: CIFAR용 32×32 stem(3×3 conv1, maxpool 제거)이 적용된 ResNet-50을 Student와 동일한 표준 학습 프로토콜(100 epoch, SGD Nesterov, lr=0.1, Cosine Annealing)로 처음부터(Scratch) 학습합니다.
- 목표 정확도〔추정〕: CIFAR-10 ≥ 95%, CIFAR-100 ≥ 78%
- 224 해상도 ImageNet 가중치를 미세조정하는 방식은 쓰지 않습니다. CIFAR 32×32에서는 앞단 stem(`conv1` 7×7→3×3, `maxpool` 제거)이 통째로 바뀌어 하위 계층 특징 지도가 달라지므로, 32×32 맞춤형 stem에서 100 에폭 Scratch 학습하는 것이 수렴 안정성과 재현성 면에서 유리합니다.
- **Teacher 진단 기록**: 데이터셋별로 T ∈ {1, 2, 4, 8, 16}에서 soft target의 평균 엔트로피, non-target 확률 질량, Teacher logit norm을 계산합니다. H2, H3 해석의 근거가 됩니다.
- Teacher logit은 매 step **온라인으로 계산**합니다 (`torch.no_grad()`, AMP, `channels_last`).

### Phase 2 — Pilot (2주차 초)

- 대상: **ResNet-18 / CIFAR-100 / {Vanilla, KD-T4} / seed {0, 1}** = 4 run. 같은 설정의 MobileNetV3 1 run도 추가해서 시간을 측정합니다.
- 측정 항목:
  1. run 1회당 학습 시간, 그리고 **동시 실행 수(1/2/3)에 따른 전체 처리량** → 최적 동시 실행 수 결정
  2. P1, P2 설정에서의 ΔAcc와 flip rate 크기
  3. seed 간 ΔAcc 표준편차
  4. 에폭 적정성: validation split(train에서 5k 분리)으로만 판단하고 **test set은 쓰지 않음**
- **Gate 판정**: KD와 Vanilla의 ΔAcc 차이 $|\Delta\Delta\text{Acc}|$ 가 seed 표준편차의 2배보다 작고 flip rate 차이도 구별되지 않으면, P4(W4A8)를 본 실험에 정식 포함합니다. 이 결정은 Phase 3 시작 전에 기록합니다.
- 학습 예산 기본값〔pilot에서 확정〕: SGD(momentum 0.9, nesterov, wd 5e-4), lr 0.1, cosine schedule, **100 epoch**, batch 128, AMP(bf16 또는 fp16). 모든 조건에 같은 에폭을 적용합니다 (Beyer et al., 2022 ※검증 필요).

### Phase 3 — 본 학습 (2주차 ~ 3주차)

- **실행 순서**: Tier 순서(T1 → T2 → T3 → T4)로 진행하고, Tier 안에서는 seed 단위로 전체 셀을 한 바퀴씩 돕니다. 중간에 멈춰도 모든 셀이 균형 있게 채워지게 하기 위함입니다.
- **동시 실행 큐**: `run_queue.py`가 실험 목록(yaml/csv)을 읽어 GPU에서 N개(pilot에서 결정, 보통 2~3) 프로세스를 동시에 유지합니다. 이미 끝난 run은 결과 파일을 확인해 건너뜁니다(멱등성). 실패한 run은 로그를 남기고 다시 큐에 넣습니다.
- 체크포인트는 10 epoch마다, 그리고 마지막 epoch에 저장합니다. 정전이나 재부팅에 대비해 resume을 지원합니다.
- **마지막 epoch의 체크포인트**를 사용합니다 (best-val 선택은 조건마다 선택 기준이 달라지는 문제가 있음).
- `cudnn.benchmark=True`를 사용합니다. 그래서 비트 단위까지 똑같이 재현되지는 않습니다. seed 간 변동은 원래 측정 대상이므로 문제는 아니지만, 이 점을 보고서에 명시합니다.

### Phase 4 — PTQ sweep과 Latency (3주차 후반 ~ 4주차)

- **PTQ sweep**: 체크포인트 × P1~P4 × 캘리브레이션 seed 3개. CPU 병렬 처리 시 프로세스마다 `torch.set_num_threads(1)`을 두고 프로세스 수는 (코어 수 − 2) 정도로 합니다. 학습이 끝나는 Tier부터 순서대로 진행합니다.
- test set 10k 전체에 대해 FP32와 INT8의 **샘플별 예측과 logit(float16)을 `.npz`로 저장**합니다. 이후 통계는 모두 이 파일로 계산합니다.
- **Latency (F7, F11)**: 2 아키텍처 × {FP32, INT8} × P2 설정
  1. **P-core 식별**: 논리 코어마다 프로세스를 고정해서 짧은 벤치마크를 돌리고, 가장 빠른 코어 그룹을 P-core로 판정합니다 (`psutil.Process().cpu_affinity([i])`).
  2. 측정 조건: **GPU 학습과 PTQ sweep을 모두 멈춘 상태**, AC 전원, 전원 모드 "최고 성능", 10분 이상 쉬게 해서 온도를 안정화한 뒤 측정
  3. P-core 하나에 고정하고 `torch.set_num_threads(1)`, warm-up 20회, 측정 200회, **중앙값과 IQR** 보고. 전체 측정을 3번 반복해서 일관성을 확인
  4. (보조) **E-core 하나에 고정한 측정**을 "저전력 코어 근사치"로 함께 보고합니다. 실제 엣지 기기 측정은 아니라는 점을 명시합니다.
  - 참고: depthwise conv는 x86 INT8 커널에서 속도 향상이 작을 수 있습니다. 측정한 결과를 그대로 보고합니다.

### Phase 5 — 메커니즘 분석 (4주차 ~ 5주차 초)

| 분석 | 방법 | 연결 가설 |
|---|---|---|
| 레이어별 가중치 분포 | 레이어(그리고 채널)별 kurtosis, $\max\lvert W\rvert / \sigma_W$, 채널 간 range 편차 | H1, F5 |
| 레이어별 활성화 분포 | 캘리브레이션 세트에 forward hook을 걸어 kurtosis, $\max\lvert X\rvert/\sigma_X$, 상위 0.1% 비율 계산 | H1, H2 |
| 레이어별 양자화 민감도 | 레이어 하나만 INT8로 두고 나머지는 FP32로 유지했을 때의 Acc 하락 (또는 `torch.ao.ns` Numeric Suite로 SQNR) | H1 |
| Logit 스케일 | T(1~16)에 따른 Student $\lVert z\rVert_2$와 Teacher logit norm 비교 | H2 |
| Margin과 flip | margin 구간별 flip rate 곡선 | H3 |
| KD vs LS | 위 지표 전부에 대해 KD-T8, KD-T16과 LS를 비교 | 차별성 |
| α 효과 | α별 logit norm, ΔAcc (T4 데이터) | 보조 |

### Phase 6 — 통계 분석과 규칙표 (5주차)

§6 참조.

### Phase 7 — 보고서 작성 (6주차)

- 결과 섹션 구성: (1) 주 결과표: 셀별 mean ± std (n=5), (2) 4분면 판정 그림, (3) T 곡선 그림, (4) 메커니즘 그림, (5) 규칙표와 한계
- `academic-paper` 스킬로 초안을 만들고, `academic-paper-reviewer`로 모의 심사를 받는 흐름을 권장합니다.

---

## 6. 평가 지표와 통계 분석

### 6.1 지표 정의

$$
\text{Flip rate} = \frac{1}{N}\sum_{n=1}^{N}\mathbb{1}\left[\arg\max f_{\text{FP32}}(x_n) \neq \arg\max f_{\text{INT8}}(x_n)\right]
$$

$$
\text{Logit SQNR (dB)} = 10\log_{10}\frac{\sum_n \lVert z_n\rVert^2}{\sum_n \lVert z_n - \hat z_n\rVert^2}
$$

$$
\text{Kurtosis}(x) = \frac{\mathbb{E}[(x-\mu)^4]}{\sigma^4}, \qquad m(x) = z_{(1)}(x) - z_{(2)}(x)
$$

- ΔAcc는 서로 반대 방향의 flip이 상쇄될 수 있지만, **flip rate는 상쇄가 없어서 더 민감**합니다.
- ARR은 ΔAcc와 정보가 거의 겹치므로 보조 지표로만 보고합니다.

### 6.2 통계 절차

1. **모델 1개 안에서 FP32 vs INT8**: 같은 test 샘플에 대한 대응 비교이므로 McNemar 검정을 사용합니다. ΔAcc의 95% CI는 test 샘플 bootstrap(1,000회)으로 구합니다.
2. **KD vs Vanilla (셀 안에서, n=5 seed)**
   - 사전에 정한 "실질적 유의" 기준: $|\Delta\Delta\text{Acc}| > \max(0.2\%p,\ 2\cdot \text{SD}_{\text{seed}})$ 이고 seed 5개 중 4개 이상에서 부호가 같아야 함
   - seed를 짝지은 비교(같은 seed끼리 Vanilla와 KD를 대응)로 paired t-검정과 Wilcoxon 부호순위 검정을 함께 보고하고, 효과크기는 Hedges' g로 보고합니다.
3. **교호작용 (경계 조건의 핵심)**: `flip_rate ~ arch * dataset * scheme * ptq_cfg` 선형 모델에 seed를 랜덤 효과로 넣은 혼합모델을 적합합니다. 교호작용 그림이 중심이고 p값은 보조로 씁니다.
4. **H2 곡선**: 셀마다 `metric ~ log2(T) + log2(T)^2`를 적합하고, 2차항 계수의 95% CI를 seed bootstrap으로 구합니다.
5. **다중 비교**: 가설 검정 계열마다 Holm 보정을 적용합니다.

### 6.3 최종 산출물: 규칙표 예시 (형식만)

| 조건 | 판정 (D1/D2) | 근거 (ΔΔAcc, 95% CI) | 권장 |
|---|---|---|---|
| ResNet-18 · C10 · P2 · T=4 | ? | ? | ? |
| MobileNetV3 · C100 · P1 · T=16 | ? | ? | ? |

규칙표 아래에 <strong>"이 규칙은 CIFAR 32×32, 2개 아키텍처, Teacher 1개, x86 CPU INT8/W4 PTQ 범위에서만 유효하다"</strong>는 일반화 한계를 명시합니다.

---

## 7. 계산 예산 (〔추정〕, Phase 2에서 갱신)

| 항목 | run 수 | run당 시간 (100 epoch)〔추정〕 | 직렬 합계〔추정〕 |
|---|---|---|---|
| Teacher 학습 (ResNet-50) | 2 | 15~30 min | 0.5~1 h |
| Student Vanilla / LS | 40 | 8~12 min | 5~8 h |
| Student KD (Teacher forward 포함) | 120 | 12~20 min | 24~40 h |
| PTQ sweep (CPU, 학습과 병행) | 약 1,900 평가 | 수십 초 | 학습 시간 안에 흡수 |

- GPU에서 2~3개 run을 동시에 돌리면 <strong>실제 소요 시간은 약 1~2일(연속 가동 기준)</strong>으로 예상합니다〔추정〕.
- 시간이 부족할 때 줄이는 순서: **T4 → T3 → T2** (T1만으로도 핵심 결론이 가능하도록 설계)
- 에폭 축소는 마지막 수단입니다.

---

## 8. 주차별 일정

| 주차 | Phase | 완료 조건 (Definition of Done) |
|---|---|---|
| 1 | P0 + P1 | 환경 검증 통과(capability 12.0, sanity check 6개), GPU 데이터 파이프라인 동작, Teacher 2개 학습 시작 또는 완료 |
| 2 | P1 완료 + P2 + P3 시작 | Teacher 정확도와 엔트로피 표, pilot 결과와 **Gate 결정 기록**, 동시 실행 수 확정, Tier 1 진행 |
| 3 | P3 (+ P4 병행) | Tier 1~3 완료, 완료된 Tier부터 PTQ sweep 진행 |
| 4 | P3 마무리 + P4 | Tier 4 완료, 전체 PTQ sweep과 `.npz` 저장, latency 측정(P-core, E-core) |
| 5 | P5 + P6 | 메커니즘 그림, T 곡선, 혼합모델 분석, 규칙표 초안 |
| 6 | P7 | 보고서와 발표 자료, 모의 심사 반영 |

---

## 9. 위험 요소와 대응

| 위험 | 신호 | 대응 |
|---|---|---|
| PyTorch가 RTX 5080을 인식하지 못함 | `no kernel image is available` 오류, capability 불일치 | cu128 이상 wheel 재설치, 드라이버 업데이트 |
| INT8에서 모든 조건의 ΔAcc가 거의 0 | Pilot에서 ΔAcc < 0.3%p〔추정〕 | P4(W4A8) 정식 포함, flip rate와 SQNR 중심으로 분석 |
| MobileNetV3 FX 변환 실패 | `convert_fx` 에러 또는 dequant 경계 다수 | 해당 모듈을 FP32로 남기는 skip 설정을 쓰고 명시. 또는 모듈 교체 |
| 노트북 열 문제와 클럭 저하 | nvidia-smi 로그에서 클럭 하락 | 동시 실행 수 줄이기, 쿨링 패드 사용, 시간 예산 재조정 (결과 자체에는 영향 없음) |
| 장시간 실행 중단 (절전, 업데이트, 정전) | — | §1.4 설정, resume, 멱등 큐 |
| Google Drive 동기화 충돌 | 파일 잠금, 쓰기 실패 | §1.3 작업 경로 분리 |
| Latency 측정이 흔들림 | 반복 측정 간 IQR이 큼 | 코어 고정, 다른 작업 중지, 온도 안정화 후 재측정 |
| 결과가 가설과 반대 | — | 4분면 프레임 덕분에 반대 결과도 그대로 "경계 조건" 결과가 됨 |

---

## 10. 코드 구조 제안

```
D:\dev\kdptq\
├─ .venv\
├─ data\                       # CIFAR-10/100 원본
├─ code\                       # git 저장소
│  ├─ configs\                 # 실험 목록(yaml): tier, arch, dataset, scheme, T, alpha, seed
│  ├─ src\
│  │  ├─ data_gpu.py           # GPU 메모리 기반 CIFAR + GPU 증강, val split, calib 인덱스
│  │  ├─ models.py             # CIFAR-stem ResNet-18/50, MobileNetV3-Small
│  │  ├─ losses.py             # CE, KD(KL·T²), LS
│  │  ├─ train.py              # --scheme --T --alpha --seed, AMP, resume
│  │  ├─ run_queue.py          # GPU 동시 실행 큐 (멱등)
│  │  ├─ ptq.py                # FX PTQ, P1~P4 qconfig, npz 저장
│  │  ├─ stats_hooks.py        # kurtosis, max/σ, 레이어 민감도
│  │  ├─ bench.py              # CPU latency (P-core/E-core 고정)
│  │  └─ analyze.py            # flip, SQNR, bootstrap, McNemar, 혼합모델, 그림
│  └─ requirements.txt         # torch/torchvision 버전 고정
├─ checkpoints\
└─ results\                    # runs.csv, npz\, figures\  → 최종본만 Obsidian으로 복사
```

KD 손실을 구현할 때 확인할 점:
- PyTorch의 `F.kl_div(input, target)`은 `input`에 **Student의 log-prob**, `target`에 **Teacher의 prob**을 넣어야 합니다. 즉 KL(p_T ‖ p_S) 방향입니다.
- `reduction='batchmean'`을 사용하고 `T**2`를 곱합니다.

---

## 11. 추가 참고문헌 (본 계획에서 새로 인용, **원문 확인 필요**)

- Krishnamoorthi, R. (2018). *Quantizing deep convolutional networks for efficient inference: A whitepaper*. arXiv:1806.08342.
- Nagel, M., van Baalen, M., Blankevoort, T., & Welling, M. (2019). *Data-Free Quantization Through Weight Equalization and Bias Correction*. ICCV.
- Müller, R., Kornblith, S., & Hinton, G. (2019). *When Does Label Smoothing Help?* NeurIPS.
- Beyer, L., et al. (2022). *Knowledge Distillation: A Good Teacher is Patient and Consistent*. CVPR.

> [!WARNING]
> 위 4편은 작성자의 기억을 바탕으로 적은 서지 정보입니다. 보고서에 인용하기 전에 원문 PDF로 저자, 연도, 학회를 반드시 확인하세요. (참고: 연구계획서 참고문헌 6번은 Li et al., 2022 Q-ViT NeurIPS 원문 정보로 수정 반영 완료되었습니다.)
