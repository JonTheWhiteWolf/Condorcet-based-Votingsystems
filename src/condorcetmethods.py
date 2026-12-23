"""
condorcetmethods.py
===================

What it does:
    Implements the three voting methods compared in the thesis on a weighted
    tournament: Schulze, Ranked Pairs (Tideman) and River. It also contains
    two helper functions that explain WHERE and WHY the methods differ.

Why it is needed:
    All results of the thesis come from these functions. If a tournament has
    a cycle (no Condorcet winner), the methods resolve it differently. To
    compare them they must run on exactly the same input.

What we hope to learn:
    For every weighted tournament: do the three methods name the same
    winner, and if not, which edge decides? (first_divergence and
    schulze_decisive give those decisive edges.)

Input format (the same for all functions):
    edges:  list of directed edges (u, v) meaning "u beats v" (edge_list()).
    labels: tuple of distinct weights; labels[k] is the weight of edges[k].
            A larger weight means a stronger victory.
    n:      number of candidates.

Output format:
    A winner is returned as one node number (for example 2 = C). If a method
    ever returned several winners they would come back as a tuple
    (for example (0, 2)). With distinct weights this never happens
    (checked for n = 4; see Section 2.5.4 of the thesis).

The three methods in one sentence each:
    Schulze       The winner has a strongest path (largest "weakest edge")
                  to every other candidate that is at least as strong as the
                  strongest path back.
    Ranked Pairs  Take the edges from strongest to weakest and keep an edge
                  unless it closes a cycle. The winner has no incoming edge.
    River         Like Ranked Pairs, but also reject an edge whose target
                  already has an incoming edge (a "branching"). The result
                  is a tree whose root is the winner.

How to run:
    python condorcetmethods.py   (runs the three methods on a hand example)
"""


from reporting import print_program_header, print_finding


# ============================================================
# 1. HELPERS
# ============================================================

def unique(nodes):
    """
    Purpose:
        Return a single winner as a number and several winners as a tuple,
        so that ties are never silently lost.

    Inputs:
        nodes: List of winning nodes.

    Returns:
        The node itself if there is exactly one winner, otherwise a tuple.
    """
    if len(nodes) == 1:
        return nodes[0]

    return tuple(nodes)


def reaches(adj, start, target, debug=False):
    """
    Purpose:
        Check whether a directed path from start to target exists.
        Ranked Pairs and River use this to detect cycles: adding the edge
        u -> v closes a cycle exactly if v already reaches u.

    Inputs:
        adj: Adjacency lists, adj[u] = list of nodes that u points to.
        start: Node where the search begins.
        target: Node we want to reach.
        debug: True prints every node that is examined.

    Returns:
        True if target can be reached from start, otherwise False.
    """
    # Nodes still to be visited and nodes already visited
    stack = [start]
    seen = {start}

    while stack:
        current = stack.pop()

        if debug:
            print("Examine node:", current)

        if current == target:
            return True

        for neighbor in adj[current]:
            if neighbor not in seen:
                seen.add(neighbor)
                stack.append(neighbor)

    return False


# ============================================================
# 2. SCHULZE
# ============================================================

def strongest_paths(edges, labels, n, debug=False):
    """
    Purpose:
        Compute for every ordered pair (i, j) the strength of the strongest
        path from i to j. The strength of a path is the weight of its
        weakest edge (its "bottleneck"). (Floyd-Warshall variant.)

    Inputs:
        edges, labels, n: see the module description.
        debug: True prints the matrix and every improvement.

    Returns:
        Matrix p (list of lists): p[i][j] = strength of the strongest path
        from i to j, 0 if there is none.
    """
    p = [[0] * n for _ in range(n)]

    # Start with the direct edges
    for k, (u, v) in enumerate(edges):
        p[u][v] = labels[k]

    if debug:
        print("Initial matrix:")
        for row in p:
            print(row)

    # Try every node k as an intermediate stop on the path i -> k -> j
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if i == j or i == k or j == k:
                    continue

                via_k = min(p[i][k], p[k][j])

                if via_k > p[i][j]:
                    if debug:
                        print(f"Path {i}->{j}: {p[i][j]} -> {via_k} (via {k})")
                    p[i][j] = via_k

    if debug:
        print("Matrix after the calculation:")
        for row in p:
            print(row)

    return p


def schulze(edges, labels, n, debug=False):
    """
    Purpose:
        Schulze winner: candidate i wins if p[i][j] >= p[j][i] for all j.

    Inputs:
        edges, labels, n: see the module description.
        debug: True prints the path matrix and the winner list.

    Returns:
        The winner (node number), or a tuple if there are several.
    """
    p = strongest_paths(edges, labels, n, debug)

    winners = []

    for i in range(n):
        is_winner = True

        for j in range(n):
            if i != j and p[i][j] < p[j][i]:
                is_winner = False
                break

        if is_winner:
            winners.append(i)

    if debug:
        print("Winner:", winners)

    return unique(winners)


def schulze_decisive(edges, labels, n, other):
    """
    Purpose:
        Explain why the Schulze winner beats the winner "other" of another
        method: the strongest path winner -> other has a stronger bottleneck
        than the strongest path other -> winner. The two bottleneck edges
        are the "green" and the "red" edge in the figures.

    Inputs:
        edges, labels, n: see the module description.
        other: Winner (node number) of another method; must differ from the
            Schulze winner.

    Returns:
        ((green edge, its weight), (red edge, its weight)).
        green edge = bottleneck of the strongest path winner -> other,
        red edge   = bottleneck of the strongest path other -> winner.
        The green weight is always larger than the red weight.
    """
    p = strongest_paths(edges, labels, n)
    winner = schulze(edges, labels, n)

    # Only meaningful for single winners that differ
    assert isinstance(winner, int) and isinstance(other, int)
    assert winner != other

    green_weight = p[winner][other]
    red_weight = p[other][winner]

    # All weights are distinct, so every weight belongs to exactly one edge
    green_edge = edges[labels.index(green_weight)]
    red_edge = edges[labels.index(red_weight)]

    return (green_edge, green_weight), (red_edge, red_weight)


# ============================================================
# 3. RANKED PAIRS AND RIVER
# ============================================================

def _sorted_edge_numbers(edges, labels):
    """
    Purpose:
        Edge numbers ordered from the heaviest to the lightest weight.
        Ranked Pairs and River process the edges in this order.

    Inputs:
        edges, labels: see the module description.

    Returns:
        List of edge numbers k, heaviest first.
    """
    return sorted(
        range(len(edges)),
        key=lambda k: labels[k],
        reverse=True,
    )


def ranked_pairs(edges, labels, n, trace=None, debug=False):
    """
    Purpose:
        Ranked Pairs (Tideman): process the edges from strongest to weakest,
        keep an edge unless it would close a cycle. The winner is the node
        without an incoming kept edge.

    Inputs:
        edges, labels, n: see the module description.
        trace: Optional empty list. If given, one dict is appended per
            edge: {"edge": (u, v), "weight": w, "accepted": True/False,
            "reason": None or "cycle"}. Used for the figures.
        debug: True prints every decision.

    Returns:
        The winner (node number), or a tuple if there are several.
    """
    order = _sorted_edge_numbers(edges, labels)

    # Start with an empty graph
    adj = [[] for _ in range(n)]
    has_in = set()

    for k in order:
        u, v = edges[k]

        if debug:
            print(f"Check edge {u}->{v}, weight {labels[k]}")

        # Does the edge u -> v close a cycle?
        if reaches(adj, v, u):
            if debug:
                print("Discarded: it would create a cycle")
            if trace is not None:
                trace.append({"edge": (u, v), "weight": labels[k],
                              "accepted": False, "reason": "cycle"})
            continue

        adj[u].append(v)
        has_in.add(v)

        if debug:
            print("Added")
        if trace is not None:
            trace.append({"edge": (u, v), "weight": labels[k],
                          "accepted": True, "reason": None})

    # The winner has no incoming edge
    winners = [i for i in range(n) if i not in has_in]

    if debug:
        print("Kept edges:", adj)
        print("Nodes without incoming edge:", winners)

    return unique(winners)


def river(edges, labels, n, trace=None, debug=False):
    """
    Purpose:
        River: like Ranked Pairs, but additionally reject an edge whose
        target already has an incoming edge ("branching"). The kept edges
        form a tree; its root (no incoming edge) is the winner.

    Inputs:
        edges, labels, n: see the module description.
        trace: Optional empty list. If given, one dict is appended per
            edge: {"edge": (u, v), "weight": w, "accepted": True/False,
            "reason": None, "branching" or "cycle"}. Used for the figures.
        debug: True prints every decision.

    Returns:
        The winner (node number), or a tuple if there are several.
    """
    order = _sorted_edge_numbers(edges, labels)

    # Start with an empty graph
    adj = [[] for _ in range(n)]
    has_in = set()

    for k in order:
        u, v = edges[k]

        if debug:
            print(f"Check edge {u}->{v}, weight {labels[k]}")

        # Does the target already have an incoming edge?
        if v in has_in:
            if debug:
                print(f"Discarded: {v} already has an incoming edge (branching)")
            if trace is not None:
                trace.append({"edge": (u, v), "weight": labels[k],
                              "accepted": False, "reason": "branching"})
            continue

        # Does the edge u -> v close a cycle?
        if reaches(adj, v, u):
            if debug:
                print("Discarded: it would create a cycle")
            if trace is not None:
                trace.append({"edge": (u, v), "weight": labels[k],
                              "accepted": False, "reason": "cycle"})
            continue

        adj[u].append(v)
        has_in.add(v)

        if debug:
            print("Added")
        if trace is not None:
            trace.append({"edge": (u, v), "weight": labels[k],
                          "accepted": True, "reason": None})

    # The winner (root of the tree) has no incoming edge
    winners = [i for i in range(n) if i not in has_in]

    if debug:
        print("Kept edges:", adj)
        print("Nodes without incoming edge:", winners)

    return unique(winners)


# ============================================================
# 4. WHERE DO RIVER AND RANKED PAIRS SEPARATE?
# ============================================================

def first_divergence(edges, labels, n):
    """
    Purpose:
        Find the "orange" edge: the first edge (from strongest to weakest)
        on which River and Ranked Pairs decide differently. Because River is
        stricter, this is always an edge that Ranked Pairs keeps and River
        rejects (branching). Before that edge both methods built the same
        graph.

    Inputs:
        edges, labels, n: see the module description.

    Returns:
        (edge number, (u, v), weight) of the first differing edge, or None
        if both methods decide identically on every edge (then the winners
        are equal). The reverse does not hold: the graphs can differ while
        the winners still agree (Type III in the thesis).
    """
    order = _sorted_edge_numbers(edges, labels)

    # Both methods start with an empty graph
    adj_rp = [[] for _ in range(n)]
    adj_river = [[] for _ in range(n)]
    has_in_river = set()

    for k in order:
        u, v = edges[k]

        # Ranked Pairs: cycle check only
        rp_accepts = not reaches(adj_rp, v, u)

        # River: additionally the target must not have an incoming edge yet
        river_accepts = v not in has_in_river and not reaches(adj_river, v, u)

        if rp_accepts != river_accepts:
            return k, (u, v), labels[k]

        if rp_accepts:
            adj_rp[u].append(v)
            adj_river[u].append(v)
            has_in_river.add(v)

    return None


# ============================================================
# 5. CLASSIFY THE RESULT
# ============================================================

def deviation_type(triple):
    """
    Purpose:
        Assign the winners of the three methods to a type.

    Inputs:
        triple: (Schulze winner, River winner, Ranked Pairs winner).

    Returns:
        "all equal"      all three winners are equal,
        "Type I"         Schulze = River, Ranked Pairs differs,
        "Type II"        Schulze = Ranked Pairs, River differs,
        "Type III"       River = Ranked Pairs, Schulze differs,
        "all different"  three different winners.
    """
    s, r, t = triple
    if s == r == t:
        return "all equal"
    if s == r:
        return "Type I"
    if s == t:
        return "Type II"
    if r == t:
        return "Type III"
    return "all different"


# ============================================================
# 6. MAIN PROGRAM: ONE HAND EXAMPLE
# ============================================================

def main():
    """
    Purpose:
        Run the three methods on the hand example used in the thesis
        (n = 4, weights (2, 4, 5, 3, 6, 1)) and print the decisions.

    Inputs:
        None.

    Returns:
        Nothing (prints to the screen).
    """
    n = 4
    names = "ABCD"

    # Edge order of the only strongly connected class for n = 4
    edges = [(0, 3), (1, 0), (2, 0), (2, 1), (3, 1), (3, 2)]
    labels = (2, 4, 5, 3, 6, 1)

    print_program_header(
        "condorcetmethods.py",
        "Runs Schulze, River and Ranked Pairs on a hand example (n = 4).",
        "Shows that the same input can have different winners.",
        "Understand the decisions that lead to each winner.",
    )
    print()
    print("Edges (weight): " + ", ".join(
        f"{names[u]}->{names[v]} ({w})" for (u, v), w in zip(edges, labels)))

    for method_name, method in (("River", river), ("Ranked Pairs", ranked_pairs)):
        trace = []
        winner = method(edges, labels, n, trace=trace)
        print(f"\n{method_name}: processed from strongest to weakest edge")
        for step in trace:
            u, v = step["edge"]
            verdict = "kept" if step["accepted"] else f"rejected ({step['reason']})"
            print(f"  {names[u]}->{names[v]} (weight {step['weight']}): {verdict}")
        print(f"  Winner: {names[winner]}")

    print(f"\nSchulze winner: {names[schulze(edges, labels, n)]}")

    divergence = first_divergence(edges, labels, n)
    if divergence is not None:
        _, (u, v), weight = divergence
        print(f"First edge on which River and Ranked Pairs differ (orange): "
              f"{names[u]}->{names[v]} (weight {weight})")

    print_finding("Schulze and River name C, Ranked Pairs names D. "
                  "River rejects B->A (branching), Ranked Pairs keeps it.")


if __name__ == "__main__":
    main()
