#Die drei Condorcet-Verfahren auf einem Turnier mit Kantengewichten.
#Kante (u, v) mit Gewicht x bedeutet: u schlaegt v mit Staerke x.
#edges = edge_list(form, n), labels[k] = Gewicht der Kante edges[k].

#Check if the is only one winner
def unique(nodes):
    if len(nodes) == 1:
        return nodes[0]

    return tuple(nodes)
#Output: tuple of the winner


def schulze(edges, labels, n, debug=False):
    #Iniciate the weight matrix
    p = strongest_paths(edges, labels, n, debug)

    #Find the winner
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
        print("Weight matrix after the calculations:")
        for row in p:
            print(row)
        print("Winner:", winners)

    return unique(winners)
"""
def schulze(edges, labels, n):
    p = weight_matrix(edges, labels, n)
    for k in range(n):
        for i in range(n):
            if i == k:
                continue
            for j in range(n):
                if j == i or j == k:
                    continue
                p[i][j] = max(p[i][j], min(p[i][k], p[k][j]))
    return unique([i for i in range(n)
                   if all(p[i][j] >= p[j][i] for j in range(n) if j != i)])
"""

def strongest_paths(edges, labels, n, debug=False):
    #Iniciate the weight matrix
    p = [[0] * n for _ in range(n)]

    for k, (u, v) in enumerate(edges):
        p[u][v] = labels[k]

    if debug:
        print("Initial matrix:")
        for row in p:
            print(row)

    #Calculate the strongest path via an intermediate node
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if i == j or i == k or j == k:
                    continue

                via_k = min(p[i][k], p[k][j])

                if via_k > p[i][j]:
                    if debug:
                        print(f"Weg {i}->{j}: {p[i][j]} -> {via_k} (ueber {k})")
                    p[i][j] = via_k

    if debug:
        print("Weight matrix after the calculations:")
        for row in p:
            print(row)

    return p

def schulze_decisive(edges, labels, n, other):
    """Warum schlaegt der Schulze-Gewinner den Gewinner 'other' eines anderen Verfahrens?
    Gibt ((Kante, Gewicht) fuer Schulze-Gewinner, (Kante, Gewicht) fuer 'other') zurueck."""
    p = strongest_paths(edges, labels, n)
    w = schulze(edges, labels, n)

    #Nur sinnvoll bei eindeutigen Gewinnern
    assert isinstance(w, int) and isinstance(other, int)
    assert w != other

    a = p[w][other]   #Staerke des besten Weges w -> other (Engpass)
    b = p[other][w]   #Staerke des besten Weges other -> w (Engpass)

    #Gewichte sind paarweise verschieden: jedes Label gehoert zu genau einer Kante
    edge_a = edges[labels.index(a)]
    edge_b = edges[labels.index(b)]

    return (edge_a, a), (edge_b, b)

def reaches(adj, start, target, debug=False):
    #Nodes yet to be visited
    stack = [start]

    #Nodes that have been visited
    seen = {start}

    while stack:
        current = stack.pop()

        if debug:
            print("Examine nodes:", current)

        if current == target:
            return True

        for neighbor in adj[current]:
            if neighbor not in seen:
                seen.add(neighbor)
                stack.append(neighbor)

    return False


def ranked_pairs(edges, labels, n, trace=None, debug=False):
    #Sort the edges from their weight (heaviest to lightest)
    order = sorted(
        range(len(edges)),
        key=lambda k: labels[k],
        reverse=True
    )

    #Initiation: No edges, empty graph
    adj = [[] for _ in range(n)]
    has_in = set()

    #Look at the edges
    for k in order:
        u, v = edges[k]
        if debug:
            print(f"Check edge {u}->{v}, Weight {labels[k]}")

        #Does the edge u->v create a circle?
        if reaches(adj, v, u):
            if debug:
                print("Discarded: Circle would be created")
            if trace is not None:
                trace.append({"edge": (u, v), "weight": labels[k], "accepted": False, "reason": "cycle"})
            continue

        #Add edges
        adj[u].append(v)
        has_in.add(v)

        if debug:
            print("Added")
        if trace is not None:
            trace.append({"edge": (u, v), "weight": labels[k], "accepted": True, "reason": None})

    #Look for the node with no incoming edges (winner)
    winners = [
        i for i in range(n)
        if i not in has_in
    ]

    if debug:
        print("Added edges:", adj)
        print("Node with no incoming edges:", winners)

    return unique(winners)
"""
def ranked_pairs(edges, labels, n):
    order = sorted(range(len(edges)), key=lambda k: -labels[k])
    adj = [[] for _ in range(n)]
    has_in = set()
    for k in order:
        u, v = edges[k]
        if not reaches(adj, v, u):          #Kante nur sperren, wenn kein Kreis entsteht
            adj[u].append(v)
            has_in.add(v)
    return unique([i for i in range(n) if i not in has_in])
"""



def river(edges, labels, n, trace=None, debug=False):
    #Sort the edges from their weight (heaviest to lightest)
    order = sorted(
        range(len(edges)),
        key=lambda k: labels[k],
        reverse=True
    )

    #Initiation: No edges, empty graph
    adj = [[] for _ in range(n)]
    has_in = set()

    #Look at the edges
    for k in order:
        u, v = edges[k]

        if debug:
            print(f"Check edge {u}->{v}, Weight {labels[k]}")

        #Does the egde have a parent node?
        if v in has_in:
            if debug:
                print(f"Discarded: {v} already has a parent node")
            if trace is not None:
                trace.append({"edge": (u, v), "weight": labels[k], "accepted": False, "reason": "branching"})
            continue

        #Does the edge u->v create a circle?
        if reaches(adj, v, u):
            if debug:
                print("Discarded: Circle would be created")
            if trace is not None:
                trace.append({"edge": (u, v), "weight": labels[k], "accepted": False, "reason": "cycle"})
            continue

        #Add edges
        adj[u].append(v)
        has_in.add(v)

        if debug:
            print("Added")
        if trace is not None:
            trace.append({"edge": (u, v), "weight": labels[k], "accepted": True, "reason": None})
    #Look for the node with no incoming edges (winner)
    winners = [
        i for i in range(n)
        if i not in has_in
    ]

    if debug:
        print("Added edges:", adj)
        print("Node with no incoming edges:", winners)
    
    return unique(winners)
"""
def river(edges, labels, n):
    order = sorted(range(len(edges)), key=lambda k: -labels[k])
    adj = [[] for _ in range(n)]
    has_in = set()
    for k in order:
        u, v = edges[k]
        if v in has_in:                     #v hat schon eine eingehende Kante
            continue
        if reaches(adj, v, u):              #Kreis
            continue
        adj[u].append(v)
        has_in.add(v)
    return unique([i for i in range(n) if i not in has_in])
"""


def first_divergence(edges, labels, n):
    """Erste Kante (absteigend nach Gewicht), bei der River und Ranked Pairs
    unterschiedlich entscheiden. Gibt (Index, Kante, Gewicht) zurück oder None."""
    order = sorted(range(len(edges)), key=lambda k: labels[k], reverse=True)

    #Beide Verfahren starten mit leerem Graphen
    adj_rp = [[] for _ in range(n)]
    adj_river = [[] for _ in range(n)]
    has_in_river = set()

    for k in order:
        u, v = edges[k]

        #Ranked Pairs: nur Kreisprüfung
        rp_accepts = not reaches(adj_rp, v, u)

        #River: zusätzlich darf v noch keinen Vorgänger haben
        river_accepts = v not in has_in_river and not reaches(adj_river, v, u)

        if rp_accepts != river_accepts:
            return k, (u, v), labels[k]

        if rp_accepts:
            adj_rp[u].append(v)
            adj_river[u].append(v)
            has_in_river.add(v)

    return None