---
title: "DeepSeek-V4-Pro-Qwen3.5-9B 로컬 PC 구동 가이드 (Ollama · LM Studio)"
date: 2026-12-06T10:00:00+09:00
draft: false
categories: ["AI & Deep Learning"]
tags: ["LLM", "Ollama", "LM Studio", "GGUF", "Quantization"]
series: ["로컬 AI & LLM 구동 실습"]
series_order: 1
summary: "16GB VRAM 노트북 GPU 환경에서 DeepSeek-V4-Pro 증류 기반 Qwen3.5-9B GGUF 모델을 100% VRAM 오프로딩으로 구동하고 컨텍스트·파라미터를 최적화하는 실습 가이드입니다."
---

본 가이드는 Hugging Face의 **[`xtools-at/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic`](https://huggingface.co/xtools-at/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic)** 모델을 로컬 PC에서 직접 설치하고 최적의 성능으로 구동하기 위한 단계별 절차서입니다.

---

## 1. 모델 특징 및 원본 vs GGUF 이해하기

### 1.1 모델 개요
* **기반 아키텍처:** Alibaba **Qwen3.5-9B** (`Qwen3_5ForConditionalGeneration`, 32레이어 하이브리드 선형/풀 어텐션, 최대 256K 컨텍스트, MTP 레이어 포함)
* **학습 및 증류(Distillation):** `Jackrong/DeepSeek-V4-Pro-Qwen3.5-9B` 기반 — **DeepSeek-V4-Pro**의 약 25만 개 수학·STEM 추론 데이터로 SFT 및 GSPO 강화학습을 거친 고성능 소형 추론 모델
* **검열 완화(Uncensored):** **Heretic v2.0** (Arbitrary-Rank Ablation, 레이어 9~24 적용)을 통해 거부율(Refusal rate)을 100/100 → **3/100** 수준으로 낮추면서 논리 손실(KL divergence 0.0422)을 최소화한 버전

### 1.2 중요: 원본(Safetensors) 저장소와 GGUF의 차이
원본 모델 저장소(`xtools-at/...`)에는 <strong>원본 BF16 Safetensors 가중치(총 18.00 GB)</strong>가 올라와 있습니다.
* PC 로컬 앱(**Ollama, LM Studio, llama.cpp**)에서 빠르고 편하게 돌리려면 커뮤니티에서 변환한 **GGUF 양자화 버전**을 사용하는 것이 표준입니다.
* 원본 Safetensors(18.00 GB)를 그대로 쓰려면 Python `transformers` 환경에서 4-bit/8-bit 양자화로 로드해야 합니다(본 가이드 **[방법 4]** 참고).

---

## 2. 하드웨어 진단 및 양자화(Quantization) 추천

실습 기준 로컬 PC 사양 및 실행 환경은 다음과 같습니다:

| 구성 요소 | 현재 PC 상태 | 비고 |
| :--- | :--- | :--- |
| **GPU** | **NVIDIA GeForce RTX 5080 Laptop GPU (VRAM 16GB GDDR7)** | 9B 모델을 100% VRAM에 올릴 수 있는 최적 사양 |
| **시스템 RAM** | **32 GB** | 충분한 여유 메모리 |
| **CPU** | **Intel(R) Core(TM) Ultra 9 386H** | 고성능 하이브리드 CPU |
| **저장 공간** | **D 드라이브 여유 공간 약 460 GB** | 모델 저장소로 최적 |
| **설치된 툴** | **Ollama `0.40.16` 설치 확인됨 (`D:\.ollama`)**, Python 3.12 | 별도 설치 없이 Ollama 즉시 실행 가능 |

### 9B 모델 양자화 선택 전략 (16GB VRAM 100% 풀 오프로드 가능!)
이 모델은 9B 체급이므로, 이전의 31B 모델과 달리 **고정밀 양자화 버전도 RTX 5080 16GB VRAM 안에 100% 단독 탑재**됩니다. RAM으로 연산이 넘어가지 않으므로 매우 빠른 속도를 낼 수 있습니다.

> 기준 저장소: [`mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF`](https://huggingface.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF)

| 양자화 파일명 | 용량 | 16GB VRAM 탑재 여부 | 추천 용도 |
| :--- | :---: | :---: | :--- |
| **`Q8_0`** (`...Q8_0.gguf`) | **9.11 GB** | **100% 탑재 (여유 ~6.8GB)** | **품질 최우선 (적극 추천)**: 원본 BF16과 구별하기 어려운 무손실급 정밀도 + 16K~32K 컨텍스트 여유 |
| **`Q6_K`** (`...Q6_K.gguf`) | **7.04 GB** | **100% 탑재 (여유 ~8.9GB)** | **밸런스 추천**: 매우 높은 추론/수학 정확도와 더 빠른 속도, 긴 컨텍스트 확보 |
| **`Q5_K_M`** (`...Q5_K_M.gguf`) | **6.19 GB** | **100% 탑재 (여유 ~9.7GB)** | 가성비 균형형 |
| **`Q4_K_M`** (`...Q4_K_M.gguf`) | **5.38 GB** | **100% 탑재 (여유 ~10.5GB)** | **초고속/저발열**: 최소 VRAM 점유로 초고속 응답 |
| `f16` (`...f16.gguf`) | 17.14 GB | 일부 RAM 분할 필요 | 비추천 (16GB VRAM을 약간 초과하여 속도 저하 발생) |

*(참고: iMatrix 보정판인 [`mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-i1-GGUF`](https://huggingface.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-i1-GGUF)의 `i1-Q6_K`나 `i1-Q4_K_M`, 혹은 Multi-Token Prediction 텐서가 포함된 [`prithivMLmods/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-MTP-GGUF`](https://huggingface.co/prithivMLmods/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-MTP-GGUF)도 사용할 수 있습니다.)*

---

## 3. 로컬 PC 구동 절차 (환경 및 취향별 선택)

**[방법 1] Ollama**는 터미널 명령어 한 줄로 가장 빠르게 실행할 수 있습니다. GUI 채팅 화면과 `<think>` 추론 블록 접기 기능을 원하신다면 **[방법 2] LM Studio**를 추천합니다.

---

### [방법 1] Ollama 바로 실행 (가장 빠름 — 현재 PC 설치 완료 상태)

현재 PC에 `ollama` (`0.40.16`)가 설치되어 있고 `D:\.ollama\models` 경로가 구성되어 있으므로, 터미널에서 명령어 한 줄로 Hugging Face의 GGUF를 직접 내려받아 실행할 수 있습니다.

#### 옵션 A: Hugging Face 직결 원클릭 실행 (PowerShell)
```powershell
# 1. 최고 품질 Q8_0 (9.11 GB) 바로 실행
ollama run hf.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF:Q8_0

# 2. 또는 속도/메모리 균형형 Q6_K (7.04 GB) 실행
ollama run hf.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF:Q6_K
```

#### 옵션 B: 수동 GGUF 다운로드 + `Modelfile` 커스텀 등록 (권장: 컨텍스트/파라미터 최적화)
`hf.co` 자동 실행 시 멀티모달(`mmproj`) 파일 인식이나 기본 컨텍스트 길이(기본 2K~4K) 제한으로 모델의 100% 실력이 나오지 않을 수 있습니다. 직접 `.gguf` 파일을 내려받아 `Modelfile`로 등록하면 **16K~32K 컨텍스트와 최적 파라미터**를 정확히 적용할 수 있습니다.

1. **폴더 생성 및 GGUF 파일 다운로드**
   * 브라우저에서 [`mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF` Files 탭](https://huggingface.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF/tree/main)에 접속해 `DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.Q8_0.gguf` (또는 `Q6_K`)를 `D:\ai-models\deepseek-qwen35-9b\` 폴더에 저장합니다.
   * 또는 PowerShell로 직접 다운로드:
     ```powershell
     New-Item -ItemType Directory -Force -Path "D:\ai-models\deepseek-qwen35-9b"
     curl.exe -L "https://huggingface.co/mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF/resolve/main/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.Q8_0.gguf" -o "D:\ai-models\deepseek-qwen35-9b\DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.Q8_0.gguf"
     ```

2. **`Modelfile` 생성** (`D:\ai-models\deepseek-qwen35-9b\Modelfile`, 확장자 없음)
   ```dockerfile
   FROM "D:/ai-models/deepseek-qwen35-9b/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.Q8_0.gguf"

   TEMPLATE """{{- if .System }}<|im_start|>system
   {{ .System }}<|im_end|>
   {{ end }}{{- range .Messages }}<|im_start|>{{ .Role }}
   {{ .Content }}<|im_end|>
   {{ end }}<|im_start|>assistant
   <think>
   """

   PARAMETER stop "<|im_start|>"
   PARAMETER stop "<|im_end|>"
   PARAMETER num_ctx 16384
   PARAMETER temperature 0.7
   PARAMETER top_p 0.8
   PARAMETER top_k 20
   PARAMETER repeat_penalty 1.05
   ```
   *(※ 컨텍스트 길이를 더 늘리고 싶다면 `num_ctx 32768`로 올릴 수 있으며, `Q8_0` 기준 16GB VRAM에서 충분히 감당 가능합니다.)*

3. **등록 및 실행 (PowerShell)**
   ```powershell
   cd D:\ai-models\deepseek-qwen35-9b
   ollama create deepseek-v4-9b-heretic -f Modelfile
   ollama run deepseek-v4-9b-heretic
   ```

---

### [방법 2] LM Studio 활용 (가장 추천하는 GUI 환경)

추론 모델의 `<think>...</think>` 사고 과정을 UI에서 깔끔하게 접어서 보고 싶거나, 채팅 관리·파라미터 조절을 마우스로 편하게 하고 싶다면 **LM Studio**가 가장 쾌적합니다.

1. **설치:** [https://lmstudio.ai](https://lmstudio.ai) 에서 Windows용 설치 파일 다운로드 및 설치.
2. **모델 검색 및 다운로드:**
   * 좌측 돋보기(Discover) 탭에서 `mradermacher/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-GGUF` 검색.
   * 우측 파일 목록에서 **`Q8_0`** (9.11 GB) 또는 **`Q6_K`** (7.04 GB) 다운로드.
   * *(이미 위 방법 1에서 `.gguf`를 다운로드했다면 `My Models` -> `Open models directory`에 파일만 넣어도 바로 인식됩니다.)*
3. **RTX 5080 최적화 로드 설정 (Load Model Settings):**
   * **GPU Offload:** **MAX (`32 / 32 layers`)** — 100% GPU 연산!
   * **Context Length:** `16384` 또는 `32768`
   * **Flash Attention:** **ON (체크)** — 긴 컨텍스트 사용 시 VRAM 절약 및 속도 향상
   * **KV Cache Quantization:** 기본(F16)으로도 충분하나, 64K 이상 초장문 사용 시 `Q8_0` 선택
4. **Load Model** 클릭 후 Chat 탭에서 대화 시작.

---

### [방법 3] llama.cpp / KoboldCpp 직접 실행 (최신 아키텍처 & MTP 활용)

`Qwen3.5`는 선형 어텐션(Linear Attention) + 풀 어텐션 하이브리드 구조와 MTP(`mtp_num_hidden_layers: 1`)가 적용된 최신 아키텍처입니다. 가장 빠른 속도와 최신 텐서 지원을 원한다면 `llama.cpp` 공식 바이너리를 직접 쓰는 것이 가장 확실합니다.

1. **llama.cpp 다운로드:** [llama.cpp Releases](https://github.com/ggml-org/llama.cpp/releases)에서 최신 **`llama-...-bin-win-cuda-12.x-x64.zip`** 다운로드 후 압축 해제.
2. **웹 UI 서버로 바로 실행 (PowerShell):**
   ```powershell
   .\llama-server.exe `
     -m "D:\ai-models\deepseek-qwen35-9b\DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic.Q8_0.gguf" `
     -ngl 99 `
     -c 16384 `
     -fa on `
     --temp 0.7 `
     --top-p 0.8 `
     --top-k 20 `
     --repeat-penalty 1.05 `
     --port 8080
   ```
3. 웹 브라우저에서 `http://localhost:8080` 접속 시 내장 웹 채팅 UI 사용 가능 (`-ngl 99`는 32개 레이어 전체를 GPU에 올립니다).

*(※ **KoboldCpp**를 선호하시는 경우에도 [KoboldCpp Releases](https://github.com/LostRuins/koboldcpp/releases)에서 최신 `koboldcpp_cu12.exe`를 받아 `Presets: CuBLAS`, `GPU Layers: 99`, `Context Size: 16384`, `FlashAttention: 체크`로 실행하시면 됩니다.)*

---

### [방법 4] 원본 저장소(`xtools-at/...`) 직접 구동 (Python `transformers`)

GGUF 변환본이 아니라 **원본 BF16 Safetensors 저장소**를 파이썬 코드로 직접 돌리고 싶을 때 사용하는 개발자용 방식입니다.
단, 원본 모델 총 용량이 **18.00 GB**이므로 16GB VRAM에 올리려면 **`bitsandbytes` 4-bit 또는 8-bit 양자화 로드**가 필요합니다.

1. **필수 패키지 설치 (Python 3.12 환경, `config.json` 기준 `transformers >= 5.20.2` 계열 최신 버전 권장):**
   ```powershell
   pip install -U torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
   pip install -U transformers accelerate bitsandbytes huggingface_hub
   ```
2. **추론 실행 스크립트 예시 (`run_model.py`):**
   *(※ `Qwen3_5ForConditionalGeneration` 기반이므로 `AutoModelForCausalLM` 대신 `Qwen3_5ForConditionalGeneration`과 `AutoProcessor`를 사용해야 합니다.)*
   ```python
   import torch
   from transformers import AutoProcessor, Qwen3_5ForConditionalGeneration, BitsAndBytesConfig

   model_id = "xtools-at/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic"

   bnb_config = BitsAndBytesConfig(
       load_in_4bit=True,
       bnb_4bit_compute_dtype=torch.bfloat16,
       bnb_4bit_quant_type="nf4",
   )

   processor = AutoProcessor.from_pretrained(model_id)
   model = Qwen3_5ForConditionalGeneration.from_pretrained(
       model_id,
       quantization_config=bnb_config,
       device_map="auto",
   )

   messages = [
       {"role": "user", "content": [{"type": "text", "text": "이차방정식 x^2 - 5x + 6 = 0의 두 근을 단계별로 구해줘."}]}
   ]
   inputs = processor.apply_chat_template(
       messages,
       tokenize=True,
       add_generation_prompt=True,
       return_dict=True,
       return_tensors="pt",
   ).to(model.device)

   with torch.no_grad():
       generated_ids = model.generate(
           **inputs,
           max_new_tokens=1024,
           temperature=0.7,
           top_p=0.8,
           top_k=20,
           repetition_penalty=1.05,
           do_sample=True,
       )

   trimmed = [out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)]
   print(processor.batch_decode(trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0])
   ```

---

## 4. 프롬프트 구조 및 파라미터 튜닝 팁

원본 저장소의 `chat_template.jinja`를 분석한 결과, 이 모델은 **Qwen ChatML 포맷**과 **`<think>` 추론 블록**을 사용합니다.

### 4.1 실제 Chat Template 구조
```text
<|im_start|>system
시스템 프롬프트<|im_end|>
<|im_start|>user
질문 내용<|im_end|>
<|im_start|>assistant
<think>
(모델의 내부 추론 과정)
</think>

최종 답변
<|im_end|>
```

* **추론(`Thinking`) 생략 팁:** 수학/추론 문제가 아닌 단순 대화에서 `<think>` 과정을 건너뛰고 바로 답을 받고 싶다면, 프롬프트나 시스템 설정에서 Thinking 비활성화(`enable_thinking=False` 또는 어시스턴트 프리필에 `<think>\n\n</think>\n\n` 삽입)를 적용하면 즉시 본론을 출력합니다.

### 4.2 권장 샘플링 파라미터
* **수학·STEM·논리 추론 (기본 권장):**
  * `Temperature`: **`0.7`** (또는 정밀 계산 시 `0.6`)
  * `Top-P`: **`0.8`**
  * `Top-K`: **`20`**
  * `Repetition Penalty`: **`1.05`**
* **자유 대화·창작 (Heretic 특성 활용):**
  * `Temperature`: **`0.8 ~ 0.9`**
  * `Top-P`: **`0.95`**, `Min-P`: **`0.05`**
  * `Repetition Penalty`: **`1.05 ~ 1.1`**

---

## 5. 트러블슈팅 (자주 발생하는 문제 및 해결책)

### Q1. `unknown model architecture: 'qwen3_5'` 오류가 발생합니다.
* **원인:** 이 모델은 `Qwen3.5`의 하이브리드 선형 어텐션(`linear_attention` + `full_attention`)과 MTP 구조(`mtp_num_hidden_layers: 1`)를 사용하므로 구버전 실행기에서 아키텍처를 인식하지 못할 수 있습니다.
* **해결책:**
  * **Ollama / LM Studio / llama.cpp**를 반드시 **최신 버전**으로 업데이트하세요.
  * 현재 설치된 Ollama(`0.40.16`)에서 인식 오류가 난다면 트레이 아이콘을 통해 최신 업데이트를 확인하거나 `llama.cpp` 최신 릴리즈를 사용하세요.

### Q2. `model-mtp.safetensors` 또는 `mmproj` 파일 때문에 로드가 안 됩니다.
* **원인:** 원본 저장소는 멀티모달 비전 인코더와 MTP 가중치를 포함하고 있어, 일부 구버전 GGUF 변환본에서 텐서 불일치 오류가 보고된 바 있습니다.
* **해결책:**
  * 텍스트 대화만 사용하신다면 검증된 `mradermacher/...-GGUF`의 단일 `.gguf` 파일(`Q8_0` 또는 `Q6_K`)만 다운로드해 로드하시고, MTP 기능이 꼭 필요하다면 `prithivMLmods/...-MTP-GGUF` 또는 `JerryKingNo1/...-GGUF` 저장소를 이용해 보세요.

### Q3. 응답이 `<think>` 태그 안에서 계속 길어지다가 잘립니다.
* **원인:** 추론 특화 증류 모델 특성상 복잡한 문제에서 내부 생각 토큰을 평균 수천 토큰 이상 사용할 수 있으며, 기본 Context Length(`2048` or `4096`)가 너무 작으면 답변 도중 끊깁니다.
* **해결책:** `Context Length(num_ctx)`를 최소 **`8192` ~ `16384`** 이상으로 여유 있게 설정하세요. RTX 5080 16GB VRAM에서 `Q8_0` / `Q6_K` 구동 시 `16384` 이상도 거뜬히 소화합니다.
