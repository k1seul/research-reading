# UniSkill source and evidence notes

## Identity and version

- Title: **UniSkill: Imitating Human Videos via Cross-Embodiment Skill Representations**.
- Authors: Hanjung Kim, Jaehyun Kang, Hyolim Kang, Meedeum Cho, Seon Joo Kim, Youngwoon Lee.
- Publication record: [CoRL 2025, PMLR 305:4269-4294](https://proceedings.mlr.press/v305/kim25d.html).
- Exercise source: [arXiv:2505.08787v4, 20 September 2025, HTML with appendices](https://arxiv.org/html/2505.08787v4).
- Context and qualitative demonstrations: [authors' project page](https://kimhanjung.github.io/UniSkill/).
- Source checked: 27 November 2026. References are by section/figure/table, not physical PDF page.

This pack was checked against the versioned HTML text and appendix tables. A direct PDF download was unavailable in the creation environment. The PDF itself has not been independently compared with the HTML for transcription differences. The generated study PDFs are original exercises, not a copy of the paper.

## Evidence map

| Questions | Source locations | Main fact or distinction to verify |
| --- | --- | --- |
| Q01-Q02 | Secs. 1, 3.1-3.3 | Unlabeled representation videos versus action-labeled robot demonstrations; held-out prompts. |
| Q03-Q05 | Fig. 2; Secs. 3.2-3.4; App. C.2-C.3; Table 8 | ISD/FSD interfaces, joint training signal, predicted depth, frozen modules, and separate time horizons. |
| Q06 | Sec. 3.3, Eq. (3); App. C.3 | Behavioral-cloning objective. The fixed Gaussian derivation is an explicitly introduced exercise assumption. |
| Q07 | Table 1 | 0.56 -> 0.76 -> 0.91 on LIBERO with **robot** prompts; human data is a pretraining factor. |
| Q08 | App. A.5, Table 6(b) | Depth/augmentation rows 0.44, 0.00, 0.48 on LIBERO with **human** prompts. No fourth factorial condition is shown. |
| Q09 | App. A.2, Table 4; App. B.4 | Human-prompt task-level failures and an unresolved displayed-average discrepancy, detailed below. |
| Q10 | Figs. 6-7; App. A.6.2, Fig. 12 | Selected future-frame examples and embedding visualizations; these do not prove universal invariance. |
| Q11 | Sec. 4.1; App. A.4; App. C.4-C.5 | GCBC conditioning control; additional scene-aligned human data for XSkill; additional scaling experiments. |
| Q12 | Sec. 6; App. A.5; App. A.6.3 | Timing, viewpoint, and motion-prompt limitations. Proposed interventions are new work. |
| Q13 | App. C.1; compare C.3 | Sliding-window pair-indexing rule and a separate open-loop action-chunk description. |
| Q14 | App. A.2.3; Fig. 9; Table 4 | GCBC, GCBC-U, and direct UniSkill routes; printed 0.09 -> 0.24 averages. |
| Q15-Q16 | Sec. 3.2, Eqs. (1)-(2) | Original endpoint-aliasing and identifiability exercises based on the stated model interfaces. |

## Do not merge these protocols

The main real-world protocol describes three prompts per task with 20 rollouts each. App. A.2.1 describes one prompt per task and 20 rollouts for the simulation evaluation. App. A.2.1 also specifies 50 expert demonstrations per simulation task, while the main experimental summary mentions 100 demonstrations per task. Use the benchmark-specific appendix when discussing LIBERO, and preserve this difference when reproducing the paper rather than treating one summary as a universal protocol.

An unseen test prompt is not the same as an unseen entire data modality: human videos are included in representation pretraining, while the particular prompts are held out. Similarly, action-free video pretraining is not action-free robot policy learning.

## Unresolved HTML Table 4 discrepancy

The human-prompt UniSkill task cells displayed in arXiv v4 HTML are:

| Task | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Success | 0.70 | 0.00 | 0.80 | 0.00 | 0.40 | 0.20 | 0.70 | 0.80 |

They sum to 3.60 and have arithmetic mean **0.45**. The displayed Avg column is **0.48**. This pack quotes 0.48 only as the **printed aggregate**, and identifies 0.45 only as the mean of those displayed task cells. No raw counts, weighting explanation, or correction are inferred. Check the source PDF and any author correction before using either value as a newly verified benchmark result. Q09 explicitly allows a learner to flag this discrepancy.

## Inference-timing caution

App. C.1 explicitly defines pairs `(I_t, I_min(t+k,p))` for `t=1,...,p-1`. Q13 follows that indexing rule exactly. App. C.3 separately describes a predicted 16-step action trajectory and an 8-action open-loop execution chunk. These statements alone do not fully specify how to synchronize prompt indices with all control updates. The pack does not silently replace the stated sliding window with nonoverlapping k-frame chunks or invent a controller schedule.

## Attribution and scope

The versioned arXiv page declares CC BY 4.0. Attribute the underlying work to the six authors listed above. The questions, suggested explanations, scoring checkpoints, hypothetical examples, and new experiments are study materials prepared for this repository, without author endorsement. No original paper PDF or figures are redistributed.
