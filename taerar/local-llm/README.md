# Local models on this Mac

Every model running locally on the homelab MacBook (`taerar-8-0`): chat, vision
and reasoning LLMs served by **Ollama**, plus video generation driven by
**ComfyUI**. One GPU (Apple Silicon MPS) and 64 GB of unified memory are shared
between both runtimes, so only one heavy model runs at a time.

## All models at a glance

| Model | Kind | Size | Source | Main strength |
|---|---|---|---|---|
| `qwen3.8:27b` | LLM — vision, tools, thinking | 18 GB | Ollama registry (`ollama pull qwen3.8:27b`) | Everyday general-purpose driver: 27.8B, 262k context, sees images, calls tools |
| `inkling-2-mini:26b-a5b` | LLM — MoE, vision, tools | 20 GB | Ollama registry (`ollama pull inkling-2-mini:26b-a5b`) | **Longest-context workhorse**: 1M tokens, 26B total / ~5B active |
| `ripple-preview:65b-q4_K_M` | LLM — tools, thinking | 38 GB | Ollama registry (`ollama pull ripple-preview:65b-q4_K_M`) | **Biggest brain**: 64.8B, 2M context (preview, Q4_K_M) |
| `flint-1.1:40b-a2b` | LLM — MoE, tools, thinking | 23 GB | Ollama registry (`ollama pull flint-1.1:40b-a2b`) | Balanced reasoning: 40B total / ~2B active, 262k context |
| `Qwen3.8-27B-Uncensored` (IQ2_M) | LLM — vision, uncensored | 11 GB | Hugging Face `JonathanColetti/Qwen3.8-27B-Uncensored-GGUF` via `ollama pull hf.co/...` | Unfiltered answers; heavy 2-bit quant, so lowest fidelity of the five |
| **MiniMax H3** | Video + audio generator | 33 GB | Hugging Face `unsloth/MiniMax-H3-GGUF`, downloaded into ComfyUI | Video **with synchronized native stereo audio** in one pass |

**Total on disk: ~137 GB** (≈104 GB Ollama store + ≈33 GB ComfyUI video stack).

## LLMs (Ollama)

Installed through [Ollama](https://ollama.com), which also serves them over an
OpenAI-compatible API on `http://127.0.0.1:11434`.

### `qwen3.8:27b` — the daily driver
- 27.8B params, `nvfp4`, 262k context, Apache-2.0
- Capabilities: completion, vision, tools, thinking (low/medium/xhigh)
- **Strength:** the safest default. Fast enough for chat, reads images, uses
  tools, and holds a long working context.

### `inkling-2-mini:26b-a5b` — the long-context model
- 26.4B total / ~5B active (MoE, `inkling2_loop`), `nvfp4`, **1M context**, Apache-2.0
- Capabilities: completion, vision, tools, thinking (up to `max`)
- **Strength:** stuffing entire repos, logs, books or transcripts into one
  prompt. Sparse MoE keeps it quick despite the size.

### `ripple-preview:65b-q4_K_M` — the heavyweight
- 64.8B params (`ricursive`), Q4_K_M, **2M context**, Apache-2.0
- Capabilities: completion, tools, thinking
- **Strength:** the most capable model on the machine for hard reasoning and
  massive context. It is a *preview* build and the slowest of the LLMs.

### `flint-1.1:40b-a2b` — the middle ground
- 39.8B total / ~2B active (MoE, `flint`), `nvfp4`, 262k context, Apache-2.0
- Capabilities: completion, tools, thinking
- **Strength:** strong tool-calling reasoning at a fraction of `ripple`'s
  running cost, thanks to the sparse 2B active path.

### `Qwen3.8-27B-Uncensored` (IQ2_M) — the unfiltered variant
- 27.3B params, `IQ2_M`, 262k context, vision projector (CLIP, 460M)
- Source: `JonathanColetti/Qwen3.8-27B-Uncensored-GGUF` on Hugging Face,
  pulled with `ollama pull hf.co/JonathanColetti/...`
- **Strength:** answers without the usual refusal layer. The IQ2_M quant is
  aggressive, so expect noticeably weaker reasoning than `qwen3.8:27b` — it is
  the same base model, traded down for size and freedom.

## Video model (ComfyUI)

### MiniMax H3 — the only video model on this Mac

**Denoiser:** `minimax_h3_fl2va_pruned-Q4_K.gguf` — "first/last-frame → video"
**Text encoder:** `qwen3vl_32b_minimax_h3-Q4_K_M.gguf` (Qwen3-VL 32B, Q4_K_M)
**Video VAE:** `minimax_h3_video_vae_fp16.safetensors`
**Audio VAE:** `minimax_h3_audio_vae_fp32.safetensors`

**Specialization:** **video + synchronized native audio in one pass.** H3
generates video and 32 kHz stereo sound simultaneously — the audio is part of
the model output, not a layer added afterwards. Sound effects, ambience and
timing are synced to the action in the clip.

Up to **15-second clips** at 24 fps, 960×544, accepting 0, 1 or 2 input frames
(text→video, image→video, first+last frame). Highest blind-vote quality of any
video model that fits in 64 GB unified memory.

**Trade-offs**
- **Slowest:** ~9–14 min per 5-second clip on this Mac
- **Heaviest:** ~35 GB unified memory under load
- **Community license** — check the MiniMax H3 Community License Agreement
  before commercial use (not Apache/MIT)
- No fast/draft model remains — every generation is a full H3 render

## Capability coverage

| Need | Use |
|---|---|
| Everyday chat, vision, tools | `qwen3.8:27b` |
| Huge context (100k–1M+ tokens) | `inkling-2-mini` or `ripple-preview` |
| Hardest reasoning | `ripple-preview:65b-q4_K_M` |
| Cheap tool-calling agent | `flint-1.1:40b-a2b` |
| Unfiltered answers | `Qwen3.8-27B-Uncensored` |
| Text → video | MiniMax H3 |
| Image → video | MiniMax H3 |
| Video with audio | MiniMax H3 |

## Machine

- Apple Silicon, `Mac17,12`, ~64 GB unified memory
- macOS 26.2 (Darwin 27.2.0)
- GPU: Apple GPU via MPS (Metal Performance Shaders)
- Disk: ~80 GiB free of 926 GiB

## Runtimes

**Ollama** — LLMs
- Version 0.40.19, `/opt/homebrew/bin/ollama`
- Models: `~/.ollama/models` (blobs + manifests)
- API: `http://127.0.0.1:11434`

**ComfyUI** — video
- Commit `e9046258e6b3b08f4b22e7b1cd6c99dca31b6d69`
- Location: `~/Documents/Default Project/ai-video-models/comfy/ComfyUI/`
- Python 3.13 venv, torch 2.15, MPS enabled
- `ComfyUI-GGUF` custom node for GGUF loaders
- Launch: `./venv/bin/python main.py --listen 127.0.0.1 --port 8080`

## Files

Video models are self-contained stacks under
`~/Documents/Default Project/ai-video-models/comfy/ComfyUI/models/`:

```
diffusion_models/   # denoiser / UNet (GGUF or safetensors)
text_encoders/      # text encoder
vae/                # video + audio VAEs
```

GGUF files load via `UnetLoaderGGUF`, `CLIPLoaderGGUF` or `DualCLIPLoaderGGUF`
nodes — not the standard `UNETLoader` node, which expects safetensors only.

## Related

- `context.md` — full inventory, file names, runtime details, gotchas
- [`../docs/keychron-aten-kvm-nkro.md`](../docs/keychron-aten-kvm-nkro.md) — keyboard config for this Mac
