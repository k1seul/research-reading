# Research Reading

English study packs for reading, explaining, testing, and extending research papers. Each pack produces a printable learner workbook and a separate tutor guide, with an adaptive live Q&A prompt.

## Short on time: UniSkill essentials

Use this continuation after completing the original Q01-Q02. Four consolidated questions take about **20 minutes**, with an **optional 5-minute Q&A**. Answer in bullets or a diagram. Feedback should identify one important correction and move on; further follow-ups are optional.

- [Short workbook PDF](papers/uniskill-compact/output/uniskill-compact-workbook.pdf)
- [Short answer guide PDF](papers/uniskill-compact/output/uniskill-compact-tutor-guide.pdf)
- [Editable compact pack](papers/uniskill-compact/pack.json)

The four questions cover the pipeline, representation mechanism, one quantitative result, and one testable research extension. Gaussian derivations, detailed horizon indexing, additional ablations, and repeated oral retests are left for the full pack.

Rebuild with `make pdf PACK=papers/uniskill-compact/pack.json`. A pack with `"layout": "compact"` uses the shorter PDF layout. GitHub Actions builds both packs.

## Start with UniSkill

**UniSkill: Imitating Human Videos via Cross-Embodiment Skill Representations**  
Hanjung Kim, Jaehyun Kang, Hyolim Kang, Meedeum Cho, Seon Joo Kim, Youngwoon Lee. CoRL 2025.

- [Learner workbook PDF](papers/uniskill/output/uniskill-workbook.pdf)
- [Tutor guide PDF - contains answers and hints](papers/uniskill/output/uniskill-tutor-guide.pdf)
- [Versioned paper with appendices](https://arxiv.org/html/2505.08787v4)
- [Official publication](https://proceedings.mlr.press/v305/kim25d.html)
- [Source notes and evidence audit](papers/uniskill/SOURCES.md)

Read the paper first, at your own pace. The study session then takes about **95 minutes**:

| Stage | Time | Activity |
| --- | ---: | --- |
| Readiness check | 5 min | Check three prerequisites. |
| Written problems | 60 min | Solve 12 core questions, following each book-use instruction. |
| Live Q&A | 20 min | Explain, defend, ask your own questions, and respond to follow-ups. |
| Repair and retest | 10 min | Correct weak answers and attempt an unseen variant. |

Four optional stretch problems add approximately 30 minutes. The estimates are flexible time budgets, not timers. All problems, instructions, and tutoring prompts are in English.

The core questions cover problem formulation, supervision, ISD/FSD, time horizons, bottlenecks, a labeled mathematical surrogate, quantitative results, ablations, task failures, evidence quality, baseline comparisons, and research design. Stretch questions address exact prompt indexing, GCBC-U, endpoint ambiguity, and latent identifiability.

## Build the PDFs locally

Requires Python 3.10 or later. No API key or model download is needed.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/build_pack.py papers/uniskill/pack.json
```

This creates both PDFs under `papers/uniskill/output/`. Alternatively, run `make pdf` after installing dependencies.

```bash
# Validate the authored content without importing the PDF dependency.
python scripts/build_pack.py papers/uniskill/pack.json --validate-only

# Export the learner document only, to another directory.
python scripts/build_pack.py papers/uniskill/pack.json --audience learner --out output/pdf

# Run the checks, including answer separation in the generated PDFs.
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

The GitHub Actions workflow rebuilds all `papers/*/pack.json` files and uploads a `research-reading-pdfs` artifact. Open **Actions -> Build study PDFs -> a successful run -> Artifacts**. You can also start it through **Run workflow**. Committed example PDFs are immediately available above; workflow artifacts reflect that run's authored inputs. The workflow does not automatically commit regenerated files.

## Run the English Q&A session

1. Complete an independent written attempt before opening the tutor guide.
2. Open [the tutor prompt](prompts/tutor.md) and paste it into your chat.
3. Supply the paper, the [authored pack](papers/uniskill/pack.json), and your answers or weakest question IDs.
4. The tutor asks one question at a time, waits, and adapts its hints and follow-ups.

Each written question has four explicit scoring checkpoints. Record hints separately: H0 = no help, H1 = small hint, H2 = targeted hint, S = solution shown. A full score after seeing a solution is not independent mastery. Core and stretch scores remain separate. These are practical feedback rules, not a validated measurement of general ability.

## Add another paper

```bash
mkdir -p papers/my-paper
cp templates/pack.json papers/my-paper/pack.json
```

Use [the pack-authoring prompt](prompts/create-pack.md) with the full paper and the template, then edit and verify the resulting JSON. Set a unique lowercase `slug`, source version, and primary-source locations. Keep the template's diagnostic and Q&A structure, and add as many questions as needed. Each question must have four checkpoints and two progressively stronger hints. The template is an authoring skeleton, not a completed study pack.

```bash
python scripts/build_pack.py papers/my-paper/pack.json --validate-only
python scripts/build_pack.py papers/my-paper/pack.json
```

This is a renderer for **authored, source-checked study content**. It does not automatically read an arbitrary PDF or certify generated questions. The authoring prompt helps draft new content; a human or tutor still needs to verify it against the actual paper. Use ASCII English text and plain-text equations; the PDFs embed fonts supplied with ReportLab for portable display. The paper itself is linked, not downloaded or redistributed by the build.

## Layout

```text
papers/uniskill/pack.json       Questions, answers, rubrics, hints, and source locations
papers/uniskill/SOURCES.md      Evidence notes and unresolved reporting discrepancies
papers/uniskill/output/         Ready-to-read PDFs
prompts/tutor.md                Adaptive English discussion protocol
prompts/create-pack.md          Source-grounded drafting instructions for another paper
templates/pack.json             Editable study-pack skeleton
scripts/build_pack.py           Validating PDF renderer
tests/test_build_pack.py        Content validation and PDF answer-separation checks
.github/workflows/             Rebuild and downloadable artifact workflow
```
