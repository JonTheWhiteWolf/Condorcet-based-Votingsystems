"""
edgeassignment.py
=================

What it does:
    Lists the edges of a tournament and generates every way to give the m
    edges the distinct weights 1, 2, ..., m ("weightings"), where weightings
    that only differ by a symmetry of the tournament are generated once.

Why it is needed:
    The study evaluates every weighted tournament exactly once. A tournament
    with m edges has m! weightings (6! = 720 for n = 4, 10! = 3,628,800 for
    n = 5). If the tournament has a symmetry group of size |Aut|, then
    |Aut| weightings describe the same weighted tournament, so only
    m! / |Aut| of them are kept. These counts are the denominators of all
    percentages in the thesis (total for n = 5: 16,450,560).

What we hope to learn:
    The complete, duplicate-free list of weightings of every tournament
    class. The demonstration at the bottom prints how many there are.

Inputs:
    A canonical form (see tournamentsclasses.py), its automorphisms and n.

Outputs:
    - edge_list: list of directed edges (u, v) ("u beats v")
    - all_edge_assignments: generator of weightings. A weighting is a tuple
      "labels" with labels[k] = weight of edge number k of edge_list().

Conventions:
    The position k in a weighting always refers to edge number k of
    edge_list(form, n). For n = 4 this is: 0 A->D, 1 B->A, 2 C->A, 3 C->B,
    4 D->B, 5 D->C. A larger weight means a stronger victory.

How to run:
    python edgeassignment.py   (counts the weightings per class)
"""

from itertools import permutations

from candidategraph import create_hamiltonian_cycle_graph, create_all_orientations
from tournamentsclasses import canonical_form, automorphisms_of, edge_orbits
from reporting import print_program_header, print_finding


# ============================================================
# 1. EDGES AND SYMMETRIES ON EDGES
# ============================================================

def edge_list(form, n, debug=False):
    """
    Purpose:
        List all directed edges of a tournament.

    Inputs:
        form: Canonical form (flat tuple of length n*n).
        n: Number of nodes.
        debug: True prints every edge that is found.

    Returns:
        List of (u, v) tuples ("u beats v"), ordered by u, then v.
    """
    edges = []

    for i in range(n):
        for j in range(n):
            position = i * n + j

            if form[position] == 1:
                edges.append((i, j))

                if debug:
                    print(f"Index {position}: edge {i}->{j}")

    return edges


def edge_map(edges, perm, debug=False):
    """
    Purpose:
        Describe what a node permutation does to the edge numbers.

    Inputs:
        edges: Edge list from edge_list().
        perm: Node permutation (tuple), usually an automorphism.
        debug: True prints where every edge is sent.

    Returns:
        List "mapping" where mapping[k] is the number of the edge that edge
        k is sent to.
    """
    # Position of every edge in the edge list
    index = {}
    for k, edge in enumerate(edges):
        index[edge] = k

    mapping = []

    for k, (i, j) in enumerate(edges):
        image_edge = (perm[i], perm[j])
        image_index = index[image_edge]

        mapping.append(image_index)

        if debug:
            print(f"Edge {k}: {i}->{j} is sent to edge number {image_index}")

    return mapping


# ============================================================
# 2. CANONICAL WEIGHTINGS
# ============================================================

def canonical_labels(labels, maps, debug=False):
    """
    Purpose:
        Find the smallest weighting that is equivalent to the given one
        under the symmetries in "maps".

    Inputs:
        labels: Weighting (tuple, labels[k] = weight of edge k).
        maps: List of edge mappings from edge_map().
        debug: True prints every comparison.

    Returns:
        The lexicographically smallest equivalent weighting (tuple).
    """
    smallest = tuple(labels)

    if debug:
        print("Weighting at the beginning:", smallest)

    for mapping in maps:
        # Move the weight of edge k to the edge that k is mapped to
        reordered = [0] * len(labels)

        for k, number in enumerate(labels):
            reordered[mapping[k]] = number

        reordered = tuple(reordered)

        if debug:
            print("Mapping:", mapping)
            print("New weighting:", reordered)
            print("Is it smaller?", reordered < smallest)

        if reordered < smallest:
            smallest = reordered

    if debug:
        print("Canonical weighting:", smallest)

    return smallest


def all_edge_assignments(form, auts, n, debug=False):
    """
    Purpose:
        Generate every weighting of the tournament once, up to symmetry.

        Idea: weight 1 is put on one representative edge of an edge orbit
        and the weights 2..m are permuted over the other edges. If a
        non-trivial symmetry keeps that edge fixed, only the smallest
        weighting of each equivalence class is kept.

    Inputs:
        form: Canonical form (flat tuple of length n*n).
        auts: Automorphisms of the form (from automorphisms_of()).
        n: Number of nodes.
        debug: True prints the orbits, candidates and rejected weightings.

    Returns:
        Generator of weightings (tuples of length m). For |Aut| = 1 it
        yields m! weightings, in general m! / |Aut|.
    """
    edges = edge_list(form, n)
    index = {edge: k for k, edge in enumerate(edges)}

    m = len(edges)
    identity = tuple(range(n))

    for orbit in edge_orbits(form, auts, n):
        representative_edge = orbit[0]
        representative = index[representative_edge]

        u, v = representative_edge

        if debug:
            print("\nEdge orbit:", orbit)
            print("Representative:", representative_edge)

        # Symmetries (other than the identity) that keep u and v in place
        stabilizer_maps = []

        for aut in auts:
            if aut != identity and aut[u] == u and aut[v] == v:
                stabilizer_maps.append(edge_map(edges, aut))

        if debug:
            print("Number of non-trivial stabilizer elements:",
                  len(stabilizer_maps))

        # All edge numbers except the representative
        other = [k for k in range(m) if k != representative]

        # The representative gets weight 1, the others get 2..m in any order
        for rest in permutations(range(2, m + 1)):
            labels = [0] * m
            labels[representative] = 1

            for k, weight in zip(other, rest):
                labels[k] = weight

            labels = tuple(labels)

            # Without a stabilizer every weighting is already canonical
            if not stabilizer_maps:
                yield labels
                continue

            canonical = canonical_labels(labels, stabilizer_maps)

            if debug:
                print("Candidate:", labels)
                print("Canonical weighting:", canonical)

            if canonical == labels:
                if debug:
                    print("Keep:", labels)

                yield labels
            elif debug:
                print("Discard: an equivalent smaller weighting exists")


# ============================================================
# 3. MAIN PROGRAM
# ============================================================

def main():
    """
    Purpose:
        For every tournament class print |Aut|, the edges and the number of
        weightings, and compare it with the expected value m! / |Aut|.

    Inputs:
        None (n is set inside the function).

    Returns:
        Nothing (prints to the screen).

    Editable:
        n = 4 runs in seconds. n = 5 enumerates 16,450,560 weightings in
        total and takes several minutes.
    """
    n = 4

    print_program_header(
        "edgeassignment.py",
        "Generates all weightings (distinct weights 1..m on the m edges) of "
        "every tournament class, merging weightings that differ by a symmetry.",
        "Each weighted tournament must be evaluated exactly once; the counts "
        "are the denominators of all percentages in the thesis.",
        "Check that the number of weightings equals m! / |Aut| "
        "(720 for n = 4; 16,450,560 in total for n = 5).",
    )

    canonical_forms = canonical_form(
        create_all_orientations(create_hamiltonian_cycle_graph(n))
    )

    total = 0

    for number, form in enumerate(canonical_forms, start=1):
        auts = automorphisms_of(form, n)
        edges = edge_list(form, n)
        m = len(edges)

        # Factorial of m, computed without importing math
        factorial_m = 1
        for factor in range(2, m + 1):
            factorial_m *= factor

        expected = factorial_m // len(auts)
        count = sum(1 for _ in all_edge_assignments(form, auts, n))
        total += count

        print(f"\n--- Class {number} ---")
        print(f"Edges (position k = edge number k): {edges}")
        print(f"|Aut| = {len(auts)}, edge orbits: {edge_orbits(form, auts, n)}")
        print(f"Weightings generated: {count:,}   expected m!/|Aut| = {expected:,}   "
              f"{'ok' if count == expected else 'MISMATCH'}")

    print_finding(f"{total:,} weighted tournaments in total for n = {n}.")


if __name__ == "__main__":
    main()
