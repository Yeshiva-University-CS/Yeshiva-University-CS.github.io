# Gemma 4 Base Models: Inference Comparison

This document charts the greedy-decoding outputs of the two base models trained on the C4 dataset: **Gemma4-2B** (77K steps) and **Gemma4-4B** (180K steps).

Because these are base models, their outputs are raw text continuations. They lack instruction-tuning, causing them to frequently hit immediate End-Of-Sequence `[EOS]` tokens or fall into repetitive greedy decoding loops.

| Prompt | Gemma4-2B (2.039B) Output | Gemma4-4B (5.098B) Output |
| :--- | :--- | :--- |
| **`The meaning of life is`** | `[EOS at step 1]` | `[EOS at step 1]` |
| **`A funny joke about YU computer science is `** | `2DeletionDeletionDeletion...` (repeats to 64 tokens) | `[EOS at step 1]` |
| **`A funny joke about Yeshiva University is `** | `2FACTFACTFACTFACT...` (repeats to 64 tokens) | `[EOS at step 1]` |
| **`Why is AI a religious issue? Because `** | `2ținutținutținutținut...` (repeats to 64 tokens) | `2014 is the` <br> `[EOS at step 7]` |
| **`1+1= `** | ` énon énon énon...` (repeats to 64 tokens) | `[64 blank space characters]` |

### The Effect of Tokenizers and Sampling (Jacob Neuer & Eitan Traurig's Run vs. Our Run)

We tested the **Gemma4-4B** model with a new set of prompts and compared our outputs against a known good run from another team, comprised of [Jacob Neuer](https://www.linkedin.com/in/jacob-neuer/) and [Eitan Traurig](https://www.linkedin.com/in/eitan-traurig-3332b2261/). 

**What we did differently:**
1. **Tokenizer Mismatch:** We used the `google/gemma-4-26b-a4b-it` tokenizer, while the other team correctly used the `google/gemma-2-2b` tokenizer which the model was actually trained on. Using the wrong tokenizer completely scrambles the text before it even reaches the model, causing the severe degradation we saw.
2. **Decoding Strategy:** We used strict greedy decoding (`temperature=0.0`), which almost guarantees repetitive loops for base models. They used sampling (`temperature=0.8`), which introduces variety and breaks the loops.

| Prompt | Our Model <br> (Native Gemma-4 Tokenizer + Greedy) | Our Model <br> (Native Gemma-4 Tokenizer + Temp 0.8) | Our Model <br> (Wrong Gemma-2 Tokenizer + Temp 0.8) | Jacob & Eitan's Model <br> (Gemma-2 Tokenizer + Temp 0.8) |
| :--- | :--- | :--- | :--- | :--- |
| **`The capital of France is`** | `[EOS at step 1]` | `[EOS at step 1]` | `[EOS / Empty]` | `the capital of the Italian state of France. It is the capital...` |
| **`Once upon a time in a land far away`** | ` away away away...` (repeats) | ` away away away...` (repeats) | `essential ^ previewsattended...` (garbage) | `, the world was a place of great beauty and beauty...` (repeats) |
| **`The theory of relativity states that`** | ` relativity states that...` (repeats) | ` the and the is the` <br> `[EOS at step 6]` | ` обовDEEDEEattended...` (garbage) | ` the universe is a system of systems of systems...` (repeats) |
| **`Artificial intelligence will`** | `󠁳󠁳󠁳󠁳...` (repeats) | ` програми além além...` (repeats) | `北海道北海道北海道...` (garbage) | ` be the next big thing in the world of AI.` |
| **`The best way to learn a new language is`** | `[EOS at step 1]` | `[EOS at step 1]` | `ख्याВопросыВопросы...` (garbage) | ` to learn a new language.` |
| **`In the year 2050`** | `000000...` (repeats) | `000000...` (repeats) | `tetentetentetenteten...` (garbage) | `, the United States was the world's largest economy...` (repeats) |

### Observations:
- **Gemma4-4B** is highly prone to falling into repetitive sub-word token loops.
- Neither model can properly answer questions or converse, confirming the need for a Supervised Fine-Tuning (SFT) stage.
- **Note on 64 tokens:** When a model enters an infinite generation loop, it stops at exactly 64 tokens because of the `--max_new_tokens 64` default limit enforced in the `inference.py` script.

### The Missing `<bos>` Token Bug (Fixed)

Upon further investigation, we discovered that the "Tokenizer Mismatch" and "Decoding Strategy" were not the true root causes of the broken text generation. The actual issue was a **missing Start-of-Sequence (`<bos>`) token**.

Gemma models are extremely sensitive to the `<bos>` token (Token ID `2`). When `inference.py` encoded the prompts, it relied on `tokenizer.encode(prompt, add_special_tokens=True)`. However, the HuggingFace implementation for the `gemma-4-26b-a4b-it` tokenizer does *not* automatically prepend the `<bos>` token during encoding. Without it, the model fails to recognize the start of a sequence, resulting in immediate `[EOS]` outputs or infinite token loops.

By manually prepending `tokenizer.bos_token_id` to the input sequence, both the 2B and 4B models successfully generate syntactically coherent text.

| Prompt | Our Gemma4-2B (Fixed `<bos>` + Temp 0.8) | Our Gemma4-4B (Fixed `<bos>` + Temp 0.8) |
| :--- | :--- | :--- |
| **`The capital of France is`** | ` a city of only a few places in the Philippines. It has a population` | ` the world’s second-highest-ever capital of the country, according` |
| **`Once upon a time in a land far away`** | `, and the only time to be in a land of land has come to` | `, a lot is known about the name of this region and the place it` |
| **`The theory of relativity states that`** | ` the world is only a few years away from a particular point of view.` | ` the world is only a few years old. This is a more general description` |
| **`Artificial intelligence will`** | ` tell you about the various ways to deal with your medical needs. For example` | ` grow up to 60% by the year 2050` |
| **`The best way to learn a new language is`** | ` to use the word "I have no clue where it is." This is` | ` to have some new friends! We have a variety of resources to help you` |
| **`In the year 2050`** | `, a lot is known about the fact that a lot of people are still` | `, a number of companies were looking for ways to improve their operations as a`

### Updated Observations:
- Both models are now correctly parsing prompts and generating human-readable text.
- The 4B model demonstrates slightly more sophisticated grammatical structures and coherent (though hallucinated) continuations compared to the 2B model.
- Because these are raw pre-trained base models without instruction-tuning (SFT), they do not answer questions. They simply predict the most probable next words based on their training data.
