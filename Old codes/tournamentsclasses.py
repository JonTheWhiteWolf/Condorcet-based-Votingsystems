
from candidategraph import create_hamiltonian_cycle_graph
from candidategraph import create_all_orientations
from itertools import permutations
from math import factorial, ceil
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np


#Create a canonical form of the orientations by generating all permutations of the nodes and selecting the lexicographically smallest orientation
def canonical_form(orientations):
    canonical_forms = {}

    for orientation in orientations:
        n = len(orientation)
        perms = permutations(range(n))
        
        min_form = None
        for perm in perms:
            #Create a new orientation based on the permutation (rows before colums)
            permuted_orientation = tuple(orientation[perm[i]][perm[j]] for i in range(n) for j in range(n))
            
            if min_form is None or permuted_orientation < min_form:
                min_form = permuted_orientation
        
        if min_form not in canonical_forms:
            canonical_forms[min_form] = []
                    
        canonical_forms[min_form].append(orientation)
    return canonical_forms
#Output: A n*n long dictionary with the canonicalfrom as the key and its different orientations as values
# (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)


#Find the automorphisms of a given canonical form by checking all permutations of the nodes and seeing which ones preserve the orientation
def automorphisms_of(form, n):
    perms = permutations(range(n))

    auts = []
    for perm in perms:
        permuted = tuple(form[perm[i] * n + perm[j]] for i in range(n) for j in range(n))
        if permuted == form:
            auts.append(perm)
    return auts
#Output: An array with the permutation tuple. 
# [(0, 1, 2, 3, 4)] identity


#Find the node orbits: sets of nodes that can be mapped to each other by automorphisms
def node_orbits(auts, n):
    orbits = set()

    for i in range(n):
        orbit = set()
        for p in auts:
            orbit.add(p[i])

        orbits.add(tuple(sorted(orbit)))

    return sorted(orbits)
#Output: An array with the orbit tuple.
# [(0,), (1,), (2,), (3,), (4,)]
"""Alternative:
def node_orbits(auts, n):
    return sorted({tuple(sorted({p[i] for p in auts})) for i in range(n)})
"""


#Find the edge orbits: sets of edges that can be mapped to each other by automorphisms
def edge_orbits(form, auts, n):
    edges = []

    #Find all directed edges in the orientation
    for i in range(n):
        for j in range(n):
            if form[i * n + j] == 1:
                edges.append((i, j))

    seen = set()
    orbits = []

    #Find the orbit of each edge
    for edge in edges:
        if edge in seen:
            continue

        orbit = set()

        #Apply every automorphism to the edge
        for p in auts:
            transformed_edge = (p[edge[0]], p[edge[1]])
            orbit.add(transformed_edge)

        #Mark all edges in this orbit as seen
        seen.update(orbit)

        #Store the sorted orbit
        orbits.append(sorted(orbit))

    return orbits
#Output: An array with the edge orbits.


#Create a matrix representation of the canonical form for visualization purposes
def form_to_matrix(form, n):
    matrix = []
    #rowwise filling of the matrix
    for i in range(n):
        row = []

        #columnwise filling of the matrix
        for j in range(n):
            row.append(form[i * n + j])
        matrix.append(row)
        
    return matrix
"""Alternative:
def form_to_matrix(form, n):
    return [[form[i * n + j] for j in range(n)] for i in range(n)]
"""
#Output: Adjacency matrix

#Visualizes the canonical tournament matrices and their associated data.
def visualize_tournament_matrix(canonical_forms):
    for form, orientations in canonical_forms.items():
        n = len(orientations[0])
        auts = automorphisms_of(form, n)
        num_edges = n * (n - 1) // 2

        print(f"Canonical Form: {form}")
        print(f"Number of Orientations: {len(orientations)}")
        print(f"Number of Automorphisms: {len(auts)}")
        print(f"Node orbits: {node_orbits(auts, n)}")
        print(f"Edge orbits: {edge_orbits(form, auts, n)}")
        #print(f"Labeling classes: {factorial(num_edges) // len(auts)}")

        print("\nCanonical matrix (from the image):")
        for row in form_to_matrix(form, n):
            print(row)

        print("\nOrientations (initial orientations):")
        for orientation in orientations:
            for row in orientation:
                print(row)
            print()


#Visualize the tournaments
def visualize_tournaments(canonical_forms):
    fig, axes = plt.subplots(2, 3, figsize=(12, 8))
    axes = axes.flatten()

    for ax, (form, tournaments) in zip(axes, canonical_forms.items()):
        n = len(tournaments[0])
        auts = automorphisms_of(form, n)
        node_col = orbit_colors(node_orbits(auts, n))
        edge_col = orbit_colors(edge_orbits(form, auts, n))

        G = nx.DiGraph()
        G.add_nodes_from(range(n))
        for i in range(n):
            for j in range(n):
                if form[i * n + j] == 1:
                    G.add_edge(i, j)

        nx.draw(
            G,
            pentagon_layout(n),
            ax=ax,
            labels={v: node_name(v) for v in G.nodes()},
            node_color=[node_col[v] for v in G.nodes()],
            edge_color=[edge_col[e] for e in G.edges()],
            width=2,
            node_size=700,
            font_weight='bold',
            arrowsize=15
        )
        ax.set_title(
            f"Canonical Form: {form}\nOrientations: {len(tournaments)}   |Aut| = {len(auts)}   Matrix: {form_to_matrix(form, n)}",
            fontsize=5
        )

    plt.tight_layout()
    return fig


""""Hilfsfunktionen für bessere Visualisierung"""
#Renaming of the nodes for better understanding
def node_name(i):
    return chr(ord('A') + i)

#Create a pentagon layout for the nodes starting from the top and going counterclockwise
def pentagon_layout(n=5):
    pos = {}
    for k in range(n):
        angle = np.pi / 2 + 2 * np.pi * k / n   # +=counterclockwise
        pos[k] = (np.cos(angle), np.sin(angle))
    return pos

#Color per orbit: single orbits grey, bigger orbits colorful
def orbit_colors(orbits):
    palette = plt.cm.tab10.colors
    colors, k = {}, 0
    for orbit in orbits:
        if len(orbit) == 1:
            c = (0.8, 0.8, 0.8)
        else:
            c = palette[k % 10]
            k += 1
        for x in orbit:
            colors[x] = c
    return colors


if __name__ == "__main__":
    n = 4
    canon = canonical_form(create_all_orientations(create_hamiltonian_cycle_graph(n)))
    visualize_tournament_matrix(canon)
    visualize_tournaments(canon)
    plt.show()