# Context

## Machine

- **Host:** taEAR-8-0 (homelab MacBook, this Mac)
- **Hardware:** Apple Silicon, `Mac17,12` (arm64, ~64 GB unified memory)
- **OS:** macOS 26.2 (Darwin 27.2.0)
- **GPU:** Apple GPU (MPS — Metal Performance Shaders)
- **CPU:** arm64 (Apple silicon)
- **Disk:** ~68 GiB free at time of writing (tight — models take up most of it)

## Runtime

- **Framework:** ComfyUI, commit `e9046258e6b3b08f4b22e7b1cd6c99dca31b6d69`
  - Location: `~/Documents/Default Project/ai-video-models/comfy/ComfyUI/`
  - Python 3.13 in a venv, torch 2.15 + MPS enabled
  - Custom node: `ComfyUI-GGUF` (`city96/ComfyUI-GGUF`) — loads GGUF-quantized models
  - GGUF loader nodes registered: `UnetLoaderGGUF`, `CLIPLoaderGGUF`, `DualCLIPLoaderGGUF`, `QuadrupleCLIPLoaderGGUF`, `TripleCLIPLoaderGGUF`
- **Port:** 8080 (default ComfyUI)
- **Launch:** `./venv/bin/python main.py --listen 127.0.0.1 --port 8080`

## Models

All models live under `~/Documents/Default Project/ai-video-models/comfy/ComfyUI/models/`.
Each model is a self-contained stack: diffusion model + text encoder + VAE(s).
GGUF files are loaded via the `ComfyUI-GGUF` node (not the standard `UNETLoader`
node, which expects safetensors only).

### MiniMax H3

| File | Size | Role |
|---|---|---|
| `diffusion_models/minimax_h3_fl2va_pruned-Q4_K.gguf` | 11 GB | Denoiser |
| `text_encoders/qwen3vl_32b_minimax_h3-Q4_K_M.gguf` | 17 GB | Text encoder |
| `vae/minimax_h3_video_vae_fp16.safetensors` | 4.8 GB | Video VAE |
| `vae/minimax_h3_audio_vae_fp32.safetensors` | 577 MB | Audio VAE |

- **Total stack:** ~33 GB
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

### Wan 2.2 I2V A14B (deleted — keep as reference)

| File | Size | Role |
|---|---|---|
| `diffusion_models/Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf` | 14 GB | High-noise expert |
| `diffusion_models/Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf` | 14 GB | Low-noise expert |
| `text_encoders/umt5-xxl-encoder-Q8_0.gguf` | 5.6 GB | Text encoder (shared with TI2V 5B) |
| `vae/Wan2.1_VAE.safetensors` | 256 MB | VAE |

- **Total stack:** ~39 GB
- **Model family:** Wan 2.2 A14B (Alibaba), MoE image-to-video
- **Denoiser:** dual-expert (High + Low Noise) — loaded together via `DualCLIPLoaderGGUF`
- **Text encoder:** umt5-xxl Q8
- **VRAM at runtime:** ~45 GB unified memory
- **Resolution:** 480×320 up to 720p
- **Length:** 5 s @ 16 fps
- **Audio:** none
- **Speed:** ~3–4 min per clip with Lightning 4-step LoRA
- **License:** Apache 2.0
- **Strength:** best quality image→video from a starting image; best motion coherence;
  text→video also works. No audio output.
- **Deleted:** 2026-12-14 — superseded by H3 (H3 covers I2V + audio + longer clips)

## Workflow

- **I2V** (image-to-video): seed with a single image → Wan A14B would produce best
  pure-video quality; H3 does I2V with audio
- **T2V** (text-to-video): H3 or Wan (both support it)
- **Fast draft:** none on disk anymore (TI2V 5B was deleted) — every generation is a full render

## Gotchas

- GGUF models are **not** listed in the standard ComfyUI model dropdowns — use
  `UnetLoaderGGUF` / `CLIPLoaderGGUF` / `DualCLIPLoaderGGUF` nodes
- Two pipelines resident at once exhaust unified memory on a 64 GB Mac —
  only one video generation at a time
- APFS is lazy about releasing freed space; `df` may not reflect deleted models
  until the next write
