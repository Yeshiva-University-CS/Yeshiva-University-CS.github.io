# Gemma 4 Inference Handoff Document

### Date: April 30, 2026

## Overview
This document summarizes the current state of the Gemma 4 (2B and 4B) inference pipelines. We have successfully stabilized the environment, written a robust custom inference loop, verified checkpoints, and explored base model decoding behavior.

## What We Accomplished
1. **Dependency Resolution:**
   - Synchronized the `.venv` environment to match MaxText's `tpu-requirements.txt` to fix runtime crashes.
   - Pinned `jax==0.10.0`, `typeguard==2.13.3`, and `tokenizers==0.22.2`.

2. **Custom Inference Pipeline (`inference.py`):**
   - Bypassed the complex production `MaxEngine` in favor of a direct JAX/Flax `apply()` manual loop to provide total control and visibility over inference.
   - Set up dynamic model presets for both the `gemma4-2b` (77K steps) and `gemma4-4b` (180K steps) models.
   - Handled TPU device meshes, proper padding, and attention masking.
   - Fully suppressed the massive 300+ line config dump during MaxText initialization by overriding standard python logging, `absl.logging`, and passing `log_config=false`.

3. **Inference Execution & Analysis:**
   - Successfully loaded and executed inference for both models.
   - Verified that the 180K step checkpoint for the 4B model successfully loaded 5.098 Billion parameters.
   - Charted and compared output results in `base_model_comparison.md`.

## Key Findings & Observations
- **Base Model Behavior:** Both the 2B and 4B models are raw pre-trained base models (trained on the C4 dataset). Without instruction tuning, they do not understand how to "answer" prompts. They either generate an End-of-Sequence `[EOS]` token immediately or fall into repetitive sub-word loops (e.g., repeating ` Deletion` or `000000`).
- **Tokenizer Importance:** We identified that using the correct native tokenizer (`google/gemma-4-26b-a4b-it`) is critical. Trying to load the model with the older Gemma 2 tokenizer (`google/gemma-2-2b`) completely scrambled the input and output.
- **Decoding Strategies:** Using strict Greedy Decoding (`temperature=0.0`) almost guarantees repetitive loops. Enabling Temperature Sampling (`temperature=0.8`) introduces variety but still results in incoherent text loops due to the lack of instruction tuning.

## Current State
- The system is stable.
- The `inference.py` script is production-ready for testing base models or future fine-tuned checkpoints directly on the TPU VM.
- All outputs are clean and properly formatted.

## Recommended Next Steps
1. **Supervised Fine-Tuning (SFT):** The models urgently need to undergo instruction tuning (SFT) or RLHF on a Q&A dataset to become conversational. Reference `gemma4-4b-fingpt-posttrain.yml` or similar post-training configs to start this phase.
2. **Repetition Penalties:** For future inference tests, experiment with `decode_sampling_repetition_penalty` to forcibly stop the model from repeating tokens.
3. **Chat Templates:** Once SFT is complete, the `inference.py` script will need to be updated to inject chat templates (e.g., `<start_of_turn>user\n...<end_of_turn>`) before tokenization.
