---
title: "llama.cpp로 Qwen4-35B-A3B 로컬 PC 구동 가이드 (16GB VRAM 최적화)"
date: 2026-12-07T10:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["LLM", "llama.cpp", "Qwen", "MoE", "GGUF"]
series: ["로컬 AI & LLM 구동 실습"]
series_order: 2
summary: "llama.cpp의 MoE 전문가 레이어 CPU 분할(--n-cpu-moe), Engram 오프로딩, MTP 가속 옵션을 조합해 16GB VRAM + 32GB RAM 환경에서 35B MoE 모델을 쾌적하게 구동하는 방법입니다."
---

## 1. 실행 환경 (PC 사양)

| 항목 | 사양 |
| :--- | :--- |
| **GPU** | NVIDIA GeForce RTX 5080 Laptop GPU (VRAM 16 GB, 가용 ~15.2 GB) |
| **RAM** | 32 GB (가용 ~31.5 GB) |
| **CPU** | Intel Core Ultra 9 386H (16코어 / 16스레드) |
| **모델 저장 디스크** | `D:\ai-models\llama-cache` |

---

## 2. `llama.cpp`란?

`llama.cpp`는 개인 PC(GPU·CPU)에서 GGUF 형식의 로컬 LLM을 빠르고 가볍게 실행하기 위해 C/C++로 작성된 **오픈소스 AI 추론 엔진**입니다.

- **Ollama / LM Studio와의 관계**: Ollama와 LM Studio 모두 내부 핵심 엔진으로 `llama.cpp`를 사용합니다.
  - **`llama.cpp` (수동 기어)**: 터미널로 직접 실행. MoE 레이어 분할(`--n-cpu-moe`), Engram 오프로딩(`-ot`), MTP 가속(`--spec-type draft-mtp`) 등 최신·고급 메모리 제어를 100% 직접 튜닝할 수 있음.
  - **`Ollama` / `LM Studio` (자동 기어)**: 설치·관리가 편하지만 세부 메모리 튜닝이나 최신 아키텍처 옵션 반영이 한 박자 늦음.
- **실행 모드 차이**:
  - **`llama-server` (추천)**: 모델 연산은 내 PC(GPU/CPU)에서 로컬로 돌고, 브라우저는 채팅 UI(`http://localhost:8080`)만 띄워줌. 동시에 OpenAI 호환 API(`http://localhost:8080/v1`)도 제공.
  - **`llama-cli`**: 브라우저 없이 PowerShell 터미널 안에서 텍스트로 바로 대화.

---

## 3. 1단계: `llama.cpp` 설치 (`winget`)

PowerShell에서 아래 명령어로 설치합니다.

```powershell
winget install ggml.llamacpp
```

> [!NOTE] `winget` 설치 경로 참고
> `D:\llama` 같은 특정 폴더에서 `winget install`을 실행해도 **현재 폴더에는 설치되지 않습니다.**
> `winget`은 항상 Windows 기본 패키지 경로에 설치한 뒤 전역 `PATH`에 명령어(`llama-server`, `llama-cli` 등)를 등록합니다.
> - 실제 설치 경로: `C:\Users\<사용자명>\AppData\Local\Microsoft\WinGet\Packages\ggml.llamacpp_Microsoft.Winget.Source_8wekyb3d8bbwe`
> - 설치 후 **`PATH` 적용을 위해 PowerShell 창을 닫았다가 새로 열어야** `llama-server` 명령이 인식됩니다.

> [!TIP] Vulkan 빌드 vs CUDA 빌드
> `winget`은 호환성이 높은 **Vulkan 빌드**(`llama-b13043-bin-win-vulkan-x64.zip`)를 자동 설치합니다. 별도 CUDA DLL 없이 바로 RTX 5080에서 동작하며, 추후 프롬프트 처리 속도를 더 끌어올리고 싶을 때만 GitHub Releases에서 NVIDIA 전용 CUDA 빌드(`bin-win-cuda-12.4-x64.zip` + `cudart-...zip`)를 받아 교체하면 됩니다.

---

## 4. 2단계: GPU 인식 확인

새로 연 PowerShell에서 인식된 GPU 목록을 확인합니다.

```powershell
llama-server --list-devices
```

확인된 장치 목록:
```text
Available devices:
  Vulkan0: NVIDIA GeForce RTX 5080 Laptop GPU (16003 MiB, 15235 MiB free)
  Vulkan1: Intel(R) Graphics (18395 MiB, 17627 MiB free)
```

내장 그래픽(`Vulkan1`)에 레이어가 섞이지 않도록 실행 시 반드시 **`-dev Vulkan0`**을 지정합니다.

---

## 5. 3단계: 모델 저장 경로(`LLAMA_CACHE`) 지정

기본 경로가 `C:` 드라이브이므로, 용량이 넉넉한 `D:` 드라이브에 모델이 저장되도록 환경변수를 설정합니다.

```powershell
# 현재 PowerShell 세션에만 적용
$env:LLAMA_CACHE="D:\ai-models\llama-cache"
```

*(매번 입력하기 번거롭다면 아래 명령어로 사용자 환경변수에 영구 등록 후 PowerShell을 재시작합니다.)*
```powershell
[Environment]::SetEnvironmentVariable("LLAMA_CACHE", "D:\ai-models\llama-cache", "User")
```

---

## 6. 4단계: 모델 실행 및 웹 UI 접속

### `Qwen4-35B-A3B` (`UD-IQ3_XXS`) 실행 명령어 (16GB VRAM + 32GB RAM 최적화)

`Qwen4-35B-A3B`는 코어 MoE 35B(활성 ~3–3.8B) 외에 ~20B 규모의 Per-Layer N-gram(**Engram**) 테이블이 포함되어 있어 총 용량이 약 27.6 GB(`UD-IQ3_XXS` 기준)입니다. Engram과 앞쪽 MoE 레이어 일부를 32GB RAM으로 넘겨 RTX 5080 16GB VRAM 안에 맞춥니다.

```powershell
$env:LLAMA_CACHE="D:\ai-models\llama-cache"
llama-server -dev Vulkan0 `
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-IQ3_XXS `
  --spec-type draft-mtp --spec-draft-n-max 2 `
  --load-mode mmap --lazy-mode on `
  -ot per_layer_token_embd=CPU --n-cpu-moe 10 --no-mmproj-offload `
  -fa on -ctk q8_0 -ctv q8_0 -c 16384 --port 8080
```

| 옵션 | 역할 |
| :--- | :--- |
| `-dev Vulkan0` | Intel 내장 그래픽을 제외하고 RTX 5080만 사용 |
| `-hf unsloth/Qwen4-35B-A3B-GGUF:UD-IQ3_XXS` | Hugging Face에서 3-bit 동적 양자화 GGUF 자동 다운로드·로드 |
| `--spec-type draft-mtp --spec-draft-n-max 2` | Qwen4 내장 MTP(Multi-Token Prediction)로 토큰 생성 속도 가속 |
| `--load-mode mmap --lazy-mode on` | 메모리 매핑 및 지연 로딩으로 초기 메모리 점유 최소화 |
| `-ot per_layer_token_embd=CPU` | 무거운 Engram(임베딩 테이블)을 VRAM 대신 CPU/RAM에 배치 |
| `--n-cpu-moe 10` | 앞쪽 10개 레이어의 MoE Expert를 RAM으로 오프로딩하여 VRAM 여유 확보 |
| `--no-mmproj-offload` | 비전 모듈(`mmproj-BF16.gguf`, 0.84 GB)을 CPU에 배치 (이미지 미사용 시 `--no-mmproj`로 아예 생략 가능) |
| `-fa on -ctk q8_0 -ctv q8_0` | Flash Attention 활성화 + KV 캐시 8-bit 양자화로 VRAM 절약 |
| `-c 16384 --port 8080` | 컨텍스트 길이 16K, 로컬 웹 서버 포트 8080 |

로딩이 완료되면 웹 브라우저에서 **`http://localhost:8080`** 으로 접속해 바로 채팅할 수 있습니다.

### (참고) `Qwen3.6-35B-A3B` (`UD-Q4_K_M`) 실행 명령어

Engram 테이블이 없는 35B 구조라 4-bit 품질로도 가볍게 돌릴 수 있습니다.

```powershell
$env:LLAMA_CACHE="D:\ai-models\llama-cache"
llama-server -dev Vulkan0 `
  -hf unsloth/Qwen3.6-35B-A3B-GGUF:UD-Q4_K_M `
  -ngl 99 --n-cpu-moe 20 --flash-attn on --jinja -c 32768 --port 8080
```

---

## 7. 5단계: 트러블슈팅 기록

### 1) `failed to create symlink: A required privilege is not held by the client`
- **로그 레벨**: `W` (경고)
- **원인**: Windows 일반 권한에서 심볼릭 링크 생성이 막혀 발생하는 경고.
- **조치**: `switching to degraded mode`로 자동 우회되어 정상 다운로드·실행되므로 **무시해도 됨** (실행 실패 원인이 아님).

### 2) `vk::Device::allocateMemory: ErrorOutOfDeviceMemory` (모델 로드 실패)
- **발생 로그**:
  ```text
  W common_fit_params: failed to fit params to free device memory: model_params::tensor_buft_overrides already set by user, abort
  ggml_vulkan: Device memory allocation of size 903911424 failed.
  ggml_vulkan: vk::Device::allocateMemory: ErrorOutOfDeviceMemory
  ```
- **원인**:
  1. `-ot per_layer_token_embd=CPU`를 수동 지정하면 `llama-server`의 자동 VRAM 맞춤(`--fit`) 기능이 꺼짐.
  2. Engram을 뺀 나머지 코어 가중치 + `mmproj`(0.84 GB) + 컨텍스트 버퍼가 RTX 5080 가용 VRAM(~15.2 GB)을 약 1~2 GB 초과함.
- **해결**:
  - `--n-cpu-moe 10`, `--no-mmproj-offload`, `-fa on -ctk q8_0 -ctv q8_0` 옵션 추가.
  - 이미 `D:\ai-models\llama-cache`에 다운로드된 파일(~27.6 GB)은 재다운로드 없이 그대로 재사용됨.
- **추가 튜닝**:
  - 실행 성공 후 작업 관리자에서 GPU VRAM 여유가 남으면 `--n-cpu-moe` 숫자를 `10` → `8` → `6` 순으로 줄여 GPU 비중(속도)을 높일 수 있음.
  - 반대로 여전히 OOM이 발생하면 `12`~`14`로 늘리거나 `--no-mmproj`로 비전 모듈을 완전히 비활성화.
