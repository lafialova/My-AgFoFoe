---
name: msca-review
description: Evaluator-style review of one MSCA PF proposal section (1.1–3.2, abstract, CV, Table 5.2, Green Charter, ethics) against the template requirements and typical evaluator weaknesses. Argument = section id, e.g. "1.3".
---
# Section review

Argument: section id (`1.1`…`3.2`, `abstract`, `cv`/`4`, `5`, `8`, `ethics`). If missing, ask which section.

1. Read the section from `Mein_Antrag/` and the matching part of `03_Wissensbasis/04_Section_by_Section_Checklist.md`
   (plus `03_University_of_Graz_Host_Profile.md` for 1.3/2.1/2.2/3.2/5/8; `06_…` for gender/open science/ethics/AI;
   `05_…` for abstract/keywords). Also skim neighbouring sections for coherence (objectives ↔ WPs ↔ deliverables ↔ activities).
2. Run `python3 tools/msca_check.py --section <id>` for the heuristic findings.
3. Output:
   - **Coverage table**: each [M] required aspect → ✅ covered / ⚠️ weak / ❌ missing, with a quote (≤ 15 words) as evidence.
   - **Strengths** (as an evaluator would phrase them).
   - **Weaknesses** (ESR style: "The proposal does not sufficiently…"), prioritised.
   - **Concrete improvements**: max. 5, each with *what*, *why* and an *example sentence or structure* (clearly marked as suggestion, in the applicant's voice, without invented facts – use [placeholders] for facts you don't know).
   - **Space**: words vs. the section's share of 10 pages.
4. Do not edit the file unless asked.
