# Code for the thesis "Systematischer Vergleich Condorcet-basierter Wahlverfahren"

Compares Schulze, River and Ranked Pairs (Tideman) on strongly connected
weighted tournaments with n = 4 and n = 5 candidates. Every weighting uses the
distinct weights 1..m, so each weighted tournament is evaluated exactly once.

## Setup

    pip install -r requirements.txt

All scripts must be in the same folder. They are started from that folder.

## Order of execution (n = 4)

| Step | Command                      | Reads                 | Writes                              | Question it answers |
| ---- | ---------------------------- | --------------------- | ----------------------------------- | ------------------- |
| 1    | `python comparedata.py`      | nothing               | `turniere.db`, `n4_alle.db`         | How often do the methods agree? Which edges decide? |
| 2    | `python analyzedata_n4.py`   | `n4_alle.db`          | tables on screen                    | Where do River/Ranked Pairs separate, which edges decide Schulze? |
| 3    | `python families.py`         | nothing (recomputes)  | tables on screen                    | Which weight orders give which result, where are the borders? |
| 4    | `python visualizetrace.py`   | nothing               | `plots/trace_type_*.png`            | How does each method reach its winner (example per type)? |
| 5    | `python visualizedata.py`    | `turniere.db`         | `plots/n4_*.png`                    | What do all 101 deviating cases look like? |

Expected control numbers for n = 4: 720 weightings; 619 same winner, 45 Type I,
5 Type II, 51 Type III, 0 all different (101 deviating = 14.03 %); 13 families.

## Files

| File                    | Purpose |
| ----------------------- | ------- |
| `candidategraph.py`     | Builds all tournaments containing the fixed Hamiltonian cycle (4 orientations for n = 4, 32 for n = 5). |
| `tournamentsclasses.py` | Merges isomorphic tournaments, finds automorphisms and orbits, naming and layout helpers, class pictures. |
| `edgeassignment.py`     | Edge list and all weightings up to symmetry (m! / abs(Aut) per class). |
| `condorcetmethods.py`   | Schulze, Ranked Pairs, River (with step trace), decisive edges, result type. |
| `comparedata.py`        | Evaluates every weighting, classifies it, writes the databases. |
| `analyzedata_n4.py`     | Tables of the decisive edges for n = 4. |
| `families.py`           | Weighting families, border check, tipping edge pairs, family rules (n = 4). |
| `visualizetrace.py`     | Step-by-step pictures River / Ranked Pairs / Schulze for one example per type. |
| `visualizedata.py`      | Pictures of all deviating cases from the database. |
| `reporting.py`          | Common layout of headers, sections and findings in all printed output. |

Each file starts with a description: what it does, why it is needed, what it
should show, its inputs and outputs. Every function documents its purpose,
inputs and return value.

## Running n = 5

In `comparedata.py` set `n = 5` in `main()` and choose different database names
(`deviations_db`, `all_cases_db`) so the n = 4 databases are not overwritten.
The run covers 16,450,560 weightings in 6 classes and takes hours.
Control numbers: 12,955,929 same winner; 3,494,631 deviating (21.24 %).
`analyzedata_n4.py`, `families.py` and `visualizetrace.py` are written for the
single n = 4 class; `families.py` stops with an error for classes with
symmetries.

## Notes

- In the databases "Tideman" is the name of Ranked Pairs (categories such as
  `Schulze=Tideman`).
- Node numbers 0, 1, 2, 3 are shown as A, B, C, D. Edge order for n = 4:
  A->D, B->A, C->A, C->B, D->B, D->C; the position in a weighting tuple is the
  edge number.
- `decisive_rt` (orange edge) is stored only if the River and Ranked Pairs
  winners differ, so it is empty for Type III.

## Note on AI assistance

This README, the documentation (module and function descriptions, comments),
the wording of all printed output and figure labels, and the uniform
restructuring of the scripts (including the helper module `reporting.py` and
the rewritten `families.py`) were produced with the help of an AI assistant
(Claude, Anthropic; December 2026). The results of the voting methods, the
databases and the figures were checked against the author's original
implementation and were identical.
