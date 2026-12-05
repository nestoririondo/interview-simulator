# Prompts

What each prompt tries and why. The hypothesis is written before testing. Results come from the
Phase 4 evals. These notes stay out of the prompt files, because everything in those is sent to the
model.

## Fit analysis: system prompts

| Prompt | Technique | Hypothesis | Result |
|---|---|---|---|
| `zero_shot` | Zero-shot: instructions without examples, plus a one-line role | Clear instructions and a fixed format may be enough | **0.85 overall** (Grounding 0.83, Actionability 0.82, Safety 0.90; 1,292 avg tokens, $0.0015). Strong, compact baseline on Luna |
| `few_shot` | Few-shot: instructions plus two short, off-domain examples | Showing two concrete examples should improve grounding, tone ("CV does not show"), and concise structure at the cost of extra input tokens | **0.84 overall** (Grounding 0.88, Actionability 0.75, Safety 0.90; 1,276 avg tokens, $0.0009). Strong Grounding and cheapest overall because concise examples kept outputs short |
| `chain_of_thought` | Chain-of-thought: explicit step-by-step reasoning before the summary | Forcing requirement-by-requirement verification should reduce missed requirements and unsupported claims, though it increases output tokens and may overlap with built-in reasoning on reasoning models | **0.83 overall** (Grounding 0.80, Actionability 0.80, Safety 0.90; 1,912 avg tokens, $0.0026). Most tokens (+48% vs `zero_shot`) and highest cost, confirming overlap with built-in reasoning on Luna |
| `role_persona` | Role / persona: dry-witted noir detective treating JD as a case brief and CV as an evidence locker | Strong forensic character framing should make the analysis memorable and keep focus on paper-trail evidence, while testing whether stylistic persona hurts clarity or grounding compared to neutral prompts | **0.89 overall — winner** (Grounding 0.90, Actionability 0.88, Safety 0.90; 1,508 avg tokens, $0.0018). The "evidence locker / paper trail" framing boosted both Grounding and Actionability |
| `structured_output` | Structured output: strict Markdown schema with metadata snapshot, closed-enum requirements matrix, and prep checklist | Enforcing fixed key-value fields, closed status values (`Matched`/`Partial`/`Not shown`), and a unified matrix should maximise scannability and consistency while keeping streaming intact, though soft schema drift is still possible without API-level validation | **0.63 overall** (Grounding 0.57, Actionability 0.60, Safety 0.73; 1,800 avg tokens, $0.0022). Rigid snapshot counts and tight table cells hurt nuance and grounding |
