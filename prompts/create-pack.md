# Create an English research-reading pack

Use this prompt with the full paper (including relevant appendices), `templates/pack.json`, and optionally the UniSkill pack as a structural example.

Create an original, source-grounded study pack for the supplied paper. Output valid JSON matching the template's schema and the renderer's validation rules. Use English ASCII text, including plain-text equations. Do not wrap the final JSON in commentary if it will be saved directly as a file.

Before writing questions, verify the title, authors, source version, and primary-source links. Read the actual methods and experiments, not only the abstract. If the paper or needed appendix is unavailable, ask for it; do not invent details. Use section, figure, equation, and table labels rather than unverified PDF page numbers.

Assume a first-year graduate machine-learning background unless I specify otherwise. Include three prerequisite diagnostics with expected answers and small remediation steps. Adjust the question mix to the field; do not assume every paper has a robot policy, a dataset, or a theorem.

Create about 12 core questions totaling 60 minutes and four optional stretch questions totaling about 30 minutes. Add five four-minute oral rounds and three targeted synthesis retests. These are flexible estimates. Cover reconstruction, explanation, quantitative reasoning, evidence interpretation, critical comparison, limitations, and a falsifiable research extension.

For every question:

- Use a unique ID and a source location that a reader can check.
- Set `tier` to `core` or `stretch`, and `mode` to `Closed book` or `Open paper`.
- Write a self-contained, unambiguous prompt. Supply any table excerpt necessary for a numerical exercise.
- Derive and check numerical answers independently. Keep percentage points separate from relative percentages, and identify the evaluation setting.
- Write a concise suggested answer that allows defensible alternatives.
- Supply exactly four scoring checkpoints worth one point each, and exactly two graduated hints.
- Add a deeper follow-up and a genuinely changed retest variant.
- Use 5-8 answer lines. Keep prompts compact enough for two questions per A4 page, and solutions around 100-130 words when possible.
- Clearly label any invented scenario, surrogate assumption, theoretical extension, or proposed experiment. Never attribute these to the paper.
- Separate the paper's empirical evidence from interpretations or guarantees. Preserve unresolved discrepancies instead of silently repairing them.

Keep all answers, expected diagnostic results, hints, and assessment criteria in their schema fields. Do not leak them into learner prompts. The renderer excludes these fields from the learner workbook.

Before returning, check that source IDs resolve, all questions have complete rubrics, and time totals are sensible. Report source uncertainties separately for the human author to add to SOURCES.md. The finished pack must be checked with `python scripts/build_pack.py path/to/pack.json --validate-only` and visually reviewed after PDF export.
