---
name: msca-start
description: Onboarding for a new MSCA PF applicant with the University of Graz as host – interview, fill in Mein_Antrag/00_Profil.md, check eligibility and create a personal roadmap. Use when the profile is empty or the user says they are starting.
---
# MSCA PF onboarding

1. Read `03_Wissensbasis/01_MSCA_PF_Programme_Essentials.md` and `02_University_of_Graz_Application_Guide.md`.
2. Run `python3 tools/msca_check.py --init` (creates missing drafts) and read `Mein_Antrag/00_Profil.md`.
3. Interview the applicant **in small batches (max. 3–4 questions at a time)**, in their language:
   - Name, research field/panel, working title, EF or GF, planned duration
   - PhD defence & award date; research experience since PhD (FTE; mention possible deductions: parental leave, non-research jobs, sick leave >30 days)
   - Where they lived/worked in the last 36 months before the deadline (months in Austria?)
   - Supervisor at Uni Graz found & confirmed? (If not: msca@uni-graz.at helps with suggestions.)
   - Ideas for secondment / non-academic placement?
   - Previous MSCA PF submission with Uni Graz and its score?
   - Status: F&T Portal account, submission started, workshop, family allowance situation.
4. With consent, write the answers into `00_Profil.md` (only the values; keep keys unchanged). Ask for the current call deadline
   or leave empty if unknown (check the F&T Portal call page).
5. Run `python3 tools/msca_check.py` and explain eligibility results. CRITICAL issues first, gently and precisely; when in
   doubt refer to the REA 8-year self-assessment tool and msca@uni-graz.at / Marie.Curie@ffg.at.
6. Produce a **personal roadmap** (weeks until deadline): mentor meeting → 3–4 page idea outline → CV (section 4) first →
   1.1/1.2 → 1.3/1.4 → 2.x → 3.x → B-2 → proposal check (~early Aug) → PDMS (end Aug) → first submission (~1 week before).
   Offer to save it as `Mein_Antrag/_Roadmap.md`.
7. Explain how the over-the-shoulder mode works (hook on every message; `python3 tools/msca_check.py --watch` for live checks
   while writing in their own editor) and that AI use must be disclosed at the end of Part B-2.
