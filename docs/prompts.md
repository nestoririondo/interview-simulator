# Prompts

What each prompt tries and why. The hypothesis is written before testing. Results come from the
Phase 4 evals. These notes stay out of the prompt files, because everything in those is sent to the
model.

## Fit analysis: system prompts

| Prompt | Technique | Hypothesis | Result |
|---|---|---|---|
| `zero_shot` | Zero-shot: instructions without examples, plus a one-line role | Clear instructions and a fixed format may be enough | Not tested |
| `few_shot` | Few-shot: instructions plus two short, off-domain examples | Showing two concrete examples should improve grounding, tone ("CV does not show"), and concise structure at the cost of extra input tokens | Not tested |
| `chain_of_thought` | Chain-of-thought: explicit step-by-step reasoning before the summary | Forcing requirement-by-requirement verification should reduce missed requirements and unsupported claims, though it increases output tokens and may overlap with built-in reasoning on reasoning models | Not tested |
| `role_persona` | Role / persona: dry-witted noir detective treating JD as a case brief and CV as an evidence locker | Strong forensic character framing should make the analysis memorable and keep focus on paper-trail evidence, while testing whether stylistic persona hurts clarity or grounding compared to neutral prompts | Not tested |
| `structured_output` | Structured output: strict Markdown schema with metadata snapshot, closed-enum requirements matrix, and prep checklist | Enforcing fixed key-value fields, closed status values (`Matched`/`Partial`/`Not shown`), and a unified matrix should maximise scannability and consistency while keeping streaming intact, though soft schema drift is still possible without API-level validation | Not tested |
