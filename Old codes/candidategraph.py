
#Create a graph with a given directed hamiltonian cycle on the outer edges
def create_hamiltonian_cycle_graph(n):  
    graph = [[0 for _ in range(n)] for _ in range(n)]
    
    #Create a directed Hamiltonian cycle
    for i in range(n):
        graph[i][(i + 1) % n] = 1  #Edge from node i to node (i+1) mod n
    
    return graph
#Output: Adjacency matrix


def inner_edge_list(n):
    edges = []
    
    #Go through all the possible inner edges
    for distance in range(2, n // 2 + 1):

        #Go through all the possible nodes as starting point for an inner edge
        for start in range(n):
            end = (start + distance) % n

            if n % 2 == 0 and distance == n // 2 and start >= n // 2:
                continue

            edges.append((start, end))

    return edges
#Output: List of edge touples


#Create the all the 2^(n*(n-3)/2) possible orientations of the inner edges of the graph
def create_all_orientations(graph):
    orientations = []
    n = len(graph)
    
    #Create the inner edges of the graph
    inner_edges = inner_edge_list(n)

    #There are 2^(n*(n-3)/2) possible orientations for the inner edges
    assert len(inner_edges) == n * (n - 3) // 2
    num_orientations = 2 ** len(inner_edges)

    #Generate all possible orientations of the inner edges
    for i in range(num_orientations):
        orientation = [row[:] for row in graph]  #Create a copy of the original graph

        for j, (u, v) in enumerate(inner_edges):
            if (i >> j) & 1:  #If the j-th bit of i is set, orient the edge from u to v
                orientation[u][v] = 1
                orientation[v][u] = 0
            else:  #Otherwise, orient the edge from v to u
                orientation[u][v] = 0
                orientation[v][u] = 1

        orientations.append(orientation)
    return orientations
#Output: List of adjacency matrices