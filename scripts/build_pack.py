#!/usr/bin/env python3
"""Render an authored research-reading JSON pack as two English PDF workbooks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape


class PackError(ValueError):
    """A study pack is incomplete or internally inconsistent."""


def require_text(value, where):
    if not isinstance(value, str) or not value.strip():
        raise PackError(f"{where}: expected nonempty text")
    if not value.isascii():
        raise PackError(f"{where}: use ASCII English text for portable PDF fonts")


def text_list(value, where, count=None):
    if not isinstance(value, list) or not value:
        raise PackError(f"{where}: expected a nonempty list")
    if count is not None and len(value) != count:
        raise PackError(f"{where}: expected exactly {count} entries")
    for i, item in enumerate(value):
        require_text(item, f"{where}[{i}]")


def positive_int(value, where):
    if type(value) is not int or value <= 0:
        raise PackError(f"{where}: expected a positive integer")


def require_record(value, where):
    if not isinstance(value, dict):
        raise PackError(f"{where}: expected an object")


def validate_pack(pack):
    if not isinstance(pack, dict) or type(pack.get("schema_version")) is not int or pack.get("schema_version") != 1:
        raise PackError("schema_version must be 1")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", pack.get("slug", "")):
        raise PackError("slug must contain lowercase words separated by hyphens")
    if pack.get("layout", "full") not in ("full", "compact"):
        raise PackError("layout must be full or compact")
    if "session_note" in pack:
        require_text(pack["session_note"], "session_note")
    paper = pack.get("paper", {})
    require_record(paper, "paper")
    for key in ("title", "short_title", "venue", "version"):
        require_text(paper.get(key), f"paper.{key}")
    text_list(paper.get("authors"), "paper.authors")
    text_list(pack.get("prerequisites"), "prerequisites")
    sources = pack.get("sources")
    if not isinstance(sources, list) or not sources:
        raise PackError("sources: supply at least one primary source")
    source_ids = set()
    for source in sources:
        require_record(source, "sources[]")
        for key in ("id", "label", "url"):
            require_text(source.get(key), f"sources.{key}")
        if source["id"] in source_ids:
            raise PackError("source IDs must be unique")
        if not source["url"].startswith("https://"):
            raise PackError("source URLs must start with https://")
        source_ids.add(source["id"])
    reading_map = pack.get("reading_map")
    if not isinstance(reading_map, list) or not reading_map:
        raise PackError("reading_map: supply source locations and reading goals")
    for entry in reading_map:
        require_record(entry, "reading_map[]")
        for key in ("location", "goal"):
            require_text(entry.get(key), f"reading_map.{key}")
    diagnostics = pack.get("diagnostics")
    if not isinstance(diagnostics, list) or not diagnostics:
        raise PackError("diagnostics: supply at least one prerequisite check")
    for entry in diagnostics:
        require_record(entry, "diagnostics[]")
        for key in ("prompt", "expected", "remediation"):
            require_text(entry.get(key), f"diagnostics.{key}")
    questions = pack.get("questions")
    if not isinstance(questions, list) or not questions:
        raise PackError("questions: supply at least one question")
    ids = set()
    for q in questions:
        require_record(q, "questions[]")
        qid = q.get("id", "?")
        for key in ("id", "title", "skill", "follow_up", "retest"):
            require_text(q.get(key), f"{qid}.{key}")
        if qid in ids:
            raise PackError(f"duplicate question ID: {qid}")
        ids.add(qid)
        if q.get("tier") not in ("core", "stretch"):
            raise PackError(f"{qid}.tier: choose core or stretch")
        if q.get("mode") not in ("Closed book", "Open paper"):
            raise PackError(f"{qid}.mode: choose Closed book or Open paper")
        positive_int(q.get("minutes"), f"{qid}.minutes")
        lines = q.get("answer_lines", 6)
        if type(lines) is not int or not 2 <= lines <= 9:
            raise PackError(f"{qid}.answer_lines: choose 2 through 9")
        for key in ("prompt", "solution"):
            text_list(q.get(key), f"{qid}.{key}")
        text_list(q.get("checkpoints"), f"{qid}.checkpoints", count=4)
        text_list(q.get("hints"), f"{qid}.hints", count=2)
        refs = q.get("source_refs")
        if not isinstance(refs, list) or not refs:
            raise PackError(f"{qid}.source_refs: cite a primary source location")
        for ref in refs:
            require_record(ref, f"{qid}.source_refs[]")
            if ref.get("source") not in source_ids:
                raise PackError(f"{qid}: unknown source ID {ref.get('source')}")
            require_text(ref.get("location"), f"{qid}.source_refs.location")
        if "table" in q:
            table = q["table"]
            require_record(table, f"{qid}.table")
            text_list(table.get("headers"), f"{qid}.table.headers")
            if not isinstance(table.get("rows"), list) or not table["rows"]:
                raise PackError(f"{qid}.table.rows: supply at least one row")
            for row in table["rows"]:
                text_list(row, f"{qid}.table.rows", count=len(table["headers"]))
    if not any(q["tier"] == "core" for q in questions):
        raise PackError("supply at least one core question")
    rounds = pack.get("oral_rounds")
    if not isinstance(rounds, list) or not rounds:
        raise PackError("oral_rounds: supply at least one live Q&A round")
    for item in rounds:
        require_record(item, "oral_rounds[]")
        for key in ("title", "prompt", "strong_follow_up", "rescue_question", "criteria"):
            require_text(item.get(key), f"oral_rounds.{key}")
        positive_int(item.get("minutes"), "oral_rounds.minutes")
    text_list(pack.get("retests"), "retests", count=3)
    if "retest_notes" in pack:
        text_list(pack["retest_notes"], "retest_notes", count=3)
    require_text(pack.get("attribution"), "attribution")
    return pack


def load_pack(path):
    try:
        pack = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PackError(str(exc)) from exc
    return validate_pack(pack)


def build_pdfs(pack, out_dir, audience="all"):
    # Keep validation usable before reportlab is installed.
    import reportlab
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        Flowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
        Spacer, Table, TableStyle,
    )

    validate_pack(pack)
    if audience not in ("all", "learner", "tutor"):
        raise PackError("audience must be all, learner, or tutor")
    # Embed fonts supplied with reportlab instead of relying on viewer substitution.
    font_dir = Path(reportlab.__file__).resolve().parent / "fonts"
    for name, file in (("ReaderSans", "Vera.ttf"), ("ReaderSans-Bold", "VeraBd.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(font_dir / file)))
    pdfmetrics.registerFontFamily("ReaderSans", normal="ReaderSans", bold="ReaderSans-Bold",
                                  italic="ReaderSans", boldItalic="ReaderSans-Bold")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    width = A4[0] - 96
    navy = colors.HexColor("#17324D")
    teal = colors.HexColor("#007E79")
    muted = colors.HexColor("#546579")
    light = colors.HexColor("#F1F5F8")
    line = colors.HexColor("#CCD7DF")
    styles = getSampleStyleSheet()
    for name, font, size, leading, color in (
        ("Body", "ReaderSans", 10, 14, navy),
        ("SmallText", "ReaderSans", 8, 11, muted),
        ("CoverTitle", "ReaderSans-Bold", 31, 35, navy),
        ("SectionTitle", "ReaderSans-Bold", 20, 25, navy),
        ("QuestionTitle", "ReaderSans-Bold", 13, 17, navy),
        ("Label", "ReaderSans-Bold", 8, 11, teal),
        ("TableCell", "ReaderSans", 9, 12, navy),
    ):
        styles.add(ParagraphStyle(name, fontName=font, fontSize=size,
                                  leading=leading, textColor=color,
                                  spaceAfter=6, alignment=TA_LEFT))

    def p(text, style="Body"):
        return Paragraph(escape(text), styles[style])

    def rich(label, text, style="Body"):
        return Paragraph(f"<b>{escape(label)}</b> {escape(text)}", styles[style])

    def bullet(text, style="Body"):
        return p("- " + text, style)

    def table(headers, rows, fractions=None):
        n = len(headers)
        widths = [width / n] * n if fractions is None else [width * x for x in fractions]
        cells = [[p(str(x), "TableCell") for x in row] for row in [headers, *rows]]
        result = Table(cells, colWidths=widths, hAlign="LEFT", repeatRows=1)
        result.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), light),
            ("LINEBELOW", (0, 0), (-1, 0), .7, teal),
            ("LINEBELOW", (0, 1), (-1, -1), .35, line),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return result

    class WritingLines(Flowable):
        def __init__(self, count=6):
            Flowable.__init__(self)
            self.width, self.height = width, count * 17
            self.count = count

        def draw(self):
            self.canv.setStrokeColor(line)
            self.canv.setLineWidth(.4)
            for i in range(self.count):
                y = self.height - (i + 1) * 17 + 2
                self.canv.line(0, y, self.width, y)

    core = [q for q in pack["questions"] if q["tier"] == "core"]
    stretch = [q for q in pack["questions"] if q["tier"] == "stretch"]
    core_time = sum(q["minutes"] for q in core)
    oral_time = sum(item["minutes"] for item in pack["oral_rounds"])
    total = 5 + core_time + oral_time + 10
    compact = pack.get("layout") == "compact"

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(line)
        canvas.line(48, 38, A4[0] - 48, 38)
        canvas.setFont("ReaderSans", 7)
        canvas.setFillColor(muted)
        canvas.drawString(48, 25, "RESEARCH READING / " + pack["paper"]["short_title"].upper())
        canvas.drawRightString(A4[0] - 48, 25, f"{doc.audience_label} / {doc.page:02d}")
        canvas.restoreState()

    def heading(title, kicker=None):
        result = []
        if kicker:
            result.append(p(kicker.upper(), "Label"))
        result.extend([p(title, "SectionTitle"), Spacer(1, 7)])
        return result

    def refs(q):
        return "; ".join(f"[{ref['source']}] {ref['location']}" for ref in q["source_refs"])

    def cover(guide):
        result = [Spacer(1, 28), p("READ / REASON / TEST / TRANSFER", "Label"), Spacer(1, 12),
                  p(pack["paper"]["short_title"], "CoverTitle"),
                  p("Tutor guide" if guide else "Research reading workbook", "SectionTitle"),
                  Spacer(1, 12), p(pack["paper"]["title"]),
                  p(", ".join(pack["paper"]["authors"]), "SmallText"),
                  p(pack["paper"]["venue"] + " | " + pack["paper"]["version"], "SmallText"),
                  Spacer(1, 15)]
        if guide:
            result += [p("Use after an independent attempt", "QuestionTitle"),
                       p("This document contains answers, graduated hints, scoring checkpoints, and oral-exam follow-ups. Give the learner time to reason before opening it together."),
                       p("Each question has four checkpoints worth one point each. Score reasoning and evidence; accept a defensible alternative. Mark help as H0 (none), H1 (small hint), H2 (targeted hint), or S (solution shown). A score earned with help is not yet independent mastery."),
                       p(f"Core: {len(core)} questions / {len(core)*4} points. Stretch: {len(stretch)} questions / {len(stretch)*4} points, recorded separately."),
                       p("Routing", "QuestionTitle"),
                       bullet("0-1 points: revisit the cited passage and explain one concrete example."),
                       bullet("2-3 points: give a small hint, then request a corrected explanation."),
                       bullet("4 points at H0: ask the follow-up or an unseen transfer question."),
                       p("These are practical routing rules for this worksheet, not a validated ability scale.", "SmallText")]
        else:
            result += [p("First read the paper at your own pace.", "QuestionTitle"),
                       p(f"Then use this {total}-minute session to check what you can reconstruct, calculate, question, and apply. The optional stretch questions are outside this time budget."),
                       table(["Stage", "Time", "What to do"], [
                           ["Readiness check", "5 min", "Try the three prerequisite checks."],
                           ["Written problems", f"{core_time} min", "Follow each question's book-use instruction."],
                           ["Live Q&A", f"{oral_time} min", "Explain and defend your reasoning, one question at a time."],
                           ["Repair and retest", "10 min", "Correct two weak answers and try a new variant."],
                       ], [.25, .15, .60]), Spacer(1, 12),
                       p("Name: ____________________   Date: ____________________"),
                       p("Goal for this paper: _______________________________________"),
                       p("Write before checking the guide. A precise 'I do not know why' is useful evidence about your next learning step.", "SmallText")]
        return result

    def sources_block():
        result = []
        for source in pack["sources"]:
            result += [p(f"[{source['id']}] {source['label']}", "SmallText"),
                       Paragraph(f'<link href="{escape(source["url"], {chr(34): "&quot;"})}" color="#007E79">{escape(source["url"])}</link>', styles["SmallText"])]
        result += [p(pack["attribution"], "SmallText")]
        return result

    def preparation(guide):
        result = heading("Readiness and source map", "Before the questions")
        result += [p("Assumed background", "QuestionTitle")]
        result += [bullet(item, "SmallText") for item in pack["prerequisites"]]
        for i, item in enumerate(pack["diagnostics"], 1):
            result += [rich(f"D{i}.", item["prompt"])]
            if guide:
                result += [rich("Look for:", item["expected"], "SmallText"),
                           rich("If missing:", item["remediation"], "SmallText")]
            else:
                result += [WritingLines(2), Spacer(1, 5)]
        result += [Spacer(1, 5), table(["Read", "Check whether you can..."],
                    [[x["location"], x["goal"]] for x in pack["reading_map"]], [.32, .68])]
        if guide:
            result += [Spacer(1, 10), p("Source convention", "QuestionTitle"),
                       p("Questions cite stable section, figure, and table labels in the specified paper version. Distinguish a reported result, a pedagogical derivation, and a proposed experiment. Do not treat the latter two as claims made by the authors.", "SmallText")]
        return result

    def question(q, guide):
        result = [p(f"{q['id']} / {q['title']}", "QuestionTitle"),
                  p(f"{q['tier'].upper()} | {q['skill']} | {q['mode']} | {q['minutes']} min | 4 points", "Label"),
                  p(refs(q), "SmallText")]
        if guide:
            result += [p(text) for text in q["solution"]]
            result += [rich("1 point each:", " / ".join(q["checkpoints"]), "SmallText")]
            if not compact:
                result += [rich("Hint 1:", q["hints"][0], "SmallText"),
                           rich("Hint 2:", q["hints"][1], "SmallText"),
                           rich("Probe:", q["follow_up"], "SmallText"),
                           rich("Retest:", q["retest"], "SmallText")]
        else:
            result += [p(text) for text in q["prompt"]]
            if "table" in q:
                result += [table(q["table"]["headers"], q["table"]["rows"]), Spacer(1, 5)]
            lines = q.get("answer_lines", 6)
            if "table" in q and not compact:
                lines = max(9, lines)
            result += [WritingLines(lines), Spacer(1, 5),
                       p("Confidence 0-100%: ______   Help H0 / H1 / H2 / S: ______", "SmallText")]
        return KeepTogether(result + [Spacer(1, 16)])

    def question_pages(questions, guide, label):
        result = []
        groups, pending = [], []
        for q in questions:
            if "table" in q and not guide:
                if pending:
                    groups.append(pending)
                    pending = []
                groups.append([q])
            else:
                pending.append(q)
                if len(pending) == 2:
                    groups.append(pending)
                    pending = []
        if pending:
            groups.append(pending)
        for group in groups:
            result += [PageBreak(), *heading(label, "Model answers" if guide else "Write your reasoning")]
            for q in group:
                result.append(question(q, guide))
        return result

    def oral_page(guide):
        result = heading("Live Q&A", f"{oral_time} minutes / Adaptive discussion")
        result += [p("Use prompts/tutor.md with this pack and the paper. The tutor asks one question, waits for your answer, and then chooses a hint or a deeper probe. Your own questions belong in this time too.")]
        if guide:
            for i, item in enumerate(pack["oral_rounds"], 1):
                result += [p(f"Round {i}: {item['title']} ({item['minutes']} min)", "QuestionTitle"),
                           rich("Ask:", item["prompt"], "SmallText"),
                           rich("If strong:", item["strong_follow_up"], "SmallText"),
                           rich("If stuck:", item["rescue_question"], "SmallText"),
                           rich("Listen for:", item["criteria"], "SmallText"), Spacer(1, 5)]
        else:
            result += [table(["Round", "Focus", "Time"],
                             [[str(i), item["title"], f"{item['minutes']} min"]
                              for i, item in enumerate(pack["oral_rounds"], 1)], [.12, .70, .18]),
                       Spacer(1, 14), p("Questions I want to ask", "QuestionTitle"), WritingLines(5),
                       Spacer(1, 14), p("An explanation I changed during discussion", "QuestionTitle"), WritingLines(5)]
        return result

    def repair_page(guide):
        result = heading("Repair, retest, and record", "Make the next attempt count")
        if guide:
            result += [p("Retest without showing the model answer. Use the question-specific variants above when possible; use these synthesis prompts to finish the session.")]
        else:
            result += [p("For each weak answer, name the precise error, cite the passage that resolves it, and rewrite the explanation in your own words."),
                       table(["Question", "What was wrong or missing?", "Correction + evidence"],
                             [["", " ", " "], ["", " ", " "]], [.14, .43, .43]),
                       Spacer(1, 10)]
        for i, item in enumerate(pack["retests"], 1):
            result += [rich(f"R{i}.", item)]
            if guide and "retest_notes" in pack:
                result += [rich("Assess:", pack["retest_notes"][i-1], "SmallText")]
            if not guide:
                result += [WritingLines(3), Spacer(1, 5)]
        result += [Spacer(1, 8), p("Session record", "QuestionTitle"),
                   p("Core points: ____ / " + str(len(core)*4) + "   Independent full-credit items: ____ / " + str(len(core))),
                   p("Stretch points (separate): ____ / " + str(len(stretch)*4)),
                   p("Concept to revisit: __________________________________________"),
                   p("Next unseen problem to try: __________________________________"),
                   p("On a later reattempt, use a fresh variant without opening the guide.", "SmallText")]
        return result

    def compact_story(guide):
        result = []
        questions = core + stretch
        for start in range(0, len(questions), 2):
            if start:
                result.append(PageBreak())
            result += heading(pack["paper"]["short_title"] + " / " +
                              ("Short answer guide" if guide else "Essential questions"),
                              f"{core_time} min core / Optional {oral_time} min Q&A")
            if not start:
                result += [p(pack.get("session_note", "Answer the core questions in concise bullets."), "SmallText")]
                if guide:
                    result += [p("Use after an attempt. Give one brief correction, then move on. Follow-ups and rewrites are optional; reserve discussion for the learner's most important gap.", "SmallText")]
                else:
                    result += [p("Use bullets or a diagram. Suggested time limits are flexible. Check the guide after your attempt.", "SmallText")]
                result.append(Spacer(1, 5))
            for item in questions[start:start+2]:
                result.append(question(item, guide))
        result += [p(f"Optional {oral_time}-minute Q&A: choose one uncertain answer or bring one question. One deeper follow-up is enough.", "SmallText"),
                   p("Source: " + pack["paper"]["title"] + ". " + pack["paper"]["venue"] + ".", "SmallText"),
                   p(", ".join(pack["paper"]["authors"]), "SmallText")]
        source = pack["sources"][0]
        result += [p(source["url"], "SmallText"),
                   p(pack["paper"]["version"] + ". Original study exercises; proposed experiments are new work.", "SmallText")]
        return result

    created = []
    for guide in ([False, True] if audience == "all" else [audience == "tutor"]):
        suffix = "tutor-guide" if guide else "workbook"
        path = out_dir / f"{pack['slug']}-{suffix}.pdf"
        doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=48, leftMargin=48,
                                topMargin=43, bottomMargin=53, pageCompression=1,
                                title=f"{pack['paper']['short_title']} - {suffix}",
                                author="Research Reading", invariant=1)
        doc.audience_label = "TUTOR GUIDE" if guide else "LEARNER WORKBOOK"
        if compact:
            story = compact_story(guide)
        else:
            story = cover(guide) + [PageBreak()] + preparation(guide)
            story += question_pages(core, guide, "Core problems")
            if stretch:
                story += question_pages(stretch, guide, "Optional stretch problems")
            story += [PageBreak(), *oral_page(guide), PageBreak(), *repair_page(guide),
                      PageBreak(), *heading("Sources and version", "Trace every claim"), *sources_block(),
                      Spacer(1, 12), p("Notation", "QuestionTitle"),
                      p("Equations use plain-text notation for portable printing: subscripts use underscores, vectors use descriptive names, and sums or expectations are written explicitly. A locally introduced assumption is labeled as an exercise assumption.", "SmallText")]
        doc.build(story, onFirstPage=footer, onLaterPages=footer)
        created.append(path)
    return created


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path, help="Path to an authored pack.json")
    parser.add_argument("--out", type=Path, help="Default: output/ beside pack.json")
    parser.add_argument("--audience", choices=("all", "learner", "tutor"), default="all")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args(argv)
    try:
        pack = load_pack(args.pack)
        if args.validate_only:
            print(f"Valid: {args.pack} ({len(pack['questions'])} questions)")
            return 0
        for path in build_pdfs(pack, args.out or args.pack.parent / "output", args.audience):
            print(path)
    except (PackError, OSError, KeyError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
