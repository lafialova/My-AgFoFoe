# MSCA Postdoctoral Fellowships @ Universität Graz – Antrags-Toolkit

Hilfestellungen für **externe Postdocs**, die mit der **Universität Graz als Gastinstitution** einen Antrag für die
**EU-Förderschiene Marie Skłodowska-Curie Actions – Postdoctoral Fellowships (MSCA PF)** stellen.

> Inhalte basieren auf den Unterlagen der **Ausschreibung 2026** (Guide for Applicants, Part-B-Template v5.0,
> RADIANCE-Handbuch, FFG-Unterlagen, MSCA-Informationspaket der Uni Graz). Jahresabhängige Angaben (Deadline, Budgetsätze,
> Template-Version) vor jeder Nutzung mit der aktuellen Ausschreibung abgleichen.

*English quick start for applicants: see [below](#english-quick-start).*

## Aufbau

| Ordner | Inhalt |
|---|---|
| `01_Vorlagen/` | **1. Templates**: offizielles Part-B-Template (.docx/.rtf), DMP-Template, `Arbeitsvorlage_Markdown/` (leere Arbeitsentwürfe je Abschnitt) |
| `02_Hintergrund/` | **2. Hintergrunddokumente**, sortiert: `EU_offiziell/`, `NCP_Handbuecher_und_Leitfaeden/`, `Uni_Graz/`, `Archiv/` (ältere Versionen) |
| `03_Wissensbasis/` | **3. Kompilierte Informationen** (Englisch, für die internationale Zielgruppe): Programm-Essentials, Uni-Graz-Leitfaden (PIC, Kontakte, Fristen, PDMS), Host-Profil-Bausteine, Abschnitts-Checkliste mit Evaluator-Kommentaren, Part A & häufige Fehler, Ethik/Gender/Open Science/Green Charter/KI, alternative Förderungen, Glossar & Quellenzuordnung |
| `04_Assistent/` | Chat-Variante des Assistenten (Projekt-Anweisungen), GitHub-Recherche zu Skills |
| `05_WebApp/` | **MSCA Navigator Graz** – interaktive Web-App (Fahrplan/Countdown, Förderfähigkeits-Check, Budgetrechner, Part-B-Checkliste, Abstract-Zähler, Uni-Graz-Angebote). Eine Datei, läuft offline im Browser. |
| `Mein_Antrag/` | Arbeitsbereich der Antragstellenden: Profil + Entwürfe je Abschnitt |
| `tools/` | `msca_check.py` (Prüfskript, ohne Zusatzpakete), `call_config.json` (Deadline & interne Uni-Graz-Fristen – **jährlich aktualisieren**) |
| `.claude/` + `CLAUDE.md` | Der **„Schulter-Assistent“** für Claude Code: Hooks, Skills (Slash-Commands), Evaluator-Subagent |

## Der Assistent, der über die Schulter schaut

**Variante A – Claude Code (empfohlen):** Repo klonen/forken, im Ordner `claude` starten.
- Beim Sitzungsstart zeigt ein Hook Countdown, Fristen und kritische Punkte.
- **Bei jeder Nachricht** prüft ein Hook (`tools/msca_check.py --hook`), welche Entwürfe sich seit der letzten Nachricht geändert
  haben, und gibt dem Assistenten Befunde mit – er meldet sich dann mit max. 3 priorisierten Hinweisen („👀 Noticed in your latest changes“),
  ohne den Text eigenmächtig umzuschreiben.
- Slash-Commands: `/msca-start` (Onboarding & Förderfähigkeit) · `/msca-check` · `/msca-review 1.2` · `/msca-workplan` ·
  `/msca-host-graz` · `/msca-abstract` · `/msca-evaluator` (Probe-Begutachtung mit Punkten) · `/msca-final-check`.

**Variante B – ohne KI, live beim Schreiben:**
```bash
python3 tools/msca_check.py --watch
```
Prüft bei jedem Speichern in `Mein_Antrag/` (Markdown oder Word-.docx) und schreibt `Mein_Antrag/_Pruefbericht.md`.

**Variante C – Chat (claude.ai-Projekt o. Ä.):** Anleitung und Projekt-Anweisungen in `04_Assistent/Chat_Assistent_Projekt-Anweisungen.md`.

**Was das Prüfskript prüft:** Förderfähigkeit (PhD-Datum, 8-Jahres-Regel, Mobilitätsregel, Dauer, Secondment/NAP-Grenzen,
Resubmission < 80 %), Countdown & Uni-Graz-Fristen (Proposal Check, PDMS, Erst-Einreichung), Pflichtaspekte je Abschnitt
(z. B. Gender-Dimension statt Gender-Balance, Open Science, Two-way Transfer of Knowledge, CDP/DMP/D&E-Plan, Gantt, Risiken),
Kohärenz (Ziele ↔ Arbeitspakete ↔ Deliverables ↔ Monate), Formales (≈ Seitenumfang, „we“, Hyperlinks, Platzhalter,
Lebenslauf-Datumsformat, Impact Factor, Abstract ≤ 2000 Zeichen, KI-Offenlegung). Heuristisch – kein offizielles Prüfinstrument.

## Pflege (für das Forschungsmanagement)
- Jährlich: neue Dokumente in `02_Hintergrund/` ablegen (alte nach `Archiv/`), Zahlen/Fristen in `03_Wissensbasis/` und
  `tools/call_config.json` aktualisieren, Web-App-Werte (`05_WebApp/index.html`: `stops`, `rates`) anpassen.
- Kontaktpersonen in `02_…Application_Guide.md` und der Web-App prüfen.
- Die Wissensbasis ist die einzige Quelle für Assistent, Chat-Variante und Web-App – Änderungen dort zuerst.

## Datenschutz & KI
Anträge sind vertraulich. Der Assistent sendet keine Inhalte an Webseiten; die Nutzung eines KI-Dienstes selbst unterliegt dessen
Datenbedingungen. KI-Nutzung muss **am Ende von Part B-2 offengelegt** werden (Tool, Zweck, Abschnitte, Prüfung).

---
## English quick start

1. **Fork or download** this repository. Your drafts live in `Mein_Antrag/` (start with `00_Profil.md`).
2. Read `03_Wissensbasis/00_INDEX.md` – especially `01_MSCA_PF_Programme_Essentials.md` and `02_University_of_Graz_Application_Guide.md`.
3. Open the web app `05_WebApp/index.html` in your browser for the timetable, eligibility check and budget.
4. Write in the Markdown drafts (or your own Word file in `Mein_Antrag/`) and get feedback:
   - with **Claude Code**: run `claude` in the repo, type `/msca-start` – the assistant then checks your drafts on every message;
   - without AI: `python3 tools/msca_check.py --watch`.
5. For the final proposal, transfer your text into the **official Part B template downloaded from the F&T Portal for your call**.
6. Contacts: msca@uni-graz.at (general), thomas.russold@uni-graz.at (portal, PDMS), Austrian NCP: Marie.Curie@ffg.at.
