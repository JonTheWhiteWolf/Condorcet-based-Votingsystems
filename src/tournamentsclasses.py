"""
tournamentsclasses.py
=====================

What it does:
    Merges isomorphic tournaments into classes (canonical forms), finds the
    symmetries (automorphisms) of every class, groups nodes and edges into
    orbits, and draws the classes. It also contains the small naming and
    layout helpers that all other scripts use (node_name, winner_name, ...).

Why it is needed:
    candidategraph.py creates 4 (n = 4) or 32 (n = 5) orientations, but many
    of them are the same tournament with renamed candidates. Counting each
    tournament once is necessary for correct percentages. The automorphism
    group |Aut| also decides how many different weightings a class has
    (m! / |Aut|), see edgeassignment.py.

What we hope to learn:
    How many non-isomorphic strongly connected tournaments exist
    (1 for n = 4, 6 for n = 5) and which symmetries each of them has.

Inputs:
    A list of adjacency matrices from candidategraph.py.

Outputs:
    - canonical_form: dict {canonical form: list of its orientations}
    - automorphisms, node orbits, edge orbits per canonical form
    - pictures of the classes

Conventions used in all scripts:
    A "form" is a flat tuple of length n*n with the row-major adjacency
    matrix. form[i * n + j] == 1 means "candidate i beats candidate j".
    Candidates 0, 1, 2, 3, ... are shown as A, B, C, D, ...

How to run:
    python tournamentsclasses.py   (prints the classes for n = 4 and shows
                                    a picture)
"""

from itertools import permutations

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from candidategraph import create_hamiltonian_cycle_graph
from candidategraph import create_all_orientations
from reporting import print_program_header, print_finding


# ============================================================
# 1. CLASSES AND SYMMETRIES
# ============================================================

def canonical_form(orientations):
    """
    Purpose:
        Group isomorphic orientations. For every orientation all node
        permutations are tried and the lexicographically smallest resulting
        matrix is the canonical form of its class.

    Inputs:
        orientations: List of adjacency matrices (lists of lists).

    Returns:
        Dict {canonical form: list of the orientations in that class}.
        The canonical form is a flat tuple of length n*n (row by row).
        Example key for n = 2 would look like (0, 1, 0, 0).
    """
    canonical_forms = {}

    for orientation in orientations:
        n = len(orientation)

        min_form = None
        for perm in permutations(range(n)):
            # Relabel the nodes with the permutation (rows before columns)
            permuted = tuple(
                orientation[perm[i]][perm[j]]
                for i in range(n) for j in range(n)
            )

            if min_form is None or permuted < min_form:
                min_form = permuted

        if min_form not in canonical_forms:
            canonical_forms[min_form] = []

        canonical_forms[min_form].append(orientation)

    return canonical_forms


def automorphisms_of(form, n):
    """
    Purpose:
        Find all symmetries of a tournament: node permutations that map
        every edge onto an edge (the tournament looks the same afterwards).

    Inputs:
        form: Canonical form (flat tuple of length n*n).
        n: Number of nodes.

    Returns:
        List of permutation tuples. The identity (0, 1, ..., n-1) is always
        included, so |Aut| = 1 means "no non-trivial symmetry".
    """
    auts = []

    for perm in permutations(range(n)):
        permuted = tuple(
            form[perm[i] * n + perm[j]]
            for i in range(n) for j in range(n)
        )

        if permuted == form:
            auts.append(perm)

    return auts


def node_orbits(auts, n):
    """
    Purpose:
        Group nodes that can be mapped onto each other by a symmetry.

    Inputs:
        auts: List of automorphisms (permutation tuples).
        n: Number of nodes.

    Returns:
        Sorted list of tuples of nodes. For |Aut| = 1 every node is its own
        orbit, for example [(0,), (1,), (2,), (3,), (4,)].
    """
    orbits = set()

    for i in range(n):
        orbit = set()

        for perm in auts:
            orbit.add(perm[i])

        orbits.add(tuple(sorted(orbit)))

    return sorted(orbits)


def edge_orbits(form, auts, n):
    """
    Purpose:
        Group edges that can be mapped onto each other by a symmetry.

    Inputs:
        form: Canonical form (flat tuple of length n*n).
        auts: List of automorphisms (permutation tuples).
        n: Number of nodes.

    Returns:
        List of orbits; every orbit is a sorted list of (u, v) edges.
    """
    edges = []

    # Collect all directed edges of the tournament
    for i in range(n):
        for j in range(n):
            if form[i * n + j] == 1:
                edges.append((i, j))

    seen = set()
    orbits = []

    for edge in edges:
        if edge in seen:
            continue

        # Apply every automorphism to the edge
        orbit = set()
        for perm in auts:
            orbit.add((perm[edge[0]], perm[edge[1]]))

        # Edges of this orbit need not be processed again
        seen.update(orbit)
        orbits.append(sorted(orbit))

    return orbits


def form_to_matrix(form, n):
    """
    Purpose:
        Convert the flat canonical form back into an adjacency matrix.

    Inputs:
        form: Flat tuple of length n*n.
        n: Number of nodes.

    Returns:
        List of n rows with n entries each.
    """
    matrix = []

    for i in range(n):
        row = []
        for j in range(n):
            row.append(form[i * n + j])
        matrix.append(row)

    return matrix


# ============================================================
# 2. NAMES AND LAYOUT USED BY ALL SCRIPTS
# ============================================================

def node_name(i):
    """
    Purpose:
        Turn a node number into a letter.

    Inputs:
        i: Node number (0, 1, 2, ...).

    Returns:
        Letter: 0 -> 'A', 1 -> 'B', 2 -> 'C', ...
    """
    return chr(ord('A') + i)


def winner_name(winner):
    """
    Purpose:
        Write the result of a voting method as letters.

    Inputs:
        winner: One node number (2) or a tuple of node numbers (0, 2) when
            a method returns several winners.

    Returns:
        2 -> 'C',  (0, 2) -> 'A/C'.
    """
    if isinstance(winner, int):
        return node_name(winner)

    return "/".join(node_name(x) for x in winner)


def edge_name(edge):
    """
    Purpose:
        Write a directed edge as letters.

    Inputs:
        edge: Tuple (u, v) meaning "u beats v".

    Returns:
        (0, 3) -> 'A→D'.
    """
    return f"{node_name(edge[0])}→{node_name(edge[1])}"


def pentagon_layout(n=5):
    """
    Purpose:
        Place n nodes evenly on a circle, starting at the top and going
        counterclockwise (used for all drawings).

    Inputs:
        n: Number of nodes.

    Returns:
        Dict {node: (x, y)}.
    """
    pos = {}

    for k in range(n):
        # +90 degrees = start at the top, positive direction = counterclockwise
        angle = np.pi / 2 + 2 * np.pi * k / n
        pos[k] = (np.cos(angle), np.sin(angle))

    return pos


def orbit_colors(orbits):
    """
    Purpose:
        Assign a colour to every orbit: single-element orbits are grey,
        larger orbits get a colour of their own.

    Inputs:
        orbits: List of orbits (nodes or edges).

    Returns:
        Dict {element: colour}.
    """
    palette = plt.cm.tab10.colors
    colors = {}
    next_color = 0

    for orbit in orbits:
        if len(orbit) == 1:
            color = (0.8, 0.8, 0.8)
        else:
            color = palette[next_color % 10]
            next_color += 1

        for element in orbit:
            colors[element] = color

    return colors


# ============================================================
# 3. OUTPUT AND PICTURES
# ============================================================

def print_tournament_classes(canonical_forms):
    """
    Purpose:
        Print the key data of every tournament class.

    Inputs:
        canonical_forms: Dict from canonical_form().

    Returns:
        Nothing (prints to the screen).
    """
    for number, (form, orientations) in enumerate(canonical_forms.items(), start=1):
        n = len(orientations[0])
        auts = automorphisms_of(form, n)

        print(f"\n--- Class {number} ---")
        print(f"Canonical form (flat matrix):      {form}")
        print(f"Orientations in this class:        {len(orientations)}")
        print(f"Automorphisms |Aut|:               {len(auts)}")
        print(f"Node orbits:                       {node_orbits(auts, n)}")
        print(f"Edge orbits:                       {edge_orbits(form, auts, n)}")

        print("Canonical adjacency matrix (row i, column j = 1 if i beats j):")
        for row in form_to_matrix(form, n):
            print("   ", row)


def visualize_tournaments(canonical_forms):
    """
    Purpose:
        Draw every tournament class. Nodes and edges in the same orbit have
        the same colour; grey = orbit with a single element.

    Inputs:
        canonical_forms: Dict from canonical_form() (at most 6 classes).

    Returns:
        The matplotlib figure.

    Editable:
        The grid size (2 x 3) limits the number of classes to 6.
    """
    fig, axes = plt.subplots(2, 3, figsize=(12, 8))
    axes = axes.flatten()

    for ax, (form, tournaments) in zip(axes, canonical_forms.items()):
        n = len(tournaments[0])
        auts = automorphisms_of(form, n)
        node_col = orbit_colors(node_orbits(auts, n))
        edge_col = orbit_colors(edge_orbits(form, auts, n))

        graph = nx.DiGraph()
        graph.add_nodes_from(range(n))
        for i in range(n):
            for j in range(n):
                if form[i * n + j] == 1:
                    graph.add_edge(i, j)

        nx.draw(
            graph,
            pentagon_layout(n),
            ax=ax,
            labels={v: node_name(v) for v in graph.nodes()},
            node_color=[node_col[v] for v in graph.nodes()],
            edge_color=[edge_col[e] for e in graph.edges()],
            width=2,
            node_size=700,
            font_weight='bold',
            arrowsize=15,
        )
        ax.set_title(
            f"Canonical form: {form}\n"
            f"Orientations: {len(tournaments)}   |Aut| = {len(auts)}   "
            f"Matrix: {form_to_matrix(form, n)}",
            fontsize=5,
        )

    # Hide the unused panels of the 2 x 3 grid
    for ax in axes[len(canonical_forms):]:
        ax.axis("off")

    plt.tight_layout()
    return fig


# ============================================================
# 4. MAIN PROGRAM
# ============================================================

def main():
    """
    Purpose:
        Show the tournament classes for n = 4 (change n below for n = 5).

    Inputs:
        None (n is set inside the function).

    Returns:
        Nothing (prints and shows a picture).
    """
    n = 4

    print_program_header(
        "tournamentsclasses.py",
        "Merges isomorphic tournaments into classes and lists their "
        "symmetries (automorphisms, node orbits, edge orbits).",
        "Each tournament must be counted once, and |Aut| decides how many "
        "different weightings a class has.",
        "Number of classes (expected: 1 for n = 4, 6 for n = 5) and |Aut| "
        "of each class.",
    )

    canonical_forms = canonical_form(
        create_all_orientations(create_hamiltonian_cycle_graph(n))
    )

    print_tournament_classes(canonical_forms)

    print_finding(f"For n = {n} there are {len(canonical_forms)} strongly "
                  f"connected tournament class(es) with a fixed Hamiltonian "
                  f"cycle.")

    visualize_tournaments(canonical_forms)
    plt.show()


if __name__ == "__main__":
    main()
