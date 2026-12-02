# GitHub-Recherche: Skills & Ressourcen (Stand 02/12/2026)

Suche über die GitHub-API nach gut bewerteten (Sterne) Repositories zu Claude-Skills, wissenschaftlichem Schreiben und
Förderanträgen. **Nichts davon wurde in dieses Repo kopiert** – fremde Skills führen Code/Anweisungen aus und sollten vor der
Nutzung gelesen und lizenzrechtlich geprüft werden (Supply-Chain-Risiko). Sternzahlen zum Zeitpunkt der Suche.

## Sammlungen (Einstieg, um passende Skills zu finden)
| Repo | ★ | Lizenz | Nutzen für uns |
|---|---|---|---|
| ComposioHQ/awesome-claude-skills | ~80.8k | – | Kuratierte Liste von Claude-Skills (u. a. Dokument-, Schreib-, Recherche-Skills) |
| hesreallyhim/awesome-claude-code | ~59.2k | – | Kuratierte Claude-Code-Ressourcen: Hooks, Slash-Commands, CLAUDE.md-Beispiele |
| VoltAgent/awesome-agent-skills | ~37.7k | – | 1000+ Agent-Skills, Claude-Code-kompatibel |
| travisvn/awesome-claude-skills | ~16k | – | Weitere kuratierte Liste |
| anthropics/claude-plugins-official | ~49k | Apache-2.0 | Offizielles, von Anthropic gepflegtes Plugin-Verzeichnis |

## Inhaltlich passend (Wissenschaft / Schreiben / Anträge)
| Repo | ★ | Lizenz | Einschätzung |
|---|---|---|---|
| K-Dense-AI/scientific-agent-skills | ~59.3k | MIT | Große Wissenschafts-Skill-Bibliothek (Literatur, Datenanalyse, Schreiben) – nützlich für Stand der Forschung (1.1) |
| AIScientists-Dev/academic-humanizer | ~7k | (nicht abrufbar) | Entfernt typische KI-Schreibmuster aus Papers/Grant-Proposals – relevant, da Evaluator:innen generischen KI-Text abwerten. Ersetzt nicht die Offenlegungspflicht! |
| zLanqing/codex-claude-academic-skills | ~6.5k | MIT | Literatur lesen, Paper schreiben, wissenschaftliches Rechnen |
| K-Dense-AI/claude-scientific-writer | ~2.6k | MIT | Allgemeiner wissenschaftlicher Schreib-Agent |
| Haojae/scipilot-figure-skill | ~3k | MIT | Publikationsreife Abbildungen – z. B. Konzeptgrafik/Gantt für Teil B-1 |
| delibae/claude-prism | ~1.9k | MIT | Offline-Schreibumgebung (LaTeX + Python) |
| dvdsosa/scientific-writing-skills | 52 | MIT | Sechs Skills nach Stanfords „Writing in the Sciences“ – klare Sätze, Absatzstruktur |
| logological/heria | 18 | – | LaTeX-Klasse für Horizon-Europe-Anträge (RIA/IA; für MSCA anpassbar) |
| stamate/grant-writer-skills, pkahlem/eu-grant-writer | 1–2 | – | EU-Antrags-Skills, kaum verbreitet – nur als Ideenquelle |

## Was davon wir übernommen haben (als Konzept, nicht als Code)
- **Hooks als „Blick über die Schulter“** (Muster aus awesome-claude-code): `SessionStart` + `UserPromptSubmit` rufen
  `tools/msca_check.py` auf.
- **Skills pro Arbeitsschritt** (Muster aus den Skill-Sammlungen): `.claude/skills/msca-*`.
- **Unabhängiger Reviewer-Subagent** (verbreitetes „critic/evaluator“-Muster): `.claude/agents/msca-evaluator.md`.

## Empfehlung
Für Antragstellende optional: ein Schreibstil-Skill (z. B. `dvdsosa/scientific-writing-skills`) und ein Abbildungs-Skill.
Vor Installation: SKILL.md und Skripte lesen, Lizenz prüfen, keine Skills mit Netzwerkzugriff auf vertrauliche Entwürfe loslassen.
