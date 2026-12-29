---
title: "Qwen-Image-2.1-Turbo 로컬 이미지 생성 가이드 (stable-diffusion.cpp)"
date: 2026-12-08T10:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["Diffusion", "Image Generation", "stable-diffusion.cpp", "Qwen", "GGUF"]
series: ["로컬 AI & LLM 구동 실습"]
series_order: 3
summary: "Denoiser·Text Encoder·VAE 3종 모델 구조 이해부터 stable-diffusion.cpp(sd-cli)와 8-step 전용 시그마 스케줄을 이용한 16GB VRAM 로컬 이미지 생성 절차를 정리합니다."
---

본 가이드는 텍스트 LLM 런타임(Ollama)으로는 바로 구동할 수 없는 확산 파이프라인 특성을 짚어보고, 로컬 PC에서 <strong><code>Qwen-Image-2.1-Turbo</code> 이미지를 생성(<code>.png</code>)</strong>하기 위한 전체 구축 절차서입니다.

---

## 1. 핵심 구조 이해: 왜 3개 파일과 전용 엔진이 필요한가?

`Qwen-Image-2.1-Turbo`는 텍스트 채팅용 LLM이 아니라 **이미지 확산(Diffusion) 파이프라인**입니다. 그림 1장을 그리려면 아래 **3가지 부품**이 모두 필요하며, 이를 연결하는 **`stable-diffusion.cpp`**(또는 ComfyUI / Atomic Chat) 엔진으로 실행해야 합니다.

| 부품 역할                                  | 담당 모델                     | Hugging Face 저장소                                                                                                            | 비고                     |
| :------------------------------------- | :------------------------ | :-------------------------------------------------------------------------------------------------------------------------- | :--------------------- |
| **1. Denoiser** (핵심 그림 생성기)            | Qwen-Image-2.1-Turbo (7B) | [`AtomicChat/Qwen-Image-2.1-Turbo-GGUF`](https://huggingface.co/AtomicChat/Qwen-Image-2.1-Turbo-GGUF)                       | **실제 이미지를 그리는 본체**     |
| **2. Text Encoder** (`--llm`, 프롬프트 해석) | Qwen3-VL-8B-Instruct      | [`AtomicChat/Qwen-Image-2.1-Turbo-Uncensored-GGUF`](https://huggingface.co/AtomicChat/Qwen-Image-2.1-Turbo-Uncensored-GGUF) | 프롬프트 해석 전용 텍스트 인코더 |
| **3. VAE** (`--vae`, 이미지 복원기)          | Qwen-Image-2.1 VAE        | [`Comfy-Org/Qwen-Image-2.1`](https://huggingface.co/Comfy-Org/Qwen-Image-2.1)                                               | 잠재 데이터를 PNG 픽셀로 디코딩    |

> **참고 (Uncensored 인코더 관련 팩트):**
> * 흔히 단일 모델로 착각해 Ollama로 내려받기 쉬운 `Q2_K` 파일은 **Text Encoder** 부품입니다. Ollama는 Diffusion 엔진이 아니므로 이미지를 그릴 수 없습니다.
> * 제작자 측정 결과에 따르면 `Qwen-Image-2.1` 기본 Denoiser 자체가 콘텐츠 필터를 포함하고 있지 않으며, `Uncensored` 인코더는 **채팅 모델로 쓸 때의 거부율만 낮출 뿐** 이미지 생성 결과의 검열 여부에는 측정 가능한 차이가 없었다고 명시되어 있습니다. 또한 `Q2_K`는 이미지 변형(LPIPS 0.241)이 크므로 이미지 생성 시 **`AD-Q4_K` 이상 또는 `Q8_0`**을 권장합니다.

---

## 2. RTX 5080 (16GB VRAM) 최적 조합 선택

실습 기준 사양(**RTX 5080 Laptop 16GB VRAM + 32GB RAM + D 드라이브 여유 공간 약 460GB**)에 맞는 두 가지 추천 조합입니다.

### 조합 A: 16GB VRAM 100% 상주형 (속도 최우선 + 고화질) — **적극 추천**
모든 부품을 그래픽카드 메모리에 한 번에 올려 가장 빠르게 이미지를 생성합니다.
* **Denoiser:** `Qwen-Image-2.1-Turbo-AD-Q6_K.gguf` (**6.25 GB**)
* **Text Encoder:** `Qwen-Image-2.1-Turbo-Uncensored-AD-Q4_K.gguf` (**5.29 GB**)
* **VAE:** `qwen_image_2.1_vae_bf16.safetensors` (**0.63 GB**)
* **총 용량:** **12.17 GB** (16GB VRAM 내에 여유롭게 안착!)

### 조합 B: 무손실급 최고 화질형 (`--offload-to-cpu` 사용)
원본 BF16에 가장 가까운 `Q8_0` 화질을 원할 때 사용합니다. 합산 용량(16.41 GB)이 16GB를 살짝 넘지만, 32GB 시스템 RAM을 버퍼로 쓰는 `--offload-to-cpu` 옵션을 켜면 OOM 없이 깔끔하게 생성됩니다.
* **Denoiser:** `Qwen-Image-2.1-Turbo-Q8_0.gguf` (**7.07 GB**)
* **Text Encoder:** `Qwen-Image-2.1-Turbo-Uncensored-Q8_0.gguf` (**8.71 GB**)
* **VAE:** `qwen_image_2.1_vae_bf16.safetensors` (**0.63 GB**)
* **총 용량:** **16.41 GB**

---

## 3. [방법 1] `stable-diffusion.cpp` (`sd-cli`)로 직접 이미지 생성하기

제작자가 직접 빌드·검증한 공식 엔진인 **`stable-diffusion.cpp`**를 사용하는 가장 확실한 방법입니다.

### 3.1 작업 폴더 및 실행 엔진(`sd-cli.exe`) 준비

1. **작업 폴더 생성 (PowerShell)**
   ```powershell
   New-Item -ItemType Directory -Force -Path "D:\ai-models\qwen-image-2.1\models"
   New-Item -ItemType Directory -Force -Path "D:\ai-models\qwen-image-2.1\bin"
   ```

2. **`stable-diffusion.cpp` Windows CUDA12 바이너리 다운로드**
   * [leejet/stable-diffusion.cpp Releases](https://github.com/leejet/stable-diffusion.cpp/releases) 접속 *(2026년 10월 6일 이후 최신 빌드 필수, 예: `master-1091-b9d7176` 이상)*.
   * **`sd-master-...-bin-win-cuda12-x64.zip`** 다운로드 후 `D:\ai-models\qwen-image-2.1\bin` 폴더에 압축 해제.
   * *(※ 실행 시 `cublas64_12.dll` 등이 없다는 오류가 나면 같은 릴리즈 페이지의 **`cudart-sd-bin-win-cu12-x64.zip`**도 받아 DLL 파일들을 `bin` 폴더에 함께 넣어주세요.)*

### 3.2 필수 모델 3종 다운로드 (조합 A 기준 PowerShell 예시)

```powershell
cd D:\ai-models\qwen-image-2.1\models

# 1. Denoiser (AD-Q6_K, 6.25 GB)
curl.exe -L "https://huggingface.co/AtomicChat/Qwen-Image-2.1-Turbo-GGUF/resolve/main/Qwen-Image-2.1-Turbo-AD-Q6_K.gguf" -o "Qwen-Image-2.1-Turbo-AD-Q6_K.gguf"

# 2. Text Encoder (AD-Q4_K, 5.29 GB)
curl.exe -L "https://huggingface.co/AtomicChat/Qwen-Image-2.1-Turbo-Uncensored-GGUF/resolve/main/Qwen-Image-2.1-Turbo-Uncensored-AD-Q4_K.gguf" -o "Qwen-Image-2.1-Turbo-Uncensored-AD-Q4_K.gguf"

# 3. VAE (0.63 GB)
curl.exe -L "https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/vae/qwen_image_2.1_vae_bf16.safetensors" -o "qwen_image_2.1_vae_bf16.safetensors"
```
*(※ 조합 B를 쓰려면 위 링크에서 파일명만 `Qwen-Image-2.1-Turbo-Q8_0.gguf` 및 `Qwen-Image-2.1-Turbo-Uncensored-Q8_0.gguf`로 바꿔 받으시면 됩니다.)*

### 3.3 이미지 생성 실행!

**중요:** `Qwen-Image-2.1-Turbo`는 **8 스텝, CFG 1.0, Euler 샘플러, 전용 `--sigmas` 스케줄**을 반드시 지정해야 정상적으로 그려집니다.

```powershell
cd D:\ai-models\qwen-image-2.1

.\bin\sd-cli.exe `
  --diffusion-model ".\models\Qwen-Image-2.1-Turbo-AD-Q6_K.gguf" `
  --llm ".\models\Qwen-Image-2.1-Turbo-Uncensored-AD-Q4_K.gguf" `
  --vae ".\models\qwen_image_2.1_vae_bf16.safetensors" `
  -p "a neon sign that reads 'OPEN LATE', rainy night, cyberpunk street, cinematic lighting, 8k" `
  --steps 8 `
  --cfg-scale 1.0 `
  --sampling-method euler `
  --sigmas 1.0,0.978453,0.95418,0.926626,0.89508,0.845148,0.704534,0.414568,0.0 `
  -W 1024 -H 1024 `
  --diffusion-fa `
  -o ".\output.png"
```

* **조합 B (`Q8_0`) 사용 또는 VRAM 부족 시:** 위 명령어 끝에 **`--offload-to-cpu`** 를 추가하면 32GB 시스템 RAM을 활용해 안정적으로 생성됩니다.
* **이미지 편집(Image Editing)을 하고 싶을 때:**
  * [`mmproj-Qwen-Image-2.1-Turbo-Uncensored-F16.gguf`](https://huggingface.co/AtomicChat/Qwen-Image-2.1-Turbo-Uncensored-GGUF/resolve/main/mmproj-Qwen-Image-2.1-Turbo-Uncensored-F16.gguf) (1.16 GB)를 추가로 다운로드한 뒤, 명령어에 `--llm_vision ".\models\mmproj-Qwen-Image-2.1-Turbo-Uncensored-F16.gguf" -r ".\input.png"` 옵션을 추가하세요.

---

## 4. [방법 2] GUI 앱으로 편하게 생성하기

터미널 명령어 대신 마우스 클릭으로 생성하고 싶다면 아래 두 가지 옵션이 있습니다.

### 옵션 A: Atomic Chat 앱 (가장 간편함)
* 이 GGUF 저장소를 제작한 **AtomicChat**의 데스크톱 앱([https://atomic.chat](https://atomic.chat))은 내부적으로 `stable-diffusion.cpp`를 내장하고 있어, 모델 3개 조합과 Turbo 전용 `--sigmas` 스케줄을 자동으로 세팅해 줍니다.

### 옵션 B: ComfyUI 활용 (고급 워크플로우)
* 기존에 ComfyUI를 쓰신다면 `ComfyUI-GGUF` 커스텀 노드를 통해 위 `Qwen-Image-2.1-Turbo-Q8_0.gguf` (참고: `Q8_0`은 26.10.2026 업데이트로 ComfyUI-GGUF 호환성 패치가 완료됨)와 `Comfy-Org/Qwen-Image-2.1`의 VAE 및 인코더를 연결해 구동할 수 있습니다.
* 단, Turbo 모델 특유의 **8 steps / CFG 1.0 / 전용 Sigmas** 스케줄을 워크플로우에 반드시 맞춰야 합니다.

---

## 5. 기존 Ollama 정리 및 트러블슈팅

### 5.1 Ollama에 잘못 설치된 `Q2_K` 삭제하기
이미지 생성 용도로 Ollama에 잘못 설치한 `Q2_K` 모델이 더 이상 필요 없다면 아래 명령어로 4.5GB 용량을 바로 확보하실 수 있습니다:
```powershell
ollama rm hf.co/AtomicChat/Qwen-Image-2.1-Turbo-Uncensored-GGUF:Q2_K
```

### 5.2 자주 발생하는 오류 해결
1. **생성된 이미지가 뭉개지거나 이상하게 나올 때:**
   * `--sigmas 1.0,0.978453,0.95418,0.926626,0.89508,0.845148,0.704534,0.414568,0.0` 옵션이나 `--cfg-scale 1.0 --steps 8`이 누락되지 않았는지 확인하세요.
   * `stable-diffusion.cpp` 버전이 구버전(2026년 10월 6일 이전)이면 커스텀 `--sigmas`가 정상 적용되지 않습니다.
2. **CUDA Out of Memory (OOM) 발생 시:**
   * 해상도를 `2048x2048` 등 초고해상도로 높였을 때 VRAM이 부족할 수 있습니다. 명령어에 `--offload-to-cpu`를 추가하거나 `--vae-tiling` 옵션을 함께 사용하세요.
