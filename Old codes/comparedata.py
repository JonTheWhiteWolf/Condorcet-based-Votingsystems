# Evaluate weighted tournament orientations using three
# Condorcet methods: Schulze, River, and Ranked Pairs.
# Compare their winners, classify each weight assignment,
# count the resulting categories, and store selected results.

import csv
import sqlite3
from collections import Counter
from itertools import islice

from candidategraph import (
    create_hamiltonian_cycle_graph,
    create_all_orientations,
)
from tournamentsclasses import canonical_form, automorphisms_of
from edgeassignment import edge_list, all_edge_assignments
from condorcetmethods import schulze, river, ranked_pairs,first_divergence, schulze_decisive



# ============================================================
# 1. CONFIGURATION
# ============================================================

CATEGORIES = [
    "Same Winner",
    "Schulze=River",
    "Schulze=Tideman",
    "River=Tideman",
    "Different Winners",
]

CSV_COLUMNS = [
    "Labeling",
    "Tournament",
    "Edge (Winner>Loser:Weight)",
    "Weight",
    "Schulze",
    "River",
    "Tideman",
    "Same Winner",
    "Schulze=River",
    "Schulze=Tideman",
    "River=Tideman",
    "Different Winners",
]

DB_COLUMNS = [
    "labeling", "tournament", "edge", "weight",
    "schulze", "river", "tideman",
    "same_winner", "schulze_river",
    "schulze_tideman", "river_tideman",
    "different_winners", "category",
    "decisive_rt", "decisive_s_river", "decisive_s_tideman",
]

INSERT_SQL = (
    "INSERT INTO results VALUES ("
    + ",".join("?" * len(DB_COLUMNS))
    + ")"
)


# ============================================================
# 2. RESULT CALCULATION AND CLASSIFICATION
# ============================================================

def classify_results(schulze_result, river_result, tideman_result):
    """Categorise the results."""

    if schulze_result == river_result == tideman_result:
        return CATEGORIES[0]

    if schulze_result == river_result:
        return CATEGORIES[1]

    if schulze_result == tideman_result:
        return CATEGORIES[2]

    if river_result == tideman_result:
        return CATEGORIES[3]

    return CATEGORIES[4]


def edge_text(edges, labels):
    """Create redable edges."""

    return ", ".join(
        f"{u}>{v}:{weight}"
        for (u, v), weight in zip(edges, labels)
    )


def yes_no(condition):
    """Convert a Boolean condition to 'yes' or 'no'."""
    return "yes" if condition else "no"


def calculate_results(edges, labels, n):
    """Compute the winners returned by Schulze, River, and Ranked Pairs."""
    schulze_result = schulze(edges, labels, n)
    river_result = river(edges, labels, n)
    tideman_result = ranked_pairs(edges, labels, n)

    return schulze_result, river_result, tideman_result

def decisive_edges(edges, labels, n, s, r, t):
    """Entscheidende Kanten als Text: River vs. Tideman, Schulze vs. River, Schulze vs. Tideman."""

    def schulze_text(other):
        #Nur bei eindeutigen Gewinnern und echter Abweichung sinnvoll
        if s == other:
            return "-"
        if not (isinstance(s, int) and isinstance(other, int)):
            return "multiple winners"

        (edge_w, a), (edge_o, b) = schulze_decisive(edges, labels, n, other)
        return f"{edge_w[0]}>{edge_w[1]}:{a} | {edge_o[0]}>{edge_o[1]}:{b}"

    rt = "-"
    if r != t:
        divergence = first_divergence(edges, labels, n)
        if divergence is not None:
            _, (u, v), weight = divergence
            rt = f"{u}>{v}:{weight}"

    return rt, schulze_text(r), schulze_text(t)

def evaluate_assignment(tournament_number, edges, labels, n):
    """Evaluate one weight assignment and prepare its result row and category."""
    schulze_result, river_result, tideman_result = (
        calculate_results(edges, labels, n)
    )

    rt, s_river, s_tideman = decisive_edges(
        edges, labels, n, schulze_result, river_result, tideman_result)

    category = classify_results(
        schulze_result,
        river_result,
        tideman_result,
    )

    row = {
        "Labeling": labels,
        "Tournament": tournament_number,
        "Edge (Winner>Loser:Weight)": edge_text(
            edges, labels
        ),
        "Weight": "-",
        "Schulze": schulze_result,
        "River": river_result,
        "Tideman": tideman_result,
        "Same Winner": yes_no(
            schulze_result == river_result == tideman_result
        ),
        "Schulze=River": yes_no(
            schulze_result == river_result
        ),
        "Schulze=Tideman": yes_no(
            schulze_result == tideman_result
        ),
        "River=Tideman": yes_no(
            river_result == tideman_result
        ),
        "Different Winners": yes_no(
            len({
                schulze_result,
                river_result,
                tideman_result,
            }) == 3
        ),
        "decisive_rt": rt,
        "decisive_s_river": s_river,
        "decisive_s_tideman": s_tideman,
    
    }

    return row, category


# ============================================================
# 3. EVALUATION AND COUNTING
# ============================================================

def create_labels(form, n, limit=None):
    """Return the directed edges and weight assignments to evaluate."""

    #Find the automorphisms to avoid equivalent weight assignments.
    automorphisms = automorphisms_of(form, n)

    #Extract the directed edges of the canonical tournament.
    edges = edge_list(form, n)

    #Generate the weight assignments that need to be evaluated.
    assignments = all_edge_assignments(
        form, automorphisms, n
    )

    #Optionally restrict the number of assignments for testing.
    if limit is not None:
        assignments = islice(assignments, limit)

    return edges, assignments


def evaluate_tournament(tournament_number, form, n, limit=None, debug=False):
    """Evaluate each weight assignment and yield its result and category."""
    edges, assignments = create_labels(form, n, limit)
    category_counts = Counter()

    for number, label in enumerate(assignments, start=1):
        row, k = evaluate_assignment(tournament_number, edges, label, n)
        category_counts[k] += 1

        # Prüfen, ob eines der Verfahren mehrere Sieger hat
        for method in ["Schulze", "River", "Tideman"]:
            result = row[method]
            if isinstance(result, tuple):
                print(
                    f"Tournament {tournament_number}, "
                    f"Labeling {number}: "
                    f"{method} hat mehrere Sieger -> {result}"
                )
        
        if debug:
            print(f"\nTournament {tournament_number}, Labeling {number}")
            print("Edge:", row["Edge (Winner>Loser:Weight)"])
            print("Weight:", label)
            print("Schulze:", row["Schulze"])
            print("River:", row["River"])
            print("Tideman:", row["Tideman"])
            print("Category:", k)

        yield row, k

    print(
        f"Tournament {tournament_number} done: {sum(category_counts.values())} assignments",
        flush=True,
    )


# ============================================================
# 4. RESULT STORAGE
# ============================================================

def evaluate_csv(
    forms,
    n,
    pfad="table.csv",
    categories_to_save=("Different Winners",),
    limit=None,
    debug=False,
):
    """Count all assignments and write selected categories to a CSV file."""

    total = Counter()
    results_per_tournament = {}

    with open(pfad, "w", newline="", encoding="utf-8-sig") as data:
        writer = csv.DictWriter(
            data,
            fieldnames=CSV_COLUMNS,
            delimiter=";",
        )
        writer.writeheader()

        for tournament_number, form in enumerate(forms, start=1):
            klasse = Counter()

            for row, k in evaluate_tournament(
                tournament_number, form, n, limit, debug
            ):
                klasse[k] += 1

                if k in categories_to_save:
                    writer.writerow(row)

            results_per_tournament[tournament_number] = klasse
            total.update(klasse)

    return total, results_per_tournament

LEGEND = [
    ("labeling", "Gewichte der Kanten in der Reihenfolge der Spalte 'edge'"),
    ("tournament", "Nummer der Turnierklasse (kanonische Form)"),
    ("edge", "Kanten als u>v:Gewicht, u schlägt v; Knoten 0-basiert (0=A, 1=B, 2=C, ...)"),
    ("schulze / river / tideman", "Gewinner des Verfahrens (Knotennummer, Tupel bei Mehrfachgewinnern)"),
    ("category", "Ergebniskategorie des Falls"),
    ("decisive_rt", "Erste Kante (absteigend nach Gewicht), die Ranked Pairs aufnimmt, River aber verwirft; '-' bei gleichem Gewinner"),
    ("decisive_s_river", "Schulze gegen River-Gewinner: 'Engpass Schulze-Weg | Engpass Gegenweg', jeweils u>v:Gewicht; '-' bei gleichem Gewinner"),
    ("decisive_s_tideman", "wie decisive_s_river, aber gegen den Ranked-Pairs-Gewinner"),
]


def write_legend(con):
    """Store the column descriptions in a separate table."""
    con.execute("DROP TABLE IF EXISTS legend")
    con.execute("CREATE TABLE legend (column_name TEXT, description TEXT)")
    con.executemany("INSERT INTO legend VALUES (?, ?)", LEGEND)

def open_database(pfad):
    """Recreate the results table in the SQLite database."""

    con = sqlite3.connect(pfad)

    con.execute("DROP TABLE IF EXISTS results")

    columns = ", ".join(
        f"{name} {'INTEGER' if name == 'tournament' else 'TEXT'}"
        for name in DB_COLUMNS
    )

    con.execute(f"CREATE TABLE results ({columns})")
    write_legend(con)

    return con


def prepare_database_row(row, k):
    """Convert a result dictionary into a row matching the database schema."""

    return [
        str(row["Labeling"]),
        row["Tournament"],
        row["Edge (Winner>Loser:Weight)"],
        row["Weight"],
        str(row["Schulze"]),
        str(row["River"]),
        str(row["Tideman"]),
        row["Same Winner"],
        row["Schulze=River"],
        row["Schulze=Tideman"],
        row["River=Tideman"],
        row["Different Winners"],
        k,
        row["decisive_rt"],
        row["decisive_s_river"],
        row["decisive_s_tideman"],
    ]



def evaluate_db(
    forms,
    n,
    pfad="tournament.db",
    categories_to_save=tuple(CATEGORIES[1:]),
    limit=None,
    debug=False,
):
    """Evaluate all assignments, count categories, and store selected results."""

    con = open_database(pfad)
    total = Counter()
    results_per_tournament = {}

    try:
        for tournament_number, form in enumerate(forms, start=1):
            klasse = Counter()
            batch = []

            for row, k in evaluate_tournament(
                tournament_number, form, n, limit, debug
            ):
                klasse[k] += 1

                if k in categories_to_save:
                    batch.append(prepare_database_row(row, k))

                if len(batch) >= 10000:
                    con.executemany(INSERT_SQL, batch)
                    batch.clear()

            if batch:
                con.executemany(INSERT_SQL, batch)

            con.commit()
            results_per_tournament[tournament_number] = klasse
            total.update(klasse)

        con.execute(
            "CREATE INDEX idx_tournament ON results(tournament)"
        )
        con.execute(
            "CREATE INDEX idx_category ON results(category)"
        )
        con.commit()

    finally:
        con.close()

    return total, results_per_tournament


# ============================================================
# 5. OUTPUT
# ============================================================

def show_category_counts(total, counts_per_tournament):
    """Print category counts for each tournament and for the complete run."""

    print("\nTournament | " + " | ".join(CATEGORIES))

    for tournament_number, category_counts in counts_per_tournament.items():
        value = [str(category_counts[k]) for k in CATEGORIES]
        print(f"{tournament_number} | " + " | ".join(value))

    value = [str(total[k]) for k in CATEGORIES]
    print("total | " + " | ".join(value))


# ============================================================
# 6. HAUPTPROGRAMM
# ============================================================

def main():
    n = 4
    limit = None
    debug = False

    datenbank_pfad = "turniere.db"
    zu_speichernde_kategorien = tuple(CATEGORIES[1:])

    # Turniere erzeugen und nach kanonischen Formen gruppieren.
    orientations = create_all_orientations(
        create_hamiltonian_cycle_graph(n)
    )
    forms = list(canonical_form(orientations))

    # Gesamte Auswertung starten.
    total, counts_per_tournament = evaluate_db(
        forms=forms,
        n=n,
        pfad=datenbank_pfad,
        categories_to_save=zu_speichernde_kategorien,
        limit=limit,
        debug=debug,
    )

    # Zähler anzeigen.
    show_category_counts(total, counts_per_tournament)


    evaluate_db(forms=forms, n=n, pfad="n4_alle.db", categories_to_save=tuple(CATEGORIES))


if __name__ == "__main__":
    main()
