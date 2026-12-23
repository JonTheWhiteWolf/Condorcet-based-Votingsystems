"""
families.py
===========

What it does:
    For the only strongly connected tournament with 4 candidates (6 edges)
    it takes all 6! = 720 weightings, computes the winners of Schulze, River
    and Ranked Pairs, and then asks: what happens if two edges with
    consecutive weights k and k+1 swap their weights?
        - If the three winners stay the same, the swap is "neutral".
        - If something changes, the swap "tips" the result.
    Weightings that can be turned into each other by neutral swaps form one
    FAMILY.

Why it is needed:
    Counting deviations (comparedata.py) says how often the methods differ.
    Families say WHEN: they group the 720 weightings into a few regions in
    which the outcome is the same, and the borders between the regions show
    which comparisons of edge weights decide the outcome (Chapter 5.3.6 of
    the thesis).

What we hope to learn:
    1. How many families exist, and how large are they?
    2. Does every deviating family border the "everybody agrees" family of
       each of its winners (deviations lie between consensus regions)?
    3. Which pairs of edges tip the result when their weights are swapped?
    4. Can each family be described by a few comparisons "weight of edge X
       is larger than weight of edge Y" (a family rule), and is that rule
       exact?

Terms:
    Weighting   Tuple of 6 weights in the order of edge_list():
                A->D, B->A, C->A, C->B, D->B, D->C. labels[i] = weight of
                edge i; a larger weight means a stronger victory.
    Triple      The winners (Schulze, River, Ranked Pairs) of a weighting,
                for example (2, 2, 3) = C/C/D.
    Type        I:   Schulze = River        != Ranked Pairs
                II:  Schulze = Ranked Pairs != River
                III: River   = Ranked Pairs != Schulze
    Family      Connected group of weightings (see above). By construction
                all members of a family have the same triple. It is a
                finding, not a definition, that every triple forms exactly
                one family.

Inputs:
    None. The tournament and its weightings are generated from
    candidategraph.py, tournamentsclasses.py and edgeassignment.py. The
    methods come from condorcetmethods.py.

Outputs:
    Seven report sections on the screen (see the main program).

Structure of this file (read from top to bottom):
    1. Names and labels
    2. Generate and evaluate the weightings
    3. Swaps of neighbouring weights
    4. Build the families (union-find)
    5. Analyses: tipping pairs, transitions, borders, rules
    6. Output
    7. Main program

How to run:
    python families.py
"""

from collections import Counter, defaultdict, namedtuple
from math import factorial

from candidategraph import create_hamiltonian_cycle_graph, create_all_orientations
from tournamentsclasses import canonical_form, automorphisms_of
from tournamentsclasses import winner_name, edge_name
from edgeassignment import edge_list, all_edge_assignments
from condorcetmethods import schulze, river, ranked_pairs, deviation_type
from reporting import print_program_header, print_section, print_finding


# Counts from the database (comparedata.py), only used as a control.
EXPECTED_TYPES = {
    "all equal": 619,
    "Type I": 45,
    "Type II": 5,
    "Type III": 51,
    "all different": 0,
}

# Everything the analysis computes, in one object:
#   edges     list of edges (u, v) in the order of the weighting
#   result    dict: weighting -> triple of winners
#   swaps     list of all swaps (weighting, swapped weighting, edge pair)
#   families  list of families; each family is a list of weightings
Analysis = namedtuple("Analysis", "edges result swaps families")


# ============================================================
# 1. NAMES AND LABELS
# ============================================================

def triple_text(triple):
    """
    Purpose:
        Write a triple of winners as letters.

    Inputs:
        triple: (Schulze winner, River winner, Ranked Pairs winner).

    Returns:
        (2, 2, 3) -> 'C/C/D'.
    """
    return "/".join(winner_name(w) for w in triple)


# ============================================================
# 2. GENERATE AND EVALUATE THE WEIGHTINGS
# ============================================================

def winners(edges, labels, n):
    """
    Purpose:
        Winners of the three methods for one weighting.

    Inputs:
        edges: Edge list. labels: Weighting. n: Number of nodes.

    Returns:
        Triple (Schulze, River, Ranked Pairs).
    """
    return (schulze(edges, labels, n),
            river(edges, labels, n),
            ranked_pairs(edges, labels, n))


def load_weightings(form, n):
    """
    Purpose:
        Edges of the tournament and all its weightings.

    Inputs:
        form: Canonical form of a tournament class. n: Number of nodes.

    Returns:
        (edges, list of all m! weightings).
        Stops with an error if the tournament has symmetries (the swap
        analysis below would then have to be done on canonical weightings).
    """
    edges = edge_list(form, n)
    all_labels = list(all_edge_assignments(form, automorphisms_of(form, n), n))

    # Only without symmetry is each of the m! weightings present exactly
    # once. For n = 5 this does not hold for every class.
    assert len(all_labels) == factorial(len(edges)), \
        "The tournament has automorphisms: swaps would have to be canonicalised"

    return edges, all_labels


def evaluate_all(edges, all_labels, n):
    """
    Purpose:
        Compute the triple of winners for every weighting.

    Inputs:
        edges: Edge list. all_labels: All weightings. n: Number of nodes.

    Returns:
        Dict {weighting: triple of winners}.
    """
    return {labels: winners(edges, labels, n) for labels in all_labels}


# ============================================================
# 3. SWAPS OF NEIGHBOURING WEIGHTS
# ============================================================

def swap_ranks(labels, k):
    """
    Purpose:
        Swap the weights k and k+1 in a weighting.

    Inputs:
        labels: Weighting (tuple). k: The smaller of the two weights.

    Returns:
        (new weighting, (position of k, position of k+1)).
        Example: swap_ranks((2, 4, 5, 3, 6, 1), 3)
                 -> ((2, 3, 5, 4, 6, 1), (3, 1)).
    """
    swapped = list(labels)
    i, j = labels.index(k), labels.index(k + 1)
    swapped[i], swapped[j] = swapped[j], swapped[i]
    return tuple(swapped), (i, j)


def collect_swaps(result, m):
    """
    Purpose:
        List all swaps of neighbouring weights, each exactly once.
        A swap can be undone by the same swap, so only pairs with
        weighting < swapped weighting are kept; otherwise every pair would
        appear twice.

    Inputs:
        result: Dict of all weightings (keys are used). m: Number of edges.

    Returns:
        List of (weighting, swapped weighting, (edge i, edge j)) with i < j.
        For n = 4 there are 720 * 5 / 2 = 1800 entries.
    """
    swaps = []
    for labels in result:
        for k in range(1, m):
            other, (i, j) = swap_ranks(labels, k)
            if labels < other:
                swaps.append((labels, other, (min(i, j), max(i, j))))
    return swaps


# ============================================================
# 4. BUILD THE FAMILIES (UNION-FIND)
# ============================================================

class UnionFind:
    """
    Keeps track of groups: find(x) returns the representative of the group
    of x, union(a, b) merges the groups of a and b.
    """

    def __init__(self, items):
        self.parent = {x: x for x in items}

    def find(self, x):
        while self.parent[x] != x:
            # Shorten the path for faster later look-ups
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def find_families(result, swaps):
    """
    Purpose:
        Two weightings belong to the same family if a chain of neutral
        swaps (all three winners unchanged) leads from one to the other.

    Inputs:
        result: Dict {weighting: triple}. swaps: List from collect_swaps().

    Returns:
        List of families (each a list of weightings), largest first.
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
    """
    Purpose:
        Run the whole computation (weightings, winners, swaps, families).

    Inputs:
        form: Canonical form of a tournament class. n: Number of nodes.

    Returns:
        An Analysis object.
    """
    edges, all_labels = load_weightings(form, n)
    result = evaluate_all(edges, all_labels, n)
    swaps = collect_swaps(result, len(edges))
    families = find_families(result, swaps)
    return Analysis(edges, result, swaps, families)


# ============================================================
# 5. ANALYSES
# ============================================================

def critical_pairs(result, swaps):
    """
    Purpose:
        Find the edge pairs whose weight swap changes the result.

    Inputs:
        result: Dict {weighting: triple}. swaps: List from collect_swaps().

    Returns:
        Counter {(edge i, edge j): number of tipping swaps}.
    """
    return Counter(pair for labels, other, pair in swaps
                   if result[labels] != result[other])


def transitions(result, swaps):
    """
    Purpose:
        Count between which triples the result changes, and over which
        edge pair.

    Inputs:
        result: Dict {weighting: triple}. swaps: List from collect_swaps().

    Returns:
        Counter {(triple a, triple b, edge pair): number of swaps}.
    """
    counter = Counter()
    for labels, other, pair in swaps:
        if result[labels] != result[other]:
            a, b = sorted([result[labels], result[other]])
            counter[(a, b, pair)] += 1
    return counter


def border_check(analysis):
    """
    Purpose:
        Test whether every deviating family borders the uniform family
        (all three winners equal) of each of its winners. Example: the
        family C/C/D must border C/C/C and D/D/D.

    Inputs:
        analysis: An Analysis object.

    Returns:
        List of (triple, winner, borders: True/False).
    """
    _, result, swaps, families = analysis

    family_of = {labels: i for i, fam in enumerate(families) for labels in fam}

    # Which families are neighbours through at least one swap?
    neighbors = defaultdict(set)
    for labels, other, _ in swaps:
        a, b = family_of[labels], family_of[other]
        if a != b:
            neighbors[a].add(b)
            neighbors[b].add(a)

    # The uniform family of each winner (at most one per winner)
    uniform = {}
    for i, fam in enumerate(families):
        triple = result[fam[0]]
        if triple[0] == triple[1] == triple[2]:
            assert triple[0] not in uniform, "two uniform families with the same winner"
            uniform[triple[0]] = i

    rows = []
    for i, fam in enumerate(families):
        triple = result[fam[0]]
        if triple[0] == triple[1] == triple[2]:
            continue
        for winner in sorted(set(triple)):
            rows.append((triple, winner, uniform.get(winner) in neighbors[i]))
    return rows


def family_rules(edges, family, all_labels):
    """
    Purpose:
        Find the comparisons "weight of edge i > weight of edge j" that hold
        in ALL weightings of the family, and count how many weightings in
        total satisfy them.

    Inputs:
        edges: Edge list. family: List of weightings.
        all_labels: All weightings.

    Returns:
        (list of pairs (i, j), number of weightings that satisfy all pairs).
        If that number equals the family size the rule is exact.
    """
    m = len(edges)
    pairs = [(i, j) for i in range(m) for j in range(m)
             if i != j and all(w[i] > w[j] for w in family)]
    matching = [w for w in all_labels if all(w[i] > w[j] for i, j in pairs)]
    return pairs, len(matching)


def reduce_pairs(pairs, m):
    """
    Purpose:
        Transitive reduction: drop comparisons that follow from others
        (i > k and k > j already imply i > j).

    Inputs:
        pairs: List of (i, j). m: Number of edges.

    Returns:
        Sorted list of the remaining pairs.
    """
    pair_set = set(pairs)
    return sorted((i, j) for (i, j) in pair_set
                  if not any((i, k) in pair_set and (k, j) in pair_set
                             for k in range(m)))


def extra_members(family, pairs, all_labels, result):
    """
    Purpose:
        Find the weightings that satisfy the rule but are not in the family
        (they show why a rule is not exact).

    Inputs:
        family: List of weightings. pairs: The rule (list of (i, j)).
        all_labels: All weightings. result: Dict {weighting: triple}.

    Returns:
        Counter {triple: number of foreign weightings with that triple}.
    """
    members = set(family)
    extra = [w for w in all_labels
             if w not in members and all(w[i] > w[j] for i, j in pairs)]
    return Counter(result[w] for w in extra)


# ============================================================
# 6. OUTPUT
# ============================================================

def print_overview(a):
    """Section 1: basic counts and the check 'one family per triple'."""
    print_section(
        1, "Overview and checks",
        "How many weightings, swaps and families are there?",
        "These numbers must be right before anything is concluded from them.",
        "Expected: 720 weightings and 1800 swaps (720 * 5 / 2).",
    )
    print(f"Weightings:      {len(a.result)}")
    print(f"Swaps:           {len(a.swaps)}")
    print(f"Families:        {len(a.families)}")
    print(f"Different triples: {len(set(a.result.values()))}")

    if len(a.families) == len(set(a.result.values())):
        print_finding("There are as many families as triples, so every "
                      "triple forms exactly one family.")
    else:
        print_finding("There are more families than triples: some triple "
                      "splits into several unconnected families.")


def print_type_check(a):
    """Section 2: number of weightings per type, compared with the database."""
    print_section(
        2, "Types of the weightings",
        "How many weightings belong to which type?",
        "A comparison with the database of comparedata.py reveals mistakes "
        "immediately.",
        "'Database' is the expected value.",
    )
    counts = Counter(deviation_type(t) for t in a.result.values())
    all_ok = True
    for name, expected in EXPECTED_TYPES.items():
        ok = counts[name] == expected
        all_ok = all_ok and ok
        print(f"{name:14s} {counts[name]:4d}   database: {expected:4d}   "
              f"{'ok' if ok else 'MISMATCH'}")
    print_finding("All counts match the database." if all_ok
                  else "Some counts differ from the database: check the code.")


def print_families(a):
    """Section 3: all families with size and example."""
    print_section(
        3, "All families",
        "Which families exist and how large are they?",
        "This classifies the 720 weightings (Chapter 5.3.6).",
        "Triple = Schulze/River/Ranked Pairs winner. Example = one weighting "
        "of the family (weights in the order A->D, B->A, C->A, C->B, D->B, D->C).",
    )
    for fam in a.families:
        triple = a.result[fam[0]]
        print(f"{len(fam):4d} cases  {triple_text(triple)}  "
              f"({deviation_type(triple)})  example: {fam[0]}")

    deviating = [f for f in a.families
                 if deviation_type(a.result[f[0]]) != "all equal"]
    print_finding(f"{len(a.families)} families: "
                  f"{len(a.families) - len(deviating)} uniform and "
                  f"{len(deviating)} deviating, together "
                  f"{sum(len(f) for f in deviating)} deviating weightings.")


def print_critical(a):
    """Section 4: edge pairs whose swap tips the result."""
    print_section(
        4, "Tipping edge pairs",
        "For which pairs of edges does swapping the weights change the result?",
        "Shows which edges matter for the deviations.",
        "Number = distinct tipping swaps (each counted once).",
    )
    pairs = critical_pairs(a.result, a.swaps)
    for (i, j), count in pairs.most_common():
        print(f"{count:4d}  {edge_name(a.edges[i])} <-> {edge_name(a.edges[j])}")
    print_finding(f"{sum(pairs.values())} tipping swaps on {len(pairs)} edge pairs.")


def print_transitions(a):
    """Section 5: between which triples the result changes."""
    print_section(
        5, "Transitions between results",
        "Between which triples does the result change, and via which pair "
        "of edges?",
        "Shows which families are neighbours.",
        "Row = triple A <-> triple B, via edge pair.",
    )
    for (x, y, (i, j)), count in transitions(a.result, a.swaps).most_common():
        print(f"{count:4d}  {triple_text(x)} <-> {triple_text(y)}   "
              f"via {edge_name(a.edges[i])} <-> {edge_name(a.edges[j])}")


def print_border(a):
    """Section 6: do deviating families border the uniform families?"""
    print_section(
        6, "Border regions",
        "Does every deviating family border the uniform family of each of "
        "its winners?",
        "Tests the idea that deviations lie between consensus regions.",
        "yes = at least one swap leads into the uniform family.",
    )
    rows = border_check(a)
    for triple, winner, ok in rows:
        print(f"{triple_text(triple)} borders "
              f"{triple_text((winner, winner, winner))}: {'yes' if ok else 'NO'}")
    print_finding(f"{sum(ok for _, _, ok in rows)} of {len(rows)} checks confirmed.")


def print_rules(a):
    """Section 7: a short rule for every family and whether it is exact."""
    print_section(
        7, "Rules per family",
        "Which comparisons of edge weights hold in every weighting of the "
        "family?",
        "A short rule describes a family without listing its members "
        "(Chapter 5.3.6).",
        "'X > Y' means the weight of X is larger than the weight of Y. "
        "Exact = no weighting outside the family satisfies the rule.",
    )
    all_labels = list(a.result)
    m = len(a.edges)
    exact_count = 0
    deviating_count = 0

    for fam in a.families:
        triple = a.result[fam[0]]
        pairs, matching = family_rules(a.edges, fam, all_labels)
        short = reduce_pairs(pairs, m)
        is_exact = matching == len(fam)
        exact = "exact" if is_exact else f"not exact ({matching} instead of {len(fam)})"

        if deviation_type(triple) != "all equal":
            deviating_count += 1
            exact_count += is_exact

        print(f"\n{triple_text(triple)}  ({len(fam)} cases, rule {exact})")
        print("  " + (", ".join(f"{edge_name(a.edges[i])} > {edge_name(a.edges[j])}"
                                for i, j in short) or "(no common rule)"))

        if not is_exact:
            for other_triple, count in extra_members(fam, pairs, all_labels, a.result).most_common():
                print(f"  also satisfied by {count} cases with {triple_text(other_triple)}")

    print_finding(f"{exact_count} of {deviating_count} deviating families have "
                  f"an exact rule.")


# ============================================================
# 7. MAIN PROGRAM
# ============================================================

def main():
    """
    Purpose:
        Run the family analysis for n = 4 and print all report sections.

    Inputs:
        None.

    Returns:
        Nothing.
    """
    n = 4

    print_program_header(
        "families.py",
        "Takes all 720 weightings of the n = 4 tournament, swaps neighbouring "
        "weights and groups weightings that keep the same winners into "
        "families.",
        "Families show WHEN the methods deviate: which regions of weight "
        "orders give which result, and where the borders run (Chapter 5.3.6).",
        "Number and size of families, border regions, tipping edge pairs "
        "and short rules that describe each family.",
    )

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
