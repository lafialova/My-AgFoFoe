---
name: msca-check
description: Run the MSCA PF proposal checker on Mein_Antrag/ and explain the findings in priority order with concrete next steps.
---
# Run and explain the checker

1. Run `python3 tools/msca_check.py` (optionally `--section <x>` if the user named one).
2. Summarise: deadline countdown & overdue Uni Graz milestones; CRITICAL findings; then the 3–5 most valuable IMPORTANT points;
   then tips briefly. Group by section.
3. For each point give *why it matters to evaluators* (cite `03_Wissensbasis/04_Section_by_Section_Checklist.md`) and *one concrete next step*.
4. Remind: the checker is keyword-based – a finding is a prompt to look. Where you read the text and the point is actually covered, say so.
5. Offer `/msca-review <section>` for the weakest section.
