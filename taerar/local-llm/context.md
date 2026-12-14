# Context

## Machine

- **Host:** taerar-8-0 (homelab MacBook, this Mac)
- **Hardware:** Apple Silicon, `Mac17,12` (arm64, ~64 GB unified memory)
- **OS:** macOS 26.2 (Darwin 27.2.0)
- **GPU:** Apple GPU (MPS — Metal Performance Shaders)
- **CPU:** arm64 (Apple silicon)
- **Disk:** 926 GiB total, ~80 GiB free (tight — models occupy most of it)
- **Filesystem:** case-**sensitive** APFS. `taerar/` and an empty leftover `taEAR/`
  coexist at the repo root; only `taerar/` carries content and git-tracked files.

## Runtimes

Two independent runtimes share the same GPU and unified memory. Only one heavy
model should be resident at a time.

### Ollama — LLMs

- **Version:** 0.40.19, binary at `/opt/homebrew/bin/ollama`
- **Model store:** `~/.ollama/models` (`blobs/` ≈104 GB, `manifests/` ≈644 KB)
- **API:** `http://127.0.0.1:11434` (OpenAI-compatible)
- **Source of truth:** `ollama list`, `ollama show <model>`
- **Install/pull:** `ollama pull <model>` (registry) or
  `ollama pull hf.co/<user>/<repo>:<quant>` (Hugging Face GGUF)

### ComfyUI — video

- **Framework:** ComfyUI, commit `e9046258e6b3b08f4b22e7b1cd6c99dca31b6d69`
  - Location: `~/Documents/Default Project/ai-video-models/comfy/ComfyUI/`
  - Python 3.13 in a venv, torch 2.15 + MPS enabled
  - Custom node: `ComfyUI-GGUF` (`city96/ComfyUI-GGUF`) — loads GGUF-quantized models
  - GGUF loader nodes registered: `UnetLoaderGGUF`, `CLIPLoaderGGUF`, `DualCLIPLoaderGGUF`, `QuadrupleCLIPLoaderGGUF`, `TripleCLIPLoaderGGUF`
- **Port:** 8080 (default ComfyUI)
- **Launch:** `./venv/bin/python main.py --listen 127.0.0.1 --port 8080`

## Models

### LLM inventory (Ollama)

| Model | Size | Params | Quant | Context | Capabilities | Source |
|---|---|---|---|---|---|---|
| `qwen3.8:27b` | 18 GB | 27.8B | nvfp4 | 262k | completion, vision, tools, thinking | Ollama registry |
| `inkling-2-mini:26b-a5b` | 20 GB | 26.4B (≈5B active) | nvfp4 | 1M | completion, vision, tools, thinking | Ollama registry |
| `ripple-preview:65b-q4_K_M` | 38 GB | 64.8B | Q4_K_M | 2M | completion, tools, thinking | Ollama registry |
| `flint-1.1:40b-a2b` | 23 GB | 39.8B (≈2B active) | nvfp4 | 262k | completion, tools, thinking | Ollama registry |
| `Qwen3.8-27B-Uncensored` (`hf.co/JonathanColetti/...:...IQ2_M.gguf`) | 11 GB | 27.3B | IQ2_M | 262k | completion, vision, tools, thinking | Hugging Face GGUF |

- **Total Ollama store:** ≈104 GB on disk.
- **Architectures:** `qwen3_5`, `inkling2_loop`, `ricursive`, `flint`, `qwen35`
  (per `ollama show`).
- **Licenses:** Apache-2.0 for all registry models; the Hugging Face uncensored
  fine-tune carries its own card terms.
- The `-a5b` / `-a2b` suffixes denote sparse MoE builds — total parameters vs.
  active parameters per token.

### Video hardware/software stack

All video models live under
`~/Documents/Default Project/ai-video-models/comfy/ComfyUI/models/`.
Each model is a self-contained stack: diffusion model + text encoder + VAE(s).
GGUF files are loaded via the `ComfyUI-GGUF` node (not the standard `UNETLoader`
node, which expects safetensors only).

#### MiniMax H3 — active

| File | Size | Role |
|---|---|---|
| `diffusion_models/minimax_h3_fl2va_pruned-Q4_K.gguf` | 11 GB | Denoiser |
| `text_encoders/qwen3vl_32b_minimax_h3-Q4_K_M.gguf` | 17 GB | Text encoder |
| `vae/minimax_h3_video_vae_fp16.safetensors` | 4.8 GB | Video VAE |
| `vae/minimax_h3_audio_vae_fp32.safetensors` | 577 MB | Audio VAE |

- **Total stack:** ~33 GB
- **Source:** Hugging Face `unsloth/MiniMax-H3-GGUF` (manually downloaded into ComfyUI)
- **Model family:** MiniMax H3 ("Hailuo H3") — Hailuo/MiniMax, omni-modal video+audio system
- **Denoiser:** `fl2va` (first/last-frame → video) — accepts zero, one, or two input frames
- **Text encoder:** Qwen3-VL 32B Q4_K_M
- **VRAM at runtime:** ~35 GB unified memory
- **Resolution:** up to 960×544
- **Length:** up to 15 seconds @ 24 fps
- **Audio:** native 32 kHz stereo, generated jointly with video (not an added track)
- **Speed:** ~9–14 min per 5-second clip (measured on this Mac)
- **License:** MiniMax H3 Community License Agreement (not Apache/MIT — check for commercial use)
- **Strength:** video + synchronized native audio in one pass; highest blind-vote quality
  of any video model that fits in 64 GB RAM

### Deleted models (reference only)

Removed on 2026-12-14 during dedup. Files are gone; entries are kept so the
history and disk accounting stay understandable.

| Model | Stack size | Source | Why removed |
|---|---|---|---|
| Wan 2.2 I2V A14B | ~39 GB | HF `QuantStack/Wan2.2-I2V-A14B-GGUF` | Superseded by H3 (H3 covers I2V + audio + longer clips) |
| Wan 2.2 TI2V 5B | ~5 GB | HF `QuantStack/Wan2.2-TI2V-5B-GGUF` | Fast draft model, redundant capability-wise |
| LTX-2.5 22B | ~15 GB | HF `unsloth/LTX-2.5-GGUF` | Audio-video, redundant with H3; encoder was missing |
| HunyuanVideo 1.5 | ~16 GB | HF `Comfy-Org/Hunyuan-Video-1.5` | T2V only, redundant |

Download manifest with original URLs: `~/Documents/Default Project/ai-video-models/download.sh`.

## Workflow

**Text / vision / reasoning**
- Default chat, images and tool calls → `qwen3.8:27b`
- Long documents, whole repos → `inkling-2-mini` (1M) or `ripple-preview` (2M)
- Hardest reasoning → `ripple-preview:65b-q4_K_M`
- Cheap agent loop → `flint-1.1:40b-a2b`
- No refusals → `Qwen3.8-27B-Uncensored`

**Video**
- **T2V** (text-to-video): H3 with zero input frames
- **I2V** (image-to-video): H3 with one input frame
- **First+last frame**: H3 with two input frames (interpolates the middle)
- **Fast draft:** none on disk — every generation is a full H3 render

## Gotchas

- **Memory contention:** ComfyUI's H3 stack wants ~35 GB; `ripple-preview` wants
  ~38 GB. Loading both will swap or crash. Stop the Ollama model before a render
  (`ollama stop <model>`) or unload it by idling.
- GGUF video models are **not** listed in the standard ComfyUI model dropdowns —
  use `UnetLoaderGGUF` / `CLIPLoaderGGUF` / `DualCLIPLoaderGGUF` nodes.
- Ollama blobs are content-addressed and shared between models; deleting a tag
  may free less than its listed size if another tag references the same blob.
- APFS is lazy about releasing freed space; `df` may not reflect deleted models
  until the next write.
- `ollama list` sizes are logical; `du -sh ~/.ollama/models` is what the disk
  actually holds.
