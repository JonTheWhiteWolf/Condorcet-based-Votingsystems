
from itertools import permutations, islice
from candidategraph import create_hamiltonian_cycle_graph, create_all_orientations
from tournamentsclasses import canonical_form, automorphisms_of, edge_orbits

#List all the edges
def edge_list(form, n, debug=False):
    edges = []
    for i in range(n):
        for j in range(n):
            position = i * n + j

            if form[position] == 1:
                edges.append((i, j))

                if debug:
                    print(f"Index {position}: Kante {i}->{j}")

    return edges
#Output: List of of the tuples in a graph
"""Alternative:
def edge_list(form, n):
    return [(i, j) for i in range(n) for j in range(n) if form[i * n + j] == 1]
"""

#Find all the permutations of an edge list and display the permutaion
def edge_map(edges, p, debug=False):
    #Save all the index from every edge
    index = {}

    for k, edge in enumerate(edges):
        index[edge] = k

    #Determine the index of permuted edge
    mapping = []

    for k, (i, j) in enumerate(edges):
        image_edge = (p[i], p[j])
        image_index = index[image_edge]

        mapping.append(image_index)

        if debug:
            print(f"Kante {k}: {i}->{j} -> Index {image_index}")

    return mapping
#Output: Permutation of the nodes
"""
def edge_maps(edges, p, debug=False):
    index = {edge: k for k, edge in enumerate(edges)}
    maps = []

    for k, (i, j) in enumerate(edges):
        image_edge = (p[i], p[j])
        image_index = index.get(image_edge)

        maps.append(image_index)

        if debug:
            print(
                f"Kante {k}: {i}->{j} "
                f"-> {image_edge[0]}->{image_edge[1]} "
                f"-> Index {image_index}"
            )
    return maps

Alternative:
def edge_maps(form, auts, n):
    edges = edge_list(form, n)
    index = {e: k for k, e in enumerate(edges)}
    return [[index[(p[i], p[j])] for (i, j) in edges] for p in auts]
"""

#Find the smallest canonical label after the labeling of the "weights"
def canonical_labels(labels, maps, debug=False):
    smallest = tuple(labels)

    if debug:
        print("Labeling at the beginning:", smallest)

    for mp in maps:
        reordered = [0] * len(labels)

        for k, number in enumerate(labels):
            reordered[mp[k]] = number

        reordered = tuple(reordered)

        if debug:
            print("Mapping:", mp)
            print("New labeling:", reordered)
            print("Is it a better labeling", reordered < smallest)

        if reordered < smallest:
            smallest = reordered

    if debug:
        print("Canonical form:", smallest)

    return smallest
#Smallest canonical form of a matrix
"""
def weight_matrix(form, labels, n):
    edges = edge_list(form, n)
    matrix = [[0] * n for _ in range(n)]

    for k, edge in enumerate(edges):
        i, j = edge
        weight = labels[k]

        matrix[i][j] = weight

    return matrix

Alternative:
def weight_matrix(form, labels, n):
    weight_matrix = [[0] * n for _ in range(n)]
    for k, (i, j) in enumerate(edge_list(form, n)):
        weight_matrix[i][j] = labels[k]
    return weight_matrix
"""
"""
#Kanten (gewicht, a, b) aus der Gewichtsmatrix, absteigend sortiert
def sorted_edges(w):
    n = len(w)
    edges = []

    for i in range(n):
        for j in range(n):
            weight = w[i][j]

            if weight > 0:
                edges.append((weight, i, j))

    edges.sort(reverse=True)

    return edges

Alternative:
def sorted_edges(w):
    n = len(w)
    edges = [(w[a][b], a, b) for a in range(n) for b in range(n) if w[a][b] > 0]
    edges.sort(reverse=True)
    return edges
"""



def all_edge_assignments(form, auts, n, debug=False):
    #Index all the edges
    edges = edge_list(form, n)
    index = {edge: k for k, edge in enumerate(edges)}

    m = len(edges)
    identity = tuple(range(n))

    #Look at all the edge orbits
    for orbit in edge_orbits(form, auts, n):
        representative_edge = orbit[0]
        representative = index[representative_edge]

        u, v = representative_edge

        if debug:
            print("\nKantenbahn:", orbit)
            print("Repräsentant:", representative_edge)

        #Find the automorphism that keep u and v at the place
        stab_maps = []

        for p in auts:
            if p != identity and p[u] == u and p[v] == v:
                mapping = edge_map(edges, p)
                stab_maps.append(mapping)

        if debug:
            print("Number of the non-trivial stabilizer:",
                  len(stab_maps))

        #all the other edge labels except from the representative
        other = [
            k for k in range(m)
            if k != representative
        ]

        #Create all the possible labels
        for rest in permutations(range(2, m + 1)):
            labels = [0] * m
            labels[representative] = 1

            for k, weight in zip(other, rest):
                labels[k] = weight

            labels = tuple(labels)

            #Without a stabiliser the label is canioncal
            if not stab_maps:
                yield labels
                continue

            canonical = canonical_labels(labels, stab_maps)

            if debug:
                print("Candidate:", labels)
                print("Canonical form", canonical)

            if canonical == labels:
                if debug:
                    print("Keep:", labels)

                yield labels
            elif debug:
                print("Trash: not in canonical form")
#Output: List of touples from label placement

def main():
    n = 5

    #Create the graph
    graph = create_hamiltonian_cycle_graph(n)

    #Define the canonical form
    canonical_forms = canonical_form(create_all_orientations(graph))

    print("Kanonische Formen erstellt.")

    #Select a canonical form
    for form, orientations in canonical_forms.items():
        n = len(orientations[0])

        print("\nCanonical form of the current tournament:", form)

        #Calculate the automophisms
        auts = automorphisms_of(form, n)
        print("Number of automorphisms:", len(auts))
        print("Automorphisms:", auts)

        #Find the edges
        edges = edge_list(form, n)
        print("Number of edges:", len(edges))
        print("Edges:", edges)
        

        #Check the orbits
        orbits = edge_orbits(form, auts, n)
        print("Edge orbits:", orbits)

       #Test a label
        m = len(edges)
        labels = tuple(range(1, m + 1))

        maps = [edge_map(edges, p) for p in auts]

        canonical = canonical_labels(labels, maps)
        print("\nTest label:", labels)
        print("Canonical form:", canonical)

        #Test all lab
        print("\nStart all_edge_assignments ...")

        assignments = list(
            all_edge_assignments(form, auts, n, debug=False)
        )

        print("Number of possible labels / canonical forms:", len(assignments))
        print("First five labels:", assignments[:5])


if __name__ == "__main__":
    main()