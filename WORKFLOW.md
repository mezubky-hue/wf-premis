# WORKFLOW: Premise Development

Input: a raw premise (for example a list of 6 points). Output: a diagnosed, deepened, stress-tested premise dossier ready for handoff to a story workflow. Nothing is invented silently: every change traces to an original point or is labeled `tambahan`.

## Principles

1. **Original is immutable.** `## Asli` is stored verbatim, numbered, and hash-locked.
2. **Diagnose before fixing.** Every finding cites `poin N` or `global`.
3. **Diverge before converging.** Branches differ on at least 2 axes; the operator chooses.
4. **Traceable.** The `Jejak` table maps every original point to the current premise.
5. **Isolated.** One premise per task; links only by operator ([`AGENTS.md`](AGENTS.md#isolation-fence)).
6. **Minimal context, short reports.** Load `PREMISE.md` plus the current artifact; report in at most 8 lines.

## Modes and settings

`mode: auto` (default): the agent decides K1-K2 itself by best practice, tags them `auto`, and reports what it chose; K3 and any dropped point stay operator-only. `mode: checkpoint`: the operator decides K1-K3. Settings live in [`config/defaults.md`](config/defaults.md); override per premise in the `PREMISE.md` front matter.

## Stages

| P | Stage | Artifact | Gate (observable) | Verifier | Decision |
|---|---|---|---|---|---|
| P0 | Intake | `PREMISE.md` | Folder id valid; points numbered 1..N verbatim; hash matches; settings valid | script | - |
| P1 | Diagnose | `ANALISIS.md` | 8 rubric rows scored 0-3, each evidence cites `poin N` or `global`; findings typed with location and fix | script + independent | - |
| P2 | Clarify | `PREMISE.md` Terkini, Jejak | Every original point traced; logline at most 40 words; no critical or high finding open | script | K1 |
| P3 | Deepen | `PENGEMBANGAN.md` Pendalaman | 8 elements filled, each tied to `poin N` or `tambahan` | script | - |
| P4 | Explore | `PENGEMBANGAN.md` Cabang | At least `branches` rows; each at least 2 axes; no identical axis sets | script + independent | K2 |
| P5 | Stress-test | `ANALISIS.md` Uji tekan | 5 questions (8 if deep) answered with evidence; chosen branch recorded | independent | - |
| P6 | Handoff | `HANDOFF.md` | Checklist all checked; summary at most 150 words | script | K3 |

Gate failed: fix the cause; never change the gate. At most 2 repair rounds per gate, then escalate to the operator.

## Decisions (operator)

- **K1** after P2: approve Terkini. Required, naming the point, when any point is `digabung` (merged) or `dibuang` (dropped); dropping is operator-only.
- **K2** after P4: choose or merge branches (`cabang C<n>`); update Terkini accordingly.
- **K3** after P6: accept handoff (`serah terima`); sets `status: siap`. Always operator.

## Procedure

- **P0** (shortcut: `python3 scripts/check.py new <slug> <points-file> [--modul misteri]` does folder, templates, numbering, and hash) Create `premises/<id>/` with `id = YYYYMMDD-HHmmss-slug` (UTC; on collision add a numeric suffix). Copy the templates. Paste the original verbatim, numbering points in the given order without rewording. Ask at most 3 questions, only about intent (form, genre, audience, length) and must-keep/avoid; otherwise assume and log in `Terbuka`. Write the hash from `python3 scripts/check.py hash premises/<id>`.
- **P1** Score the rubric ([`docs/method.md`](docs/method.md)). Findings must be specific and checkable; no praise filler. Do not rewrite yet.
- **P2** Rewrite into `Terkini`: fix findings, keep every point's intent, fill `Jejak` (dipertahankan, diperhalus, digabung, dibuang). Resolve ambiguity by choosing and logging the assumption in `Terbuka`.
- **P3** Fill the 8 elements with premise-specific choices, not generic filler. New material is `tambahan`.
- **P4** Write `branches` genuinely different directions (axes: mesin-konflik, sudut-pandang, genre, akhir, latar, tema), each with strongest scene and risk. At most one recommendation; do not choose for the operator.
- **P5** Answer the stress questions with evidence from `Terkini`; fix or log accepted risk. Use an independent verifier (fresh context, another agent, or the operator); otherwise write "ditinjau sendiri".
- **Timeline** After K2, offer `KRONOLOGI.md` (template) so the operator can add events, scenes, and mood by code; `export` includes it.
- **P6** Compile `HANDOFF.md`, complete the checklist, ask the operator for K3.

## Multiple premises

- **Create:** new folder per premise; never reuse or merge folders.
- **Link (operator only):** on explicit instruction, add one row to [`links.md`](links.md) quoting it, with direction, type, and scope as `category: item` pairs (no wildcards). Reuse only the declared scope and tag each reused line `[link:Lxx]`. To unlink the operator removes the row; then remove or rewrite tagged lines.
- **Batch:** one worker per premise with only its folder as context; run `python3 scripts/check.py isolation` at the end.

## Done

A premise is done when P6 passes, K3 is recorded by the operator, and `check.py isolation` is clean. Not a guarantee that the story will succeed.
