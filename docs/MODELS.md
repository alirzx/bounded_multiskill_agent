# Model selection evidence (2026-12-26)

The provider's public model catalog was retrieved with GET /api/v1/models and
GET /api/v1/models?output_modalities=decisions. See the sanitized snapshot
model_evidence.json. This verifies listing and zero catalog pricing at the time,
not key-based inference, real provider capacity, or quality.

| Model | Total size evidence | Live catalog |
|---|---|---|
| Gemma 4 31B free | OpenRouter model page describes 30.7B dense | zero price, listed |
| Gemma 4 26B A4B free | OpenRouter describes 25.2B total, 3.8B active | zero price, listed |
| Perplexity Decider Flash V1.3 free | HF API safetensors total 4,539,265,536 (Qwen3.5-4B backbone) | zero price, listed via decisions query |
| Qwen3.8-27B free | HF API safetensors total 27,781,427,952 | absent from actual catalog; public free page exists |
| Qwen3-32B free | publisher/OR 32.8B total | absent from actual catalog; public free page exists |

The two Qwen IDs remain optional config values only: runtime checks must pass
before calling inference. Current defaults are Gemma 4 31B and Perplexity Flash
as they are catalog-listed at zero price, fallback Gemma 4 26B. The smaller
Decider avoids generation overhead in intent classification. Qwen4 35B A3B
ordinary endpoint is paid; even advertised parameter counts can exclude
auxiliary parameters, so it is not allowlisted. No paid fallback, no loose routing.
The live free catalog is mutable; code rechecks exact IDs and zero-priced
fields before inference, cached per service instance. Model counts come from
publisher/public metadata, not local downloads. Direct Gemma HF metadata retrieval was not usable in the sandbox; the Gemma counts here are publisher/provider-reported, not independently tallied from weight tensors.

## Sources

- [OpenRouter live chat catalog](https://openrouter.ai/api/v1/models)
- [OpenRouter decision catalog](https://openrouter.ai/api/v1/models?output_modalities=decisions)
- [Gemma 4 31B free](https://openrouter.ai/google/gemma-4-31b-it:free)
- [Gemma 4 26B A4B free](https://openrouter.ai/google/gemma-4-26b-a4b-it:free)
- [Gemma 4 model card](https://gemma.ai/models/gemma-4/model-card/)
- [Perplexity Flash free](https://openrouter.ai/perplexity/pplx-decider-flash-v1.3:free)
- [Perplexity Flash model card](https://huggingface.co/perplexity-ai/pplx-decider-flash-v1.3)
- [Perplexity HF metadata](https://huggingface.co/api/models/perplexity-ai/pplx-decider-flash-v1.3)
- [Qwen3.8 model metadata](https://huggingface.co/api/models/Qwen/Qwen3.8-27B)
- [Qwen3-32B model card](https://huggingface.co/Qwen/Qwen3-32B)
- [Qwen4 model card](https://huggingface.co/Qwen/Qwen4-35B-A3B)
- [Decisions API](https://openrouter.ai/docs/guides/features/decisions)
- [Structured outputs](https://openrouter.ai/docs/guides/features/structured-outputs)
- [Rate limits](https://openrouter.ai/docs/api_reference/limits)

Decisions and chat-completions have different schemas; the two clients use one
shared HTTP transport. The selected Gemma free pages describe JSON formatting
without guaranteed schema enforcement; Pydantic remains authoritative. Free
pricing does not imply availability. No live calls were made due to missing key.
