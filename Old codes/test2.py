# make_type_examples.py
import sqlite3
import matplotlib.pyplot as plt
import visualizedata as vd

DB_PATH = "turniere.db"      # deine Datenbank mit den 101 Abweichungen (n=4)
OUT = "type_examples.pdf"
N = 4

# Kantenreihenfolge der Gewichtungen: (A->D, B->A, C->A, C->B, D->B, D->C)
EDGES = [(0, 3), (1, 0), (2, 0), (2, 1), (3, 1), (3, 2)]
EXAMPLES = [
    ("Type I",   (2, 4, 5, 3, 6, 1)),
    ("Type II",  (4, 6, 5, 1, 3, 2)),
    ("Type III", (2, 4, 3, 5, 6, 1)),
]


def weights_of(row):
    """Gewichtung einer Datenbankzeile in der festen Kantenreihenfolge."""
    w = dict(vd.parse_edges(row["edge"]))
    return tuple(w[e] for e in EDGES)


def english_title(ax, row):
    ax.set_title(
        f"{ax._type_name}\n"
        f"Schulze: {vd.winner_text(row['schulze'])}, "
        f"River: {vd.winner_text(row['river'])}, "
        f"Ranked Pairs: {vd.winner_text(row['tideman'])}",
        fontsize=9,
    )


def english_caption(row):
    return ""   # Erklaerung steht in der Bildunterschrift der Arbeit


vd.draw_title = english_title
vd.caption = english_caption

con = sqlite3.connect(DB_PATH)
con.row_factory = sqlite3.Row
rows = con.execute("SELECT * FROM results").fetchall()
con.close()

by_weights = {weights_of(r): r for r in rows}

fig, axes = plt.subplots(1, 3, figsize=(13, 4.8))
for ax, (name, w) in zip(axes, EXAMPLES):
    ax._type_name = name
    vd.draw_tournament(ax, by_weights[w], N)

fig.tight_layout()
fig.savefig(OUT, bbox_inches="tight")
print("gespeichert:", OUT)