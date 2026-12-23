"""
candidategraph.py
=================

What it does:
    Builds all tournaments on n candidates that contain a fixed directed
    Hamiltonian cycle 0 -> 1 -> ... -> n-1 -> 0. The n cycle edges are
    fixed; the remaining "inner" edges are oriented in every possible way.

Why it is needed:
    By Camion's theorem a tournament is strongly connected exactly when it
    has a directed Hamiltonian cycle. Relabelling the candidates along that
    cycle shows that fixing the cycle covers every strongly connected
    tournament (up to isomorphism). Strongly connected tournaments are the
    interesting case: every candidate loses at least once, so there is no
    Condorcet winner and the voting methods have to resolve a cycle.

What we hope to learn:
    The complete list of orientations that are the starting point of the
    study. Many of them are isomorphic; tournamentsclasses.py merges them.

Inputs:
    n, the number of candidates (4 or 5 in this thesis).

Outputs:
    Adjacency matrices (lists of lists with 0/1). Entry [u][v] = 1 means
    "candidate u beats candidate v".

How to run:
    python candidategraph.py     (prints the number of orientations for
                                  n = 4 and n = 5)
"""

from reporting import print_program_header, print_finding


# ============================================================
# 1. BUILDING BLOCKS
# ============================================================

def create_hamiltonian_cycle_graph(n):
    """
    Purpose:
        Create the graph that only contains the directed cycle
        0 -> 1 -> ... -> n-1 -> 0.

    Inputs:
        n: Number of candidates.

    Returns:
        Adjacency matrix (n x n list of lists). Entry [i][(i+1) % n] is 1.
    """
    graph = [[0 for _ in range(n)] for _ in range(n)]

    for i in range(n):
        # Edge from node i to node (i + 1) mod n
        graph[i][(i + 1) % n] = 1

    return graph


def inner_edge_list(n):
    """
    Purpose:
        List all pairs of candidates that are NOT neighbours on the cycle.
        These are the edges whose direction is still open.

    Inputs:
        n: Number of candidates.

    Returns:
        List of (start, end) tuples. Its length is n * (n - 3) / 2.
        The direction (start -> end) is only a reference direction.
    """
    edges = []

    # distance 1 = cycle edge (already fixed), so we start at 2
    for distance in range(2, n // 2 + 1):

        for start in range(n):
            end = (start + distance) % n

            # For even n the "diameter" pairs would appear twice
            if n % 2 == 0 and distance == n // 2 and start >= n // 2:
                continue

            edges.append((start, end))

    return edges


# ============================================================
# 2. ALL ORIENTATIONS
# ============================================================

def create_all_orientations(graph):
    """
    Purpose:
        Orient the inner edges in every possible way.

    Inputs:
        graph: Adjacency matrix of the Hamiltonian cycle graph.

    Returns:
        List of 2^(n*(n-3)/2) adjacency matrices (4 for n = 4, 32 for n = 5).
        Bit j of the running number decides the direction of inner edge j.
    """
    orientations = []
    n = len(graph)

    inner_edges = inner_edge_list(n)

    # Consistency check: a tournament has n(n-1)/2 edges, n of them are on
    # the cycle, so n(n-3)/2 are inner edges.
    assert len(inner_edges) == n * (n - 3) // 2
    num_orientations = 2 ** len(inner_edges)

    for i in range(num_orientations):
        # Start from a copy of the cycle graph
        orientation = [row[:] for row in graph]

        for j, (u, v) in enumerate(inner_edges):
            if (i >> j) & 1:
                # Bit j is set: orient the edge u -> v
                orientation[u][v] = 1
                orientation[v][u] = 0
            else:
                # Bit j is not set: orient the edge v -> u
                orientation[u][v] = 0
                orientation[v][u] = 1

        orientations.append(orientation)

    return orientations


# ============================================================
# 3. MAIN PROGRAM
# ============================================================

def main():
    """
    Purpose:
        Show how many orientations exist for n = 4 and n = 5.

    Inputs:
        None.

    Returns:
        Nothing (prints to the screen).
    """
    print_program_header(
        "candidategraph.py",
        "Builds every tournament that contains the fixed Hamiltonian cycle "
        "0 -> 1 -> ... -> n-1 -> 0 by orienting the remaining edges.",
        "Fixing the cycle covers all strongly connected tournaments "
        "(Camion's theorem), the only case without a Condorcet winner.",
        "The list of starting orientations: 4 for n = 4 and 32 for n = 5.",
    )

    print()
    print(f"{'n':>3} {'inner edges':>12} {'orientations':>13} {'expected':>9}")

    for n in (4, 5):
        orientations = create_all_orientations(
            create_hamiltonian_cycle_graph(n)
        )
        inner = n * (n - 3) // 2
        print(f"{n:>3} {inner:>12} {len(orientations):>13} {2 ** inner:>9}")

    print_finding("The counts match 2^(n(n-3)/2). Isomorphic orientations "
                  "are merged in tournamentsclasses.py.")


if __name__ == "__main__":
    main()
