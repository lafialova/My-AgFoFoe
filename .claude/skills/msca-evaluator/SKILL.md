---
name: msca-evaluator
description: Mock evaluation of the complete MSCA PF proposal in Mein_Antrag/ by an independent evaluator subagent – scores per criterion and an ESR-style report.
---
# Mock evaluation

1. Run `python3 tools/msca_check.py` first; note CRITICAL eligibility/formal issues.
2. Delegate to the `msca-evaluator` subagent (Agent tool, subagent_type `msca-evaluator`) with the instruction to evaluate
   all drafts in `Mein_Antrag/` independently. Pass the panel and type of action from `00_Profil.md`.
3. Present its report: scores (0–5, steps of 0.1) for Excellence/Impact/Implementation, weighted total %
   (50/30/20), ESR-style strengths & weaknesses per sub-criterion, and a prioritised "Top 5 to fix".
4. Add a disclaimer: this is a simulation for learning; real scores depend on the evaluators and the competition in the panel.
