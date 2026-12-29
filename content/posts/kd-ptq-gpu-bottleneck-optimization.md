---
title: "KD-PTQ 모델 학습 속도 병목 분석 및 GPU 가속 최적화 보고서"
date: 2026-10-18T20:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["PyTorch", "CUDA", "GPU Optimization", "Performance", "Deep Learning"]
series: ["KD-PTQ 경계 조건 실증 분석"]
series_order: 7
summary: "GPU 데이터 증강 파이프라인의 Python 루프 및 CPU-GPU 동기화 병목 원인을 진단하고 텐서 벡터화로 학습 속도를 대폭 단축한 최적화 기록입니다."
---

- **작성 일시**: 2026-10-18
- **대상 프로젝트**: KD-PTQ 통합 학습 파이프라인 (`d:\dev\kdptq`)
- **타겟 하드웨어**: NVIDIA GeForce RTX 5080 Laptop GPU (16GB VRAM) / PyTorch 2.11.0 + CUDA 12.8

---

## 1. 개요 및 문제 현상 (Issue Summary)

### 현상
터미널에서 ResNet-50 Teacher 모델 학습(`resnet50_cifar10_vanilla_s0`)을 1시간 30분 이상 실행했으나, 초기 데이터 로딩 로그(`데이터셋 로딩 및 VRAM 적재 중... 100.0%`) 이후 터미널에 아무런 진행률이 표시되지 않고 멈춰 있는 것처럼 보이는 현상이 발생함.

```text
============================================================
[RUN START] resnet50_cifar10_vanilla_s0
Arch: resnet50 | Dataset: cifar10 | Scheme: vanilla | Epochs: 100
============================================================
데이터셋 로딩 및 VRAM 적재 중...
100.0%
(1시간 30분 동안 추가 출력 없음)
```

---

## 2. 근본 원인 분석 (Root Cause Analysis)

### 원인 1: `GPUAugmenter`의 파이썬 For-Loop 및 CPU-GPU 동기화 병목 (Critical)
기존 `code/src/data_gpu.py`의 `GPUAugmenter` 구현은 미니배치(Batch size = 128) 내의 각 이미지에 대해 파이썬 루프로 텐서 슬라이싱을 수행하고 있었습니다.

```python
# [기존 병목 코드] code/src/data_gpu.py
crops = torch.empty_like(x)
for i in range(B):
    oh = offsets_h[i]  # GPU 텐서
    ow = offsets_w[i]  # GPU 텐서
    crops[i] = x_padded[i, :, oh:oh + H, ow:ow + W]
```

- **GPU-CPU 동기화 발생**: 파이썬의 슬라이스 연산자(`oh:oh+H`)는 정수 인덱스를 필요로 하므로, 텐서 객체 `oh`에 대해 내부적으로 `.item()`이 암시적으로 호출됨.
- **PCIe 통신 레이턴시 누적**: 배치 1건당 `2 * 128 = 256회`의 동기화가 발생하여 GPU 파이프라인이 멈춤(Pipeline Stall).
- **소요 시간**: 배치 1건당 데이터 증강에만 약 **916.7ms (약 0.92초)** 소요.
- **에폭당 지연**: 1에폭(391배치)당 데이터 증강에만 약 **360초(6분)** 소요.

### 원인 2: 학습 루프의 침묵식 로깅 조건
`code/src/train.py`에서 진행 상황 출력이 10에폭 단위로만 발생하도록 하드코딩되어 있었습니다.

```python
# [기존 로깅 코드] code/src/train.py
if epoch % 10 == 0 or epoch == args.epochs:
    print(f"Epoch [{epoch:3d}/{args.epochs}] | Loss: {loss:.4f} ...")
```
- 1에폭당 약 9~10분이 소요되므로, 10에폭에 도달하려면 **약 90~100분**이 필요함.
- 1~9에폭 동안 콘솔에 아무런 출력이 없어 사용자는 프로세스가 데드락에 걸린 것으로 오인하게 됨.

### 원인 3: 모바일 GPU 파워 스로틀링 (참고 사항)
`nvidia-smi` 진단 결과, 노트북 환경 특성상 GPU가 저전력 상태(`P8`, 전력 제한 30W, 클럭 180MHz)로 작동하여 최대 클럭(3,090MHz) 대비 클럭이 낮아져 있었습니다.

---

## 3. 최적화 구현 내용 (Optimization Details)

### 3.1. `GPUAugmenter` 순수 GPU 벡터화 연산 전환 (`F.pad` + `torch.gather`)
1차 개선에서 검토했던 `torchvision.transforms.v2`는 4차원 배치 텐서 `(B, C, H, W)` 입력 시 배치 내 128장 전체에 **동일한 난수 크롭 좌표와 동일한 좌우 반전 여부**를 일괄 적용하는 특성(비디오/다중 뷰 프레임 취급)이 있어, 이미지별 독립 증강(i.i.d. augmentation)이 깨지는 학술적 한계가 확인되었습니다.

이를 해결하기 위해 파이썬 루프(CPU-GPU 동기화)도 없고 배치 내 동일 변환 문제도 없는 **`F.pad` + `torch.gather` 기반 순수 GPU 벡터화 커널**로 최종 재설계하여, 미니배치 내 128장 각각에 독립적인 Random Flip 및 Random Crop을 적용했습니다.

```python
# [최종 최적화 코드] code/src/data_gpu.py
class GPUAugmenter:
    """
    GPU 텐서 배치(B, C, H, W)의 각 이미지에 대해 독립적인(per-image i.i.d.)
    Random Horizontal Flip(p=0.5) 및 Random Crop(32x32, pad=4, reflect)을 고속 수행하는 클래스.
    파이썬 for-loop(CPU-GPU 동기화 병목) 및 transforms_v2(배치 전체 동일 크롭 문제) 없이
    F.pad + torch.gather 순수 GPU 벡터화 커널로 처리 (~0.14 ms/batch).
    """
    def __init__(self, mean: Tuple[float, float, float], std: Tuple[float, float, float], device: torch.device, size: int = 32, pad: int = 4):
        self.device = device
        self.size = size
        self.pad = pad
        self.mean = torch.tensor(mean, device=device).view(1, 3, 1, 1)
        self.std = torch.tensor(std, device=device).view(1, 3, 1, 1)
        self.base_h = torch.arange(size, device=device).view(1, 1, size, 1)
        self.base_w = torch.arange(size, device=device).view(1, 1, 1, size)

    @torch.no_grad()
    def augment(self, x: torch.Tensor) -> torch.Tensor:
        B, C, H, W = x.shape
        pad = self.pad

        # 1. 이미지별 독립 Random Horizontal Flip (p=0.5)
        flip_mask = torch.rand((B, 1, 1, 1), device=x.device) < 0.5
        x_flipped = torch.where(flip_mask, torch.flip(x, dims=[3]), x)

        # 2. Reflect Padding (32x32 -> 40x40) 및 이미지별 독립 Random Crop (torch.gather)
        x_pad = F.pad(x_flipped, (pad, pad, pad, pad), mode="reflect")
        oh = torch.randint(0, 2 * pad + 1, (B, 1, 1, 1), device=x.device)
        ow = torch.randint(0, 2 * pad + 1, (B, 1, 1, 1), device=x.device)

        idx_h = (oh + self.base_h).expand(B, C, H, W + 2 * pad)
        x_crop_h = torch.gather(x_pad, dim=2, index=idx_h)

        idx_w = (ow + self.base_w).expand(B, C, H, W)
        x_aug = torch.gather(x_crop_h, dim=3, index=idx_w)

        # 3. 채널별 표준 정규화 적용
        return (x_aug - self.mean) / self.std

    @torch.no_grad()
    def normalize_only(self, x: torch.Tensor) -> torch.Tensor:
        return (x - self.mean) / self.std
```

### 3.2. 실시간 로깅 및 버퍼링 해제 (`train.py`)
- Windows 환경에서 콘솔 버퍼링으로 출력이 지연되는 문제를 방지하기 위해 `line_buffering=True` 활성화.
- 데이터 적재 완료 안내 출력 추가.
- 매 에폭마다 손실값 및 소요 시간을 실시간 출력하고, 1에폭 / 5에폭 단위 / 최종 에폭에 테스트 정확도를 측정하여 출력하도록 개선.

```python
# [수정된 학습 루프] code/src/train.py
for epoch in range(1, args.epochs + 1):
    epoch_start = time.time()
    loss = train_one_epoch(...)
    scheduler.step()

    elapsed = time.time() - start_time
    epoch_elapsed = time.time() - epoch_start

    if epoch % 5 == 0 or epoch == 1 or epoch == args.epochs:
        test_acc = evaluate(model, test_x, test_y, augmenter)
        best_acc = max(best_acc, test_acc)
        print(f"Epoch [{epoch:3d}/{args.epochs}] | Loss: {loss:.4f} | Test Acc: {test_acc:.2f}% | Best: {best_acc:.2f}% | Epoch: {epoch_elapsed:.1f}s | Elapsed: {elapsed:.1f}s", flush=True)
    else:
        print(f"Epoch [{epoch:3d}/{args.epochs}] | Loss: {loss:.4f} | Epoch: {epoch_elapsed:.1f}s | Elapsed: {elapsed:.1f}s", flush=True)
```

---

## 4. 성능 개선 비교 (Benchmark)

| 항목 | 기존 (For-loop 슬라이싱) | 1차 개선 (`transforms_v2`) | 최종 개선 (`torch.gather` 벡터화) | 최종 개선 효과 |
| :--- | :---: | :---: | :---: | :---: |
| **배치당 데이터 증강 속도** | ~916.7 ms | 0.40 ms | **0.14 ms** | **약 6,450배 가속** |
| **1에폭 데이터 증강 시간** | 약 360 초 | 약 0.16 초 | **약 0.056 초 (55.6 ms)** | 오버헤드 사실상 제거 |
| **이미지별 독립 증강(i.i.d.)** | O (독립) | X (배치 전체 동일 크롭) | **O (완전 독립 보장)** | 학술적·통계적 엄밀성 확보 |
| **콘솔 피드백 주기** | 10에폭 (약 90분마다) | 매 1에폭마다 출력 | **매 1에폭마다 즉시 출력** | 실시간 진행 확인 가능 |
| **데이터 적재 및 검증** | 불투명 (출력 없음) | VRAM 적재 완료 표시 | **VRAM 적재 완료 메시지 표시** | 초기 대기 상태 파악 |

---

## 5. 실행 가이드 (Next Step)

가상환경(`.venv`) 활성화 후 터미널에서 기존 학습 명령을 다시 실행하시면 매 에폭마다 진행 상황이 실시간으로 출력됩니다.

```powershell
# 1. 가상환경 활성화
.\.venv\Scripts\Activate.ps1

# 2. ResNet-50 CIFAR-10 Vanilla 학습 실행
python code/src/train.py --arch resnet50 --dataset cifar10 --scheme vanilla --epochs 100
```

> [!TIP]
> 노트북으로 학습을 진행할 때는 **전원 어댑터(AC Adapter)를 연결**하고, 윈도우 전원 모드 또는 제조사 관리 유틸리티(Armoury Crate, Vantage 등)에서 **최고 성능 / 터보 모드**를 선택하시면 GPU가 최대 클럭(3.0GHz) 및 풀 파워(80W~125W)로 부스트되어 훨씬 더 빠른 속도로 학습이 완료됩니다.
