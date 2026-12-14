# Video models — local models on this Mac

Video generation models running locally on the homelab MacBook, driven by ComfyUI.

## What's on disk

| Model | Size | Capabilities | Audio | Quality rank |
|---|---|---|---|---|
| **MiniMax H3** | 33 GB | text→video, image→video (0/1/2 frames) | ✅ native stereo | #8 of 48 (Arena blind vote) |

**Total: ~33 GB** across one model, one runtime, one GPU (Apple Silicon MPS).

## MiniMax H3 — the only video model on this Mac

**Denoiser:** `minimax_h3_fl2va_pruned-Q4_K.gguf` — "first/last-frame → video"
**Text encoder:** `qwen3vl_32b_minimax_h3-Q4_K_M.gguf` (Qwen3-VL 32B, Q4_K_M)
**Video VAE:** `minimax_h3_video_vae_fp16.safetensors`
**Audio VAE:** `minimax_h3_audio_vae_fp32.safetensors`

### Specialization

**Video + synchronized native audio in one pass.** H3 generates video and
32 kHz stereo sound simultaneously — the audio is part of the model output,
not a layer added afterwards. Sound effects, ambience, and timing are synced
to the action in the clip.

Up to **15-second clips** at 24 fps, 960×544 resolution, up to 2 input frames
(0, 1, or 2 frames). It is the highest blind-vote quality of any video model
that fits in 64 GB unified memory.

### Trade-offs

- **Slowest:** ~9–14 min per 5-second clip on this Mac
- **Heaviest:** ~35 GB unified memory under load
- **Audio-only output** — if you want silent video, mute the audio track
- **Community license** — check the MiniMax H3 Community License Agreement
  before commercial use (not Apache/MIT)
- **Only fast/draft model was deleted** — every generation is a full H3 render

## Capability coverage

| Capability | Covered by |
|---|---|
| Text → video | H3 |
| Image → video | H3 |
| Audio output | H3 |
| High resolution | H3 (960×544) |
| Long clips | H3 (15 s) |
| Fast iteration | ❌ (deleted — was Wan TI2V 5B) |

## Machine

- Apple Silicon, `Mac17,12`, ~64 GB unified memory
- macOS 26.2 (Darwin 27.2.0)
- GPU: Apple GPU via MPS (Metal Performance Shaders)

## Runtime

- ComfyUI, commit `e9046258e6b3b08f4b22e7b1cd6c99dca31b6d69`
- Python 3.13 venv, torch 2.15, MPS enabled
- `ComfyUI-GGUF` custom node for GGUF loaders
- Models live under `~/Documents/Default Project/ai-video-models/comfy/ComfyUI/models/`

## Files

Each model is a self-contained stack:

```
diffusion_models/   # denoiser / UNet (GGUF or safetensors)
text_encoders/      # text encoder
vae/                # video + audio VAEs
```

GGUF files are loaded via `UnetLoaderGGUF`, `CLIPLoaderGGUF`, or
`DualCLIPLoaderGGUF` nodes — not the standard `UNETLoader` node, which expects
safetensors only.

## Related

- `context.md` — full model inventory, file sizes, gotchas
- `docs/keychron-aten-kvm-nkro.md` — keyboard config for this Mac
