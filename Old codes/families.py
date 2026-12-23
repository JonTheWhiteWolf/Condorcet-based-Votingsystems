"""
families.py  -  Gewichtungsfamilien für n = 4  (Kapitel 5.3.4 und 5.3.5)

WAS DAS PROGRAMM MACHT
----------------------
Es gibt genau ein Turnier mit 4 Kandidaten (A, B, C, D) und 6 Kanten.
Jede Kante bekommt ein eigenes Gewicht (Rang) von 1 bis 6, das ergibt
6! = 720 verschiedene Belegungen. Für jede Belegung berechnen wir den
Gewinner der drei Verfahren (Schulze, River, Ranked Pairs).

Dann fragen wir: Was passiert, wenn man in einer Belegung zwei Kanten mit
aufeinanderfolgenden Rängen (k und k+1) vertauscht?
  - Ändert sich nichts an den drei Gewinnern, ist die Vertauschung "neutral".
  - Ändert sich etwas, "kippt" das Ergebnis.
Belegungen, die sich durch lauter neutrale Vertauschungen ineinander
überführen lassen, bilden zusammen eine FAMILIE.

BEGRIFFE
--------
Belegung   Tupel mit 6 Gewichten, in der Reihenfolge von edge_list:
           A→D, B→A, C→A, C→B, D→B, D→C.  labels[i] = Gewicht der Kante i.
Tripel     Die Gewinner (Schulze, River, Ranked Pairs) einer Belegung.
Typ        I:   Schulze = River  != Ranked Pairs
           II:  Schulze = Ranked Pairs != River
           III: River = Ranked Pairs != Schulze
Familie    Zusammenhängende Gruppe von Belegungen (siehe oben).

AUFBAU DER DATEI (von oben nach unten lesen)
--------------------------------------------
  1. Namen und Beschriftungen
  2. Belegungen erzeugen und auswerten
  3. Vertauschungen benachbarter Ränge
  4. Familien bilden (Union-Find)
  5. Auswertungen: kippende Paare, Übergänge, Grenzgebiete, Regeln
  6. Ausgabe
  7. Hauptprogramm

AUSFÜHREN
---------
    python families.py
"""

from collections import Counter, defaultdict, namedtuple
from math import factorial

from candidategraph import create_hamiltonian_cycle_graph, create_all_orientations
from tournamentsclasses import canonical_form, automorphisms_of, node_name
from edgeassignment import edge_list, all_edge_assignments
from condorcetmethods import schulze, river, ranked_pairs


# Erwartete Häufigkeiten aus der Datenbank (comparedata.py), nur zur Kontrolle.
EXPECTED_TYPES = {
    "alle gleich": 619,
    "Typ I": 45,
    "Typ II": 5,
    "Typ III": 51,
    "alle verschieden": 0,
}

# Alles, was die Analyse berechnet, in einem Objekt:
#   edges     Liste der Kanten (u, v) in der Reihenfolge der Belegung
#   result    Dict: Belegung -> Tripel der Gewinner
#   swaps     Liste aller Vertauschungen (Belegung, andere Belegung, Kantenpaar)
#   families  Liste der Familien, jede Familie ist eine Liste von Belegungen
Analysis = namedtuple("Analysis", "edges result swaps families")


# ============================================================
# 1. NAMEN UND BESCHRIFTUNGEN
# ============================================================

def winner_name(w):
    """2 -> 'C',  (0, 2) -> 'A/C'  (mehrere Gewinner)."""
    if isinstance(w, int):
        return node_name(w)
    return "/".join(node_name(x) for x in w)


def triple_text(triple):
    """(2, 2, 3) -> 'C/C/D'  (Schulze/River/Ranked Pairs)."""
    return "/".join(winner_name(w) for w in triple)


def edge_name(edge):
    """(0, 3) -> 'A→D'."""
    return f"{node_name(edge[0])}→{node_name(edge[1])}"


def deviation_type(triple):
    """Ordnet ein Tripel (Schulze, River, Ranked Pairs) einem Typ zu."""
    s, r, t = triple
    if s == r == t:
        return "alle gleich"
    if s == r:
        return "Typ I"
    if s == t:
        return "Typ II"
    if r == t:
        return "Typ III"
    return "alle verschieden"


# ============================================================
# 2. BELEGUNGEN ERZEUGEN UND AUSWERTEN
# ============================================================

def winners(edges, labels, n):
    """Tripel der Gewinner (Schulze, River, Ranked Pairs) einer Belegung."""
    return (schulze(edges, labels, n),
            river(edges, labels, n),
            ranked_pairs(edges, labels, n))


def load_weightings(form, n):
    """Kanten des Turniers und alle Belegungen (ohne Symmetriereduktion)."""
    edges = edge_list(form, n)
    all_labels = list(all_edge_assignments(form, automorphisms_of(form, n), n))

    # Nur wenn das Turnier keine Symmetrie hat, ist jede der m! Belegungen
    # genau einmal vorhanden. Für n = 5 gilt das nicht für alle Klassen.
    assert len(all_labels) == factorial(len(edges)), \
        "Turnier hat Automorphismen: Vertauschungen müssten kanonisiert werden"

    return edges, all_labels


def evaluate_all(edges, all_labels, n):
    """Dict: Belegung -> Tripel der Gewinner."""
    return {labels: winners(edges, labels, n) for labels in all_labels}


# ============================================================
# 3. VERTAUSCHUNGEN BENACHBARTER RÄNGE
# ============================================================

def swap_ranks(labels, k):
    """
    Vertauscht die Gewichte k und k+1 in einer Belegung.

    Beispiel: swap_ranks((2, 4, 5, 3, 6, 1), 3)
              -> ((2, 3, 5, 4, 6, 1), (3, 1))
    Rückgabe: (neue Belegung, (Position von k, Position von k+1))
    """
    swapped = list(labels)
    i, j = labels.index(k), labels.index(k + 1)
    swapped[i], swapped[j] = swapped[j], swapped[i]
    return tuple(swapped), (i, j)


def collect_swaps(result, m):
    """
    Alle Vertauschungen benachbarter Ränge, jede genau einmal.

    Eintrag: (Belegung, vertauschte Belegung, (Kante i, Kante j) mit i < j).
    Eine Vertauschung ist umkehrbar. Deshalb zählen wir nur Paare mit
    Belegung < vertauschte Belegung, sonst käme jedes Paar doppelt vor.
    """
    swaps = []
    for labels in result:
        for k in range(1, m):
            other, (i, j) = swap_ranks(labels, k)
            if labels < other:
                swaps.append((labels, other, (min(i, j), max(i, j))))
    return swaps


# ============================================================
# 4. FAMILIEN BILDEN (UNION-FIND)
# ============================================================

class UnionFind:
    """
    Verwaltet Gruppen: find(x) liefert den Vertreter der Gruppe von x,
    union(a, b) legt die Gruppen von a und b zusammen.
    """

    def __init__(self, items):
        self.parent = {x: x for x in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]   # Pfad verkürzen
            x = self.parent[x]
        return x

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def find_families(result, swaps):
    """
    Zwei Belegungen gehören zur selben Familie, wenn man sie durch eine
    Kette neutraler Vertauschungen ineinander überführen kann.
    Neutral = die drei Gewinner bleiben gleich.
    Rückgabe: Liste der Familien, größte zuerst.
    """
    groups = UnionFind(result)

    for labels, other, _ in swaps:
        if result[labels] == result[other]:
            groups.union(labels, other)

    families = defaultdict(list)
    for labels in result:
        families[groups.find(labels)].append(labels)

    return sorted(families.values(), key=len, reverse=True)


def analyze(form, n):
    """Führt die ganze Berechnung aus und gibt eine Analysis zurück."""
    edges, all_labels = load_weightings(form, n)
    result = evaluate_all(edges, all_labels, n)
    swaps = collect_swaps(result, len(edges))
    families = find_families(result, swaps)
    return Analysis(edges, result, swaps, families)


# ============================================================
# 5. AUSWERTUNGEN
# ============================================================

def critical_pairs(result, swaps):
    """Kantenpaare, deren Vertauschung das Ergebnis ändert: Paar -> Anzahl."""
    return Counter(pair for labels, other, pair in swaps
                   if result[labels] != result[other])


def transitions(result, swaps):
    """Übergänge zwischen Tripeln: (Tripel, Tripel, Kantenpaar) -> Anzahl."""
    counter = Counter()
    for labels, other, pair in swaps:
        if result[labels] != result[other]:
            a, b = sorted([result[labels], result[other]])
            counter[(a, b, pair)] += 1
    return counter


def border_check(analysis):
    """
    Grenzt jede abweichende Familie an die einheitliche Familie jedes ihrer
    Gewinner? Beispiel: Familie C/C/D grenzt an C/C/C und an D/D/D.
    Rückgabe: Liste (Tripel, Gewinner, grenzt an: True/False).
    """
    _, result, swaps, families = analysis

    family_of = {labels: i for i, fam in enumerate(families) for labels in fam}

    # Welche Familien sind über irgendeine Vertauschung benachbart?
    neighbors = defaultdict(set)
    for labels, other, _ in swaps:
        a, b = family_of[labels], family_of[other]
        if a != b:
            neighbors[a].add(b)
            neighbors[b].add(a)

    # Einheitliche Familie je Gewinner (jeder Gewinner höchstens eine)
    uniform = {}
    for i, fam in enumerate(families):
        triple = result[fam[0]]
        if triple[0] == triple[1] == triple[2]:
            assert triple[0] not in uniform, "zwei einheitliche Familien mit demselben Gewinner"
            uniform[triple[0]] = i

    rows = []
    for i, fam in enumerate(families):
        triple = result[fam[0]]
        if triple[0] == triple[1] == triple[2]:
            continue
        for w in sorted(set(triple)):
            rows.append((triple, w, uniform.get(w) in neighbors[i]))
    return rows


def family_rules(edges, family, all_labels):
    """
    Welche Vergleiche 'Gewicht von Kante i > Gewicht von Kante j' gelten in
    ALLEN Belegungen der Familie? Und wie viele Belegungen insgesamt
    erfüllen diese Vergleiche (gleich der Familiengröße = Regel ist exakt)?
    """
    m = len(edges)
    pairs = [(i, j) for i in range(m) for j in range(m)
             if i != j and all(l[i] > l[j] for l in family)]
    matching = [l for l in all_labels if all(l[i] > l[j] for i, j in pairs)]
    return pairs, len(matching)


def reduce_pairs(pairs, m):
    """Transitive Reduktion: lässt Vergleiche weg, die aus anderen folgen."""
    s = set(pairs)
    return sorted((i, j) for (i, j) in s
                  if not any((i, k) in s and (k, j) in s for k in range(m)))


def extra_members(family, pairs, all_labels, result):
    """Belegungen, die die Regel erfüllen, aber nicht zur Familie gehören."""
    members = set(family)
    extra = [l for l in all_labels
             if l not in members and all(l[i] > l[j] for i, j in pairs)]
    return Counter(result[l] for l in extra)


# ============================================================
# 6. AUSGABE
# ============================================================

def section(nr, title, question, why, how_to_read):
    """Kopf vor jeder Tabelle: wofür sie steht und wie man sie liest."""
    print("\n" + "=" * 70)
    print(f"{nr}. {title}")
    print("=" * 70)
    print(f"Frage:     {question}")
    print(f"Warum:     {why}")
    print(f"Lesehilfe: {how_to_read}\n")


def finding(text):
    print(f"\n-> Befund: {text}")


def print_overview(a):
    section(1, "Überblick und Kontrollen",
            "Wie viele Belegungen, Vertauschungen und Familien gibt es?",
            "Diese Zahlen müssen stimmen, bevor man etwas daraus folgert.",
            "Erwartet: 720 Belegungen, 1800 Vertauschungen (720 * 5 / 2).")
    print(f"Belegungen:       {len(a.result)}")
    print(f"Vertauschungen:   {len(a.swaps)}")
    print(f"Familien:         {len(a.families)}")
    print(f"Verschiedene Tripel: {len(set(a.result.values()))}")

    finding("Familien und Tripel sind gleich viele, also bildet jedes Tripel "
            "genau eine Familie."
            if len(a.families) == len(set(a.result.values()))
            else "Es gibt mehr Familien als Tripel: ein Tripel zerfällt in "
                 "mehrere nicht verbundene Familien.")


def print_type_check(a):
    section(2, "Typen der Belegungen",
            "Wie viele Belegungen gehören zu welchem Typ?",
            "Vergleich mit comparedata.py (Datenbank) deckt Fehler sofort auf.",
            "Spalte 'Datenbank' ist der erwartete Wert.")
    counts = Counter(deviation_type(t) for t in a.result.values())
    for name, expected in EXPECTED_TYPES.items():
        flag = "ok" if counts[name] == expected else "ABWEICHUNG"
        print(f"{name:18s} {counts[name]:4d}   Datenbank: {expected:4d}   {flag}")


def print_families(a):
    section(3, "Alle Familien",
            "Welche Familien gibt es und wie groß sind sie?",
            "Das ist die Klassifikation der 720 Belegungen für Kapitel 5.3.4.",
            "Tripel = Schulze/River/Ranked Pairs. Beispiel = eine Belegung der Familie.")
    for fam in a.families:
        triple = a.result[fam[0]]
        print(f"{len(fam):4d} Fälle  {triple_text(triple)}  "
              f"({deviation_type(triple)})  Beispiel: {fam[0]}")


def print_critical(a):
    section(4, "Kippende Kantenpaare",
            "Bei welchen Kantenpaaren ändert die Vertauschung das Ergebnis?",
            "Zeigt, welche Kanten für Abweichungen entscheidend sind.",
            "Zahl = verschiedene kippende Vertauschungen (jede einmal gezählt).")
    pairs = critical_pairs(a.result, a.swaps)
    for (i, j), count in pairs.most_common():
        print(f"{count:4d}  {edge_name(a.edges[i])} <-> {edge_name(a.edges[j])}")
    finding(f"{sum(pairs.values())} kippende Vertauschungen auf {len(pairs)} Kantenpaaren.")


def print_transitions(a):
    section(5, "Übergänge zwischen Ergebnissen",
            "Zwischen welchen Tripeln wechselt das Ergebnis, und über welches Kantenpaar?",
            "Zeigt, welche Familien aneinander grenzen.",
            "Zeile = Tripel A <-> Tripel B, via Kantenpaar.")
    for (x, y, (i, j)), count in transitions(a.result, a.swaps).most_common():
        print(f"{count:4d}  {triple_text(x)} <-> {triple_text(y)}   "
              f"via {edge_name(a.edges[i])} <-> {edge_name(a.edges[j])}")


def print_border(a):
    section(6, "Grenzgebiete",
            "Grenzt jede abweichende Familie an die einheitlichen Familien ihrer Gewinner?",
            "Prüft die Vermutung, dass Abweichungen zwischen Konsensgebieten liegen.",
            "ja = mindestens eine Vertauschung führt in die einheitliche Familie.")
    rows = border_check(a)
    for triple, w, ok in rows:
        print(f"{triple_text(triple)} grenzt an "
              f"{triple_text((w, w, w))}: {'ja' if ok else 'NEIN'}")
    finding(f"{sum(ok for _, _, ok in rows)} von {len(rows)} Prüfungen bestätigt.")


def print_rules(a):
    section(7, "Regeln je Familie",
            "Welche Gewichtsvergleiche gelten in jeder Belegung der Familie?",
            "Eine kurze Regel beschreibt die Familie ohne Aufzählung (Kapitel 5.3.5).",
            "'X > Y' heißt: Gewicht von X ist größer als Gewicht von Y. "
            "Exakt = keine fremde Belegung erfüllt die Regel.")
    all_labels = list(a.result)
    m = len(a.edges)
    for fam in a.families:
        triple = a.result[fam[0]]
        pairs, matching = family_rules(a.edges, fam, all_labels)
        short = reduce_pairs(pairs, m)
        exact = "exakt" if matching == len(fam) else f"nicht exakt ({matching} statt {len(fam)})"

        print(f"\n{triple_text(triple)}  ({len(fam)} Fälle, Regel {exact})")
        print("  " + (", ".join(f"{edge_name(a.edges[i])} > {edge_name(a.edges[j])}"
                                for i, j in short) or "(keine gemeinsame Regel)"))

        if matching != len(fam):
            for other_triple, count in extra_members(fam, pairs, all_labels, a.result).most_common():
                print(f"  zusätzlich erfüllt von {count} Fällen mit {triple_text(other_triple)}")


# ============================================================
# 7. HAUPTPROGRAMM
# ============================================================

def main():
    n = 4
    form = list(canonical_form(
        create_all_orientations(create_hamiltonian_cycle_graph(n))))[0]

    a = analyze(form, n)

    print_overview(a)
    print_type_check(a)
    print_families(a)
    print_critical(a)
    print_transitions(a)
    print_border(a)
    print_rules(a)


if __name__ == "__main__":
    main()