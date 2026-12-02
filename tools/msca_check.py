#!/usr/bin/env python3
"""
MSCA PF proposal checker for applicants hosted by the University of Graz.

Reads the working drafts in `Mein_Antrag/` (Markdown or .docx) plus the profile
`Mein_Antrag/00_Profil.md` and checks eligibility, deadlines, required aspects per
section (based on the Part B template and evaluator feedback), cross-section
coherence (objectives, work packages, deliverables, months) and formal/style issues.

No third-party packages required (Python >= 3.8).

Usage:
  python3 tools/msca_check.py                 full report (also written to Mein_Antrag/_Pruefbericht.md)
  python3 tools/msca_check.py --section 1.2   report for one section only
  python3 tools/msca_check.py --hook          short context for the assistant (used by Claude Code hooks)
  python3 tools/msca_check.py --session-start status overview at the start of a session
  python3 tools/msca_check.py --watch         re-check automatically every time you save a draft
  python3 tools/msca_check.py --init          copy blank templates into Mein_Antrag/ (does not overwrite)

This is a heuristic helper, NOT an official eligibility or evaluation tool.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAFT_DIR = ROOT / "Mein_Antrag"
TEMPLATE_DIR = ROOT / "01_Vorlagen" / "Arbeitsvorlage_Markdown"
CONFIG_FILE = ROOT / "tools" / "call_config.json"
STATE_FILE = DRAFT_DIR / ".msca_state.json"
REPORT_FILE = DRAFT_DIR / "_Pruefbericht.md"

CRIT, WARN, TIP = "CRITICAL", "IMPORTANT", "TIP"
LEVEL_ORDER = {CRIT: 0, WARN: 1, TIP: 2}

B1_SECTIONS = ["1.1", "1.2", "1.3", "1.4", "2.1", "2.2", "2.3", "3.1", "3.2"]
B2_SECTIONS = ["4", "5", "6", "7", "8", "AI"]
SECTION_NAMES = {
    "title": "Title", "acronym": "Acronym", "abstract": "Abstract", "keywords": "Panel and keywords",
    "1.1": "1.1 Objectives & state of the art", "1.2": "1.2 Methodology",
    "1.3": "1.3 Supervision, training, transfer of knowledge", "1.4": "1.4 Researcher's experience",
    "2.1": "2.1 Career perspectives", "2.2": "2.2 Dissemination, exploitation, communication",
    "2.3": "2.3 Scientific/societal/economic impact", "3.1": "3.1 Work plan & risks",
    "3.2": "3.2 Host & hosting arrangements", "4": "4 CV", "5": "5 Capacity of organisations",
    "6": "6 Ethics", "7": "7 Security", "8": "8 Green Charter", "9": "9 Letter of commitment (GF)",
    "AI": "Statement on use of generative AI",
}
WORDS_PER_PAGE = 550  # rough estimate for 11 pt Times New Roman incl. some headings


# --------------------------------------------------------------------------- helpers
class Finding:
    def __init__(self, level: str, section: str, text: str, kb: str = ""):
        self.level, self.section, self.text, self.kb = level, section, text, kb

    def fmt(self) -> str:
        sec = SECTION_NAMES.get(self.section, self.section)
        ref = f"  → see {self.kb}" if self.kb else ""
        return f"[{self.level}] ({sec}) {self.text}{ref}"


def load_config() -> dict:
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def parse_date(value: str):
    value = (value or "").strip()
    for fmt in ("%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def to_float(value: str):
    m = re.search(r"-?\d+(?:[.,]\d+)?", value or "")
    return float(m.group(0).replace(",", ".")) if m else None


def yes(value: str) -> bool:
    return (value or "").strip().lower().startswith(("y", "j", "true"))


def strip_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def words(text: str) -> int:
    return len(re.findall(r"[A-Za-zÀ-ÿ0-9][\w'’\-]*", text))


def docx_text(path: Path) -> str:
    """Extract paragraphs from a .docx without third-party libraries."""
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf8", "ignore")
    paras = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        t = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p, flags=re.S))
        t = (t.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
              .replace("&quot;", '"').replace("&apos;", "'"))
        paras.append(t)
    return "\n".join(paras)


# --------------------------------------------------------------------------- loading
def draft_files():
    if not DRAFT_DIR.exists():
        return []
    files = [p for p in sorted(DRAFT_DIR.iterdir())
             if p.suffix.lower() in (".md", ".docx", ".txt")
             and not p.name.startswith(("_", ".", "~$"))]
    return files


def read_file(p: Path) -> str:
    if p.suffix.lower() == ".docx":
        try:
            return docx_text(p)
        except Exception:
            return ""
    return p.read_text(encoding="utf-8", errors="ignore")


def parse_profile() -> dict:
    prof = {}
    p = DRAFT_DIR / "00_Profil.md"
    if not p.exists():
        return prof
    for line in strip_comments(p.read_text(encoding="utf-8")).splitlines():
        m = re.match(r"^\s*([^#|][^:]{1,90}):\s*(.*)$", line)
        if m:
            key = re.sub(r"\s*\(.*?\)\s*", " ", m.group(1)).strip().lower()
            prof[key] = m.group(2).strip()
    return prof


def P(prof: dict, startswith: str) -> str:
    for k, v in prof.items():
        if k.startswith(startswith.lower()):
            return v
    return ""


HEADING_PATTERNS = [
    ("title", r"^title\b"), ("acronym", r"^acronym\b"), ("abstract", r"^abstract\b"),
    ("keywords", r"^(panel and )?keywords\b"),
    ("1.1", r"^1\.1\b"), ("1.2", r"^1\.2\b"), ("1.3", r"^1\.3\b"), ("1.4", r"^1\.4\b"),
    ("2.1", r"^2\.1\b"), ("2.2", r"^2\.2\b"), ("2.3", r"^2\.3\b"),
    ("3.1", r"^3\.1\b"), ("3.2", r"^3\.2\b"),
    ("4", r"^4\.?\s+cv\b"), ("5", r"^5\.?\s+capacity\b"), ("6", r"^6\.?\s+additional ethics"),
    ("7", r"^7\.?\s+additional information on security"), ("8", r"^8\.?\s+environmental"),
    ("9", r"^9\.?\s+(required|letter)"), ("AI", r"^(statement on )?(the )?use of (generative )?ai\b"),
]
STOP_HEADINGS = [r"^1\.?\s+excellence\b", r"^2\.?\s+impact\b", r"^3\.?\s+quality and efficiency",
                 r"^part b-?\s?[12]\b", r"^applicant profile", r"^part a\b"]


def split_sections(files) -> dict:
    """Return {section_key: text} by scanning headings (Markdown '#' or plain numbered lines in docx)."""
    sections: dict = {}
    current = None
    for f in files:
        if f.name == "00_Profil.md":
            continue
        text = strip_comments(read_file(f))
        for raw in text.splitlines():
            line = raw.strip()
            is_md_heading = line.startswith("#")
            head = line.lstrip("#").strip().strip("*").strip()
            hl = head.lower()
            matched = None
            if is_md_heading or (f.suffix.lower() == ".docx" and len(head) < 260):
                for key, pat in HEADING_PATTERNS:
                    if re.match(pat, hl):
                        matched = key
                        break
                if not matched and is_md_heading and any(re.match(s, hl) for s in STOP_HEADINGS):
                    current = None
                    continue
            if matched:
                current = matched
                sections.setdefault(current, "")
                continue
            if current:
                sections[current] = sections.get(current, "") + raw + "\n"
    return sections


def content_only(text: str) -> str:
    """Remove empty table skeleton rows and template placeholders so they don't count as content."""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if re.fullmatch(r"\|?[\s|:\-]*\|?", s):
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            filled = [c for c in cells if c and not re.fullmatch(r"(M\d*[–-]?M?\d*|D\d\.\d|MS\d|WP\d|Y|N|AT|[–-])", c)]
            if len(filled) <= 1 and not any(len(c) > 25 for c in cells):
                continue
        if re.match(r"^\s*(\d+\.|-)\s*$", s) or re.search(r"dd/mm/yyyy\s*[–-]\s*dd/mm/yyyy: Position", s):
            continue
        out.append(line)
    return "\n".join(out)


# --------------------------------------------------------------------------- checks
def check_eligibility(prof, cfg, out):
    kb = "03_Wissensbasis/01_MSCA_PF_Programme_Essentials.md §3"
    deadline = parse_date(P(prof, "call deadline")) or parse_date(cfg.get("deadline", ""))
    typ = P(prof, "type of action").upper()
    if typ not in ("EF", "GF"):
        out.append(Finding(WARN, "profile", "Type of action (EF/GF) not set in 00_Profil.md – choosing the wrong type in the portal is a frequent fatal mistake.", kb))
    phd = parse_date(P(prof, "phd award"))
    if not phd:
        out.append(Finding(WARN, "profile", "PhD award/defence date missing in 00_Profil.md (needed for eligibility and CV consistency).", kb))
    elif deadline and phd > deadline:
        out.append(Finding(CRIT, "profile", f"PhD date {phd:%d/%m/%Y} is after the call deadline {deadline:%d/%m/%Y} → ineligible (defence must be successful and unconditional before the deadline).", kb))
    fte = to_float(P(prof, "research experience"))
    if fte is not None and fte > 8:
        out.append(Finding(CRIT, "profile", f"Research experience {fte} FTE years > 8 → ineligible unless deductions apply (parental leave, non-research time, sick leave >30 days, …). Use the REA 8-year self-assessment tool.", kb))
    elif fte is not None and fte > 7:
        out.append(Finding(TIP, "profile", f"Research experience {fte} FTE years is close to the 8-year limit – double-check with the REA self-assessment tool.", kb))
    at = to_float(P(prof, "months resided"))
    if at is not None and at > 12 and typ != "GF":
        out.append(Finding(CRIT, "profile", f"{at:g} months in Austria in the 36 months before the deadline (> 12) → mobility rule violated for an EF with Uni Graz (exemptions: national service, refugee procedure, short stays).", kb))
    resub = P(prof, "previous msca")
    score = to_float(resub)
    if yes(resub) and score is not None and score < 80:
        out.append(Finding(CRIT, "profile", f"Previous submission with the same host scored {score:g} % (< 80 %) → may not be resubmitted to the following call.", kb))
    dur = to_float(P(prof, "duration standard"))
    if dur is not None and typ == "EF" and not (12 <= dur <= 24):
        out.append(Finding(CRIT, "profile", f"EF standard duration {dur:g} months – must be 12–24 months.", kb))
    sec = to_float(P(prof, "secondment months")) or 0
    if dur and sec > dur / 2:
        out.append(Finding(CRIT, "profile", f"Secondment {sec:g} months exceeds half of the standard duration ({dur/2:g}).", kb))
    nap = to_float(P(prof, "non-academic placement months")) or 0
    if nap > 6:
        out.append(Finding(CRIT, "profile", f"Non-academic placement {nap:g} months > 6.", kb))
    if nap > 0:
        out.append(Finding(TIP, "profile", "NAP planned: encode the NAP host as associated partner in Part A and add the NAP months as a separate budget line; NAP host must be non-academic and in an EU MS/AC; no letter of commitment.", kb))
    if sec > 0:
        out.append(Finding(TIP, "profile", "Secondment planned: do NOT encode the secondment host in Part A; list it in Tables 5.1/5.2 (½ page) and in the Gantt chart; no letter of commitment.", kb))
    if not yes(P(prof, "supervisor confirmed")):
        out.append(Finding(WARN, "profile", "Supervisor at the University of Graz not yet confirmed – this is a prerequisite (contact msca@uni-graz.at for mentor suggestions).", "03_Wissensbasis/02_University_of_Graz_Application_Guide.md"))


def check_timeline(prof, cfg, out, today):
    kb = "03_Wissensbasis/02_University_of_Graz_Application_Guide.md §3"
    deadline = parse_date(P(prof, "call deadline")) or parse_date(cfg.get("deadline", ""))
    lines = []
    if not deadline:
        out.append(Finding(TIP, "profile", "No call deadline set. Enter it in 00_Profil.md (or tools/call_config.json) to get a countdown and Uni Graz internal milestones.", kb))
        return lines, None
    days = (deadline - today).days
    lines.append(f"Call deadline: {deadline:%d/%m/%Y} 17:00 Brussels time → {days} days left")
    for ms in cfg.get("internal_milestones", []):
        d = deadline - dt.timedelta(days=ms["days_before_deadline"])
        done = yes(P(prof, ms.get("profile_key", "zzz"))) if ms.get("profile_key") else False
        status = "done" if done else ("OVERDUE" if d < today else f"in {(d - today).days} days")
        lines.append(f"  ~{d:%d/%m/%Y}  {ms['label']}  [{status}]")
        if not done and d < today and days >= 0:
            out.append(Finding(WARN, "profile", f"Milestone probably passed: {ms['label']} (≈{d:%d/%m/%Y}). Check with msca@uni-graz.at.", kb))
    if days < 0:
        out.append(Finding(TIP, "profile", "The deadline in your profile/config has passed – update it for the next call (check the F&T Portal call page).", kb))
    elif days <= 7 and not yes(P(prof, "first complete submission")):
        out.append(Finding(CRIT, "profile", "Less than a week to the deadline and no complete submission yet – submit a full version now (you can resubmit until the deadline).", kb))
    return lines, days


def need(sec_text, out, section, patterns, message, level=WARN, kb=""):
    if not any(re.search(p, sec_text, flags=re.I) for p in patterns):
        out.append(Finding(level, section, message, kb))


def check_sections(sections, prof, out):
    kb = "03_Wissensbasis/04_Section_by_Section_Checklist.md"
    filled = {k: content_only(v) for k, v in sections.items()}
    for key in B1_SECTIONS + ["4", "5", "8"]:
        if words(filled.get(key, "")) < 15:
            out.append(Finding(WARN if key in B1_SECTIONS else TIP, key, "Section is still empty or very short.", kb))

    t = filled
    if words(t.get("1.1", "")) >= 15:
        need(t["1.1"], out, "1.1", [r"\bO\d\b", r"objective\s*\d", r"RO\d"], "Number your research objectives (O1, O2 …) and link each to a work package – evaluators look for measurable, verifiable objectives.", TIP, kb)
        need(t["1.1"], out, "1.1", [r"state[- ]of[- ]the[- ]art", r"beyond", r"novel", r"gap"], "Make explicit how the project goes beyond the state of the art (required aspect).", WARN, kb)
    if words(t.get("1.2", "")) >= 15:
        need(t["1.2"], out, "1.2", [r"interdisciplin", r"multidisciplin", r"transdisciplin"], "Interdisciplinarity is not addressed – describe it or justify why it is not needed (required).", WARN, kb)
        need(t["1.2"], out, "1.2", [r"\bgender", r"\bsex\b", r"sex/gender"], "Gender dimension (in the research CONTENT) is not addressed – describe it or give a field-specific justification (required).", WARN, "03_Wissensbasis/06_Ethics_Gender_OpenScience_Green_AI.md")
        need(t["1.2"], out, "1.2", [r"divers", r"intersection"], "Other diversity aspects are not mentioned (required together with gender).", TIP, kb)
        need(t["1.2"], out, "1.2", [r"open science", r"open access", r"pre-?print", r"pre-?registr", r"\bFAIR\b", r"repositor"], "Open science practices are not addressed – integrate them in the methodology or justify (required).", WARN, kb)
        need(t["1.2"], out, "1.2", [r"\bFAIR\b", r"data management plan", r"\bDMP\b"], "Mention FAIR data management and the Data Management Plan (deliverable by M6).", TIP, kb)
        if re.search(r"gender (balance|equality|parity)", t["1.2"], re.I) and not re.search(r"(sex|gender)[- ](analysis|differences|sensitive|dimension)", t["1.2"], re.I):
            out.append(Finding(WARN, "1.2", "You mention gender balance/equality – but 1.2 asks for the gender DIMENSION of the research content, not team balance.", kb))
        need(t["1.2"], out, "1.2", [r"challeng", r"risk", r"limitation", r"alternative"], "Name methodological challenges and how you will overcome them (required).", TIP, kb)
    if words(t.get("1.3", "")) >= 15:
        need(t["1.3"], out, "1.3", [r"supervis", r"mentor"], "Describe the supervisor: expertise on the topic, track record, international collaborations, PhD/postdoc supervision experience.", WARN, kb)
        need(t["1.3"], out, "1.3", [r"international", r"collaborat", r"network"], "Supervisor's main international collaborations / network are not mentioned (explicitly requested).", TIP, kb)
        need(t["1.3"], out, "1.3", [r"two-way", r"transfer of knowledge", r"knowledge transfer", r"\bToK\b"], "Two-way transfer of knowledge (host → you AND you → host) is not addressed (required for EF).", WARN, kb)
        need(t["1.3"], out, "1.3", [r"training"], "Planned training activities (scientific, management, transferable skills) are missing.", WARN, kb)
        need(t["1.3"], out, "1.3", [r"career development plan", r"\bCDP\b"], "Mention the Career Development Plan set up jointly with the supervisor (mandatory deliverable by M6).", TIP, kb)
        need(t["1.3"], out, "1.3", [r"RCC", r"Research Careers Campus", r"PostDoc Office", r"Welcome Cent", r"Seventh Faculty", r"7th Faculty", r"Library", r"UNISTART", r"Writing Cent", r"Methods Competence"], "No concrete University of Graz training offer named – generic training plans are a typical weakness.", TIP, "03_Wissensbasis/03_University_of_Graz_Host_Profile.md")
        sec = to_float(P(prof, "secondment months")) or 0
        nap = to_float(P(prof, "non-academic placement months")) or 0
        if sec > 0:
            need(t["1.3"], out, "1.3", [r"secondment"], "Secondment planned in profile but its rationale/added value is not described in 1.3.", WARN, kb)
        if nap > 0:
            need(t["1.3"], out, "1.3", [r"placement"], "Non-academic placement planned in profile but its rationale/added value is not described in 1.3.", WARN, kb)
    if words(t.get("2.1", "")) >= 15:
        need(t["2.1"], out, "2.1", [r"next step", r"after the fellowship", r"position", r"ERC", r"ESPRIT", r"ASTRA", r"professor", r"independen", r"habilitation"], "State a concrete next career step after the fellowship and how the new skills lead there.", WARN, kb)
        need(t["2.1"], out, "2.1", [r"outside academia", r"non-academic", r"industry", r"policy", r"beyond academia"], "Career perspectives outside academia are not mentioned (inside AND/OR outside academia).", TIP, kb)
        need(t["2.1"], out, "2.1", [r"teach", r"supervis", r"mentor"], "Teaching/supervision opportunities are a frequent gap in evaluator comments.", TIP, kb)
    if words(t.get("2.2", "")) >= 15:
        for pat, label in [(r"dissemina", "dissemination"), (r"communicat", "communication"), (r"exploit", "exploitation")]:
            need(t["2.2"], out, "2.2", [pat], f"No {label} measures described (required part of the plan).", WARN, kb)
        need(t["2.2"], out, "2.2", [r"target (group|audience)", r"audience", r"stakeholder", r"policy ?makers", r"general public"], "Name target groups and the main messages/channels for each.", WARN, kb)
        need(t["2.2"], out, "2.2", [r"intellectual property", r"\bIPR?\b", r"patent", r"copyright", r"licen"], "IP strategy not addressed – discuss it or state briefly why not relevant.", TIP, kb)
        need(t["2.2"], out, "2.2", [r"\d"], "No numbers at all (how many papers, talks, events, when?) – evaluators ask for specific, quantified measures.", TIP, kb)
    if words(t.get("2.3", "")) >= 15:
        for pat, label in [(r"scientif", "scientific"), (r"societ", "societal"), (r"econom|technolog", "economic/technological")]:
            need(t["2.3"], out, "2.3", [pat], f"{label.capitalize()} impact not explicitly addressed (only include where your contribution is significant and direct).", TIP, kb)
        need(t["2.3"], out, "2.3", [r"\d"], "No quantified estimates – provide credible numbers for magnitude/importance where possible.", WARN, kb)
    if words(t.get("3.1", "")) >= 15 or "3.1" in sections:
        s = sections.get("3.1", "")
        need(s, out, "3.1", [r"gantt"], "Gantt chart not mentioned/included (mandatory, counts toward 10 pages, months not dates).", WARN, kb)
        need(t.get("3.1", ""), out, "3.1", [r"risk"], "Risk assessment missing (research and administrative risks with mitigation).", WARN, kb)
        if not re.search(r"\|\s*[^|\s][^|]*\|\s*WP\d", content_only(s)) and not re.search(r"mitigat|contingen|plan b", s, re.I):
            out.append(Finding(TIP, "3.1", "Risk table seems empty – include likelihood, severity and mitigation per risk.", kb))
        for pat, label in [(r"career development plan", "Career Development Plan"), (r"data management plan", "Data Management Plan"),
                           (r"dissemination.{0,40}plan|plan for (the )?dissemination", "Dissemination & Exploitation plan")]:
            need(s, out, "3.1", [pat], f"Mandatory deliverable '{label}' not found in the work plan.", WARN, kb)
        months_in_dates = re.findall(r"\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+20\d\d\b", s, re.I)
        if months_in_dates:
            out.append(Finding(WARN, "3.1", "Calendar dates found in the work plan – use project months (M1, M2 …) only.", kb))
    if words(t.get("3.2", "")) >= 15:
        need(t["3.2"], out, "3.2", [r"integrat", r"group meeting", r"team"], "Describe integration into the team (desk/lab, group meetings, supervisor meetings).", WARN, kb)
        need(t["3.2"], out, "3.2", [r"infrastructure", r"facilit", r"equipment", r"laborator", r"archive", r"computing", r"librar"], "Name the concrete infrastructure/facilities relevant to your project.", WARN, kb)
        need(t["3.2"], out, "3.2", [r"Welcome Cent", r"support service", r"Dual Career", r"Family Service", r"Research Management", r"administrat"], "Name support services (Welcome Center, Research Management, Dual Career, Family Service …).", TIP, "03_Wissensbasis/03_University_of_Graz_Host_Profile.md")
    if words(t.get("4", "")) >= 15:
        cv = t["4"]
        if re.search(r"impact factor|\bIF\s*[=:]|\bJIF\b", cv, re.I):
            out.append(Finding(WARN, "4", "Journal Impact Factor mentioned – the template asks for a short qualitative significance statement instead.", kb))
        bad = re.findall(r"\b(?:0?[1-9]|1[0-2])/(?:19|20)\d\d\b(?!/)", cv)
        bad = [b for b in bad if not re.search(r"\d{1,2}/" + re.escape(b), cv)]
        year_ranges = re.findall(r"\b(?:19|20)\d\d\s*[–-]\s*(?:(?:19|20)\d\d|present|today|now)\b", cv, re.I)
        if bad or year_ranges:
            ex = (bad + year_ranges)[:3]
            out.append(Finding(WARN, "4", f"Use full dates dd/mm/yyyy for experience and education (found e.g. {', '.join(ex)}).", kb))
        need(cv, out, "4", [r"ph\.?\s?d", r"doctor"], "PhD (award or defence date) not found in CV.", WARN, kb)
    if "5" in t and words(t.get("5", "")) >= 15:
        need(sections.get("5", ""), out, "5", [r"999873188"], "PIC of the University of Graz (999873188) not in Table 5.1.", TIP, kb)
        w = words(t["5"])
        if w > 900:
            out.append(Finding(WARN, "5", f"Section 5 has ~{w} words – Table 5.2 is max. 1 page for Uni Graz and ½ page per partner; excess is disregarded.", kb))
    if words(t.get("8", "")) >= 15:
        if words(t["8"]) > 330:
            out.append(Finding(WARN, "8", f"Green Charter section ~{words(t['8'])} words – limit is ½ page.", kb))
    if yes(P(prof, "ai tools used")) and words(t.get("AI", "")) < 15:
        out.append(Finding(WARN, "AI", "You use AI tools (incl. this assistant) – add the AI-use statement at the end of Part B-2: tool/version, purpose, sections, validation.", "03_Wissensbasis/06_Ethics_Gender_OpenScience_Green_AI.md"))
    typ = P(prof, "type of action").upper()
    if typ == "GF" and words(t.get("9", "")) < 5:
        out.append(Finding(CRIT, "9", "Global Fellowship: the letter of commitment of the outgoing host is mandatory – missing letter = inadmissible.", kb))


def check_part_a(sections, out):
    kb = "03_Wissensbasis/05_Part_A_Formalities_and_Common_Mistakes.md"
    title = content_only(sections.get("title", "")).strip()
    if title and len(title) > 200:
        out.append(Finding(CRIT, "title", f"Title has {len(title)} characters (max. 200).", kb))
    abstract = content_only(sections.get("abstract", "")).strip()
    abstract = re.sub(r"\s+", " ", abstract)
    if abstract:
        n = len(abstract)
        if n > 2000:
            out.append(Finding(CRIT, "abstract", f"Abstract has ~{n} characters incl. spaces (max. 2,000).", kb))
        elif n < 1200:
            out.append(Finding(TIP, "abstract", f"Abstract has only ~{n} characters – you may use up to 2,000 to sell the project.", kb))
    else:
        out.append(Finding(TIP, "abstract", "Abstract not yet drafted.", kb))
    kw = content_only(sections.get("keywords", ""))
    n_kw = len(re.findall(r"^\s*\d\.\s*\S", kw, flags=re.M))
    if 0 < n_kw < 3:
        out.append(Finding(WARN, "keywords", f"Only {n_kw} keywords – select 3–5 (first two from your panel).", kb))


def check_coherence(sections, prof, out):
    kb = "03_Wissensbasis/04_Section_by_Section_Checklist.md (3.1 Coherence)"
    b1 = {k: sections.get(k, "") for k in B1_SECTIONS}
    wp_31 = set(re.findall(r"\bWP\s?(\d+)\b", b1["3.1"]))
    wp_rest = set()
    for k in ["1.1", "1.2", "1.3", "2.2"]:
        wp_rest |= set(re.findall(r"\bWP\s?(\d+)\b", b1[k]))
    for w in sorted(wp_rest - wp_31, key=int):
        out.append(Finding(WARN, "3.1", f"WP{w} is mentioned in sections 1/2 but not defined in the work plan (3.1).", kb))
    sci_text = b1["1.1"] + b1["1.2"]
    if wp_31 and words(content_only(sci_text)) > 150:
        missing = [w for w in sorted(wp_31, key=int) if not re.search(rf"\bWP\s?{w}\b", sci_text)]
        if missing and len(missing) < len(wp_31):
            out.append(Finding(TIP, "1.2", "Work packages " + ", ".join("WP" + m for m in missing) + " are defined in 3.1 but never referenced in 1.1/1.2 – fine for management/training WPs, otherwise link objectives ↔ WPs.", kb))
    objs = set(re.findall(r"\bO(\d)\b", b1["1.1"]))
    if objs:
        later = b1["1.2"] + b1["3.1"]
        miss = [o for o in sorted(objs) if not re.search(rf"\bO{o}\b", later)]
        if miss:
            out.append(Finding(TIP, "3.1", "Objective(s) " + ", ".join("O" + m for m in miss) + " defined in 1.1 are not picked up in 1.2/3.1.", kb))
    for d_wp in set(re.findall(r"\bD(\d+)\.\d+\b", content_only(b1["3.1"]))):
        if wp_31 and d_wp not in wp_31:
            out.append(Finding(WARN, "3.1", f"Deliverable numbering D{d_wp}.x refers to WP{d_wp}, which does not exist.", kb))
    dur = to_float(P(prof, "duration standard")) or 0
    nap = to_float(P(prof, "non-academic placement months")) or 0
    if dur:
        allm = [int(m) for m in re.findall(r"\bM(\d{1,2})\b", content_only(b1["3.1"]))]
        over = sorted({m for m in allm if m > dur + nap})
        if over:
            out.append(Finding(WARN, "3.1", f"Month(s) {', '.join('M'+str(m) for m in over)} exceed the project duration ({dur + nap:g} months incl. NAP).", kb))
    # terminology drift: event types
    ev = {}
    for k in ["1.3", "2.2", "3.1"]:
        for term in ("workshop", "conference", "summer school", "symposium", "webinar"):
            if re.search(term, b1[k], re.I):
                ev.setdefault(term, []).append(k)
    if "workshop" in ev and "conference" in ev and set(ev["workshop"]) != set(ev["conference"]):
        out.append(Finding(TIP, "3.1", "Both 'workshop' and 'conference' are used in different sections – make sure the same activity has the same name in 1.3, 2.2 and 3.1.", kb))


def check_style(sections, out):
    kb = "03_Wissensbasis/04_Section_by_Section_Checklist.md (General rules)"
    b1_text = "\n".join(content_only(sections.get(k, "")) for k in B1_SECTIONS)
    w = words(b1_text)
    pages = w / WORDS_PER_PAGE
    if w > 5200:
        out.append(Finding(WARN, "B1", f"Part B-1 has ~{w} words (≈{pages:.1f} pages of plain text). With Gantt chart, tables and figures you will likely exceed 10 pages – page 11+ is cut off.", kb))
    we = re.findall(r"\b(?:[Ww]e|[Oo]ur|[Oo]urs|[Oo]urselves)\b", b1_text)
    if len(we) >= 3:
        out.append(Finding(TIP, "B1", f"'we/our' used {len(we)}× – it is an individual fellowship: use 'I' or 'the researcher' consistently.", kb))
    links = re.findall(r"https?://\S+|www\.\S+", b1_text)
    if links:
        out.append(Finding(WARN, "B1", f"{len(links)} hyperlink(s) in Part B-1 – evaluators ignore links; put essential information into the text.", kb))
    all_text = "\n".join(sections.values())
    for pat, msg in [(r"Insert here text", "Template placeholder 'Insert here text' still present."),
                     (r"At a minimum, address", "Template instruction text still present – delete all instructions."),
                     (r"\[TODO\]|\bTBD\b|\bXXX+\b", "Open TODO/TBD/XXX markers in the text.")]:
        if re.search(pat, all_text):
            out.append(Finding(TIP, "B1", msg, kb))
    return w, pages


# --------------------------------------------------------------------------- state / output
def file_fingerprints(files):
    fp = {}
    for f in files:
        try:
            txt = strip_comments(read_file(f))
            fp[f.name] = {"hash": hashlib.sha1(txt.encode()).hexdigest(), "words": words(content_only(txt))}
        except Exception:
            pass
    return fp


def diff_state(fp):
    try:
        old = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        old = {}
    changes = []
    for name, v in fp.items():
        o = old.get(name)
        if not o:
            if v["words"]:
                changes.append(f"{name}: new ({v['words']} words)")
        elif o["hash"] != v["hash"]:
            d = v["words"] - o.get("words", 0)
            changes.append(f"{name}: changed ({'+' if d >= 0 else ''}{d} words, now {v['words']})")
    return changes


def save_state(fp):
    try:
        STATE_FILE.write_text(json.dumps(fp, indent=1), encoding="utf-8")
    except Exception:
        pass


def run_checks(today=None):
    today = today or dt.date.today()
    cfg = load_config()
    prof = parse_profile()
    files = draft_files()
    sections = split_sections(files)
    out: list = []
    check_eligibility(prof, cfg, out)
    timeline, days = check_timeline(prof, cfg, out, today)
    check_part_a(sections, out)
    check_sections(sections, prof, out)
    check_coherence(sections, prof, out)
    b1_words, b1_pages = check_style(sections, out)
    out.sort(key=lambda f: (LEVEL_ORDER[f.level], f.section))
    progress = {k: words(content_only(sections.get(k, ""))) for k in ["abstract"] + B1_SECTIONS + B2_SECTIONS}
    return dict(cfg=cfg, prof=prof, files=files, sections=sections, findings=out, timeline=timeline,
                days=days, b1_words=b1_words, b1_pages=b1_pages, progress=progress)


def progress_table(r) -> str:
    rows = ["| Section | Words |", "|---|---|"]
    for k, w in r["progress"].items():
        mark = "✅" if w >= 150 or (k in ("6", "7", "AI") and w >= 15) else ("✏️" if w >= 15 else "⬜")
        rows.append(f"| {mark} {SECTION_NAMES.get(k, k)} | {w} |")
    return "\n".join(rows)


def full_report(r, only_section=None) -> str:
    today = dt.date.today()
    L = [f"# MSCA PF Proposal Check – {today:%d/%m/%Y}",
         "_Heuristic check by tools/msca_check.py – not an official eligibility or evaluation tool._", ""]
    acr = P(r["prof"], "acronym") or "(no acronym yet)"
    L.append(f"**Proposal:** {acr} · **Type:** {P(r['prof'], 'type of action') or '?'} · **Panel:** {P(r['prof'], 'scientific panel') or '?'}")
    L.append("")
    if r["timeline"]:
        L += ["## Timeline", "```", *r["timeline"], "```", ""]
    L += ["## Part B-1 length",
          f"~{r['b1_words']} words ≈ {r['b1_pages']:.1f} pages of plain text (limit: 10 pages incl. figures, tables, Gantt, references).", ""]
    L += ["## Progress", progress_table(r), ""]
    fs = [f for f in r["findings"] if not only_section or f.section == only_section]
    L.append(f"## Findings ({sum(f.level == CRIT for f in fs)} critical · {sum(f.level == WARN for f in fs)} important · {sum(f.level == TIP for f in fs)} tips)")
    for f in fs:
        L.append("- " + f.fmt())
    if not fs:
        L.append("- No findings.")
    L += ["", "Next: ask the assistant `/msca-review <section>` for a content review or `/msca-evaluator` for a mock evaluation."]
    return "\n".join(L)


def hook_context(r, changes) -> str:
    L = ["[MSCA assistant – automatic look over the shoulder]"]
    if r["days"] is not None:
        L.append(f"Days to call deadline: {r['days']}.")
    if changes:
        L.append("Drafts changed since last check: " + "; ".join(changes[:8]))
    else:
        L.append("No draft changes since last check.")
    crit = [f for f in r["findings"] if f.level == CRIT]
    warn = [f for f in r["findings"] if f.level == WARN]
    if crit:
        L.append("CRITICAL: " + " | ".join(f.fmt() for f in crit[:4]))
    if warn:
        L.append("Top open points: " + " | ".join(f.fmt() for f in warn[:5]))
    L.append(f"B-1 ≈ {r['b1_words']} words (~{r['b1_pages']:.1f} p.). Full report: Mein_Antrag/_Pruefbericht.md")
    L.append("Guidance for the assistant: if drafts changed, briefly mention 1–3 relevant observations on the changed parts "
             "(proactively, but don't hijack the user's question); never silently rewrite the applicant's text.")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hook", action="store_true")
    ap.add_argument("--session-start", action="store_true")
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--section")
    ap.add_argument("--today", help="override today's date (dd/mm/yyyy) for testing")
    a = ap.parse_args()

    if a.init:
        DRAFT_DIR.mkdir(exist_ok=True)
        for t in TEMPLATE_DIR.glob("*.md"):
            dest = DRAFT_DIR / t.name
            if not dest.exists():
                shutil.copy(t, dest)
                print(f"created {dest.relative_to(ROOT)}")
        return

    today = parse_date(a.today) if a.today else None

    if a.watch:
        print("Watching Mein_Antrag/ – save a draft to trigger a check (Ctrl+C to stop).")
        last = None
        while True:
            fp = file_fingerprints(draft_files())
            sig = json.dumps(fp, sort_keys=True)
            if sig != last:
                changes = diff_state(fp)
                r = run_checks(today)
                REPORT_FILE.write_text(full_report(r), encoding="utf-8")
                save_state(fp)
                print(f"\n=== {dt.datetime.now():%H:%M:%S} " + ("; ".join(changes) if changes else "initial check"))
                for f in r["findings"][:12]:
                    print(" " + f.fmt())
                print(f" B-1 ≈ {r['b1_words']} words (~{r['b1_pages']:.1f} p.) · full report: Mein_Antrag/_Pruefbericht.md")
                last = sig
            time.sleep(3)

    r = run_checks(today)
    fp = file_fingerprints(r["files"])

    if a.hook:
        changes = diff_state(fp)
        print(hook_context(r, changes))
        save_state(fp)
        try:
            REPORT_FILE.write_text(full_report(r), encoding="utf-8")
        except Exception:
            pass
        return

    if a.session_start:
        name = P(r["prof"], "name") or "there"
        print(f"[MSCA PF assistant – University of Graz] Session start for {name}.")
        if not P(r["prof"], "name"):
            print("Profile Mein_Antrag/00_Profil.md is not filled in yet → suggest running /msca-start (onboarding).")
        for line in r["timeline"]:
            print(line)
        print(f"Part B-1: ~{r['b1_words']} words (~{r['b1_pages']:.1f} p.).")
        crit = [f for f in r["findings"] if f.level == CRIT]
        print(f"Findings: {len(crit)} critical, {sum(f.level == WARN for f in r['findings'])} important, "
              f"{sum(f.level == TIP for f in r['findings'])} tips.")
        for f in crit[:5]:
            print(" " + f.fmt())
        save_state(fp)
        return

    report = full_report(r, a.section)
    if not a.section:
        REPORT_FILE.write_text(report, encoding="utf-8")
    print(report)
    save_state(fp)


if __name__ == "__main__":
    sys.exit(main())
