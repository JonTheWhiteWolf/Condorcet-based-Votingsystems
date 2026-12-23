"""
visualizetrace.py
=================

What it does:
    Draws, for ONE weighted tournament, how River, Ranked Pairs and Schulze
    arrive at their winners. The picture has three columns:
        River | Ranked Pairs | Schulze
    River and Ranked Pairs are drawn edge by edge (strongest edge first);
    Schulze is drawn as the two strongest paths that decide the comparison.

Why it is needed:
    A table of numbers does not show why two methods disagree. One worked
    example per type (I, II, III) makes the mechanism visible and serves as
    the running example of Chapter 5.3 of the thesis.

What we hope to learn:
    - Where do River and Ranked Pairs make their first different decision
      (orange edge) and what is the reason (branching or cycle)?
    - Which bottleneck edges decide the Schulze comparison (green and red)?

Inputs:
    Edges and weights of one tournament (built in main() from
    candidategraph.py and tournamentsclasses.py).

Outputs:
    PNG files in the folder "plots":
        trace_<example>_final.png   final state only (one row)
        trace_<example>_steps.png   one row per processed edge

How to read the picture:
    light grey            edge not examined yet
    dark, solid           edge kept by the method
    grey, dashed          edge rejected (the reason is written below its weight)
    orange                first edge on which River and Ranked Pairs differ
    green / red (light)   strongest Schulze path from the Schulze winner /
                          back to the Schulze winner
    green / red (dark)    bottleneck edge of that path
    green node            winner of Schulze (also shown for other methods
                          if they agree)
    pink node             winner of a method that disagrees with Schulze

How to run:
    python visualizetrace.py
"""

import os

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx

from tournamentsclasses import (
    pentagon_layout,
    node_name,
    winner_name,
    edge_name,
    canonical_form,
)
from condorcetmethods import (
    river,
    ranked_pairs,
    first_divergence,
    schulze,
    schulze_decisive,
    deviation_type,
)
from candidategraph import (
    create_hamiltonian_cycle_graph,
    create_all_orientations,
)
from edgeassignment import edge_list
from reporting import print_program_header


# ============================================================
# 1. COLOURS AND SETTINGS
# ============================================================

COLOR_RT = "orange"
COLOR_ACCEPTED = "#333333"
COLOR_REJECTED = "dimgrey"
COLOR_UNTESTED = "lightgrey"
COLOR_S_WIN = "green"
COLOR_S_WIN_PATH = "lightgreen"
COLOR_S_LOSE = "red"
COLOR_S_LOSE_PATH = "lightcoral"
COLOR_NODE_S = "#a8e6a1"
COLOR_NODE_OTHER = "#f5a3a3"
COLOR_NODE_DEFAULT = "lightgrey"

NODE_SIZE = 500
OUTPUT_FOLDER = "plots"

# One example per type: (name, weighting, expected type).
# Weights are given in the edge order A->D, B->A, C->A, C->B, D->B, D->C.
EXAMPLES = [
    ("type_I", (2, 4, 5, 3, 6, 1), "Type I"),
    ("type_II", (4, 6, 5, 1, 3, 2), "Type II"),
    ("type_III", (2, 4, 3, 5, 6, 1), "Type III"),
]


# ============================================================
# 2. SCHULZE: STRONGEST PATHS AND COMPARISON
# ============================================================

def strongest_path(edges, labels, n, src, dst):
    """
    Purpose:
        Find the strongest path src -> dst. The strength of a path is the
        weight of its weakest edge.
        Method: lower a threshold t step by step; as soon as dst can be
        reached from src using only edges of weight >= t, the strongest
        path has strength t.

    Inputs:
        edges, labels, n: The weighted tournament. src, dst: Start and end.

    Returns:
        (strength, list of the edges of the path); (0, []) if no path exists.
    """
    for t in sorted(set(labels), reverse=True):
        adj = {v: [] for v in range(n)}
        for (u, v), w in zip(edges, labels):
            if w >= t:
                adj[u].append(v)

        # Breadth-first search; "parent" remembers how each node was reached
        parent = {src: None}
        queue = [src]
        for x in queue:
            for y in adj[x]:
                if y not in parent:
                    parent[y] = x
                    queue.append(y)

        if dst in parent:
            path = []
            node = dst
            while parent[node] is not None:
                path.append((parent[node], node))
                node = parent[node]
            path.reverse()
            return t, path

    return 0, []


def schulze_comparison(edges, labels, n, s, r, t):
    """
    Purpose:
        Compare the Schulze winner with the (first) deviating winner and
        collect what is needed to draw it.

    Inputs:
        edges, labels, n: The weighted tournament.
        s, r, t: Winners of Schulze, River and Ranked Pairs.

    Returns:
        A dict with the keys winner, other, names (methods that chose
        "other"), forward and backward (the two paths), green and red
        ((edge, weight) of the bottlenecks); or None if all winners are
        equal or a method has several winners.
    """
    if not isinstance(s, int):
        return None

    other = None
    names = []
    for name, w in (("River", r), ("Ranked Pairs", t)):
        if isinstance(w, int) and w != s:
            if other is None:
                other = w
            if w == other:
                names.append(name)

    if other is None:
        return None

    (edge_g, a), (edge_r, b) = schulze_decisive(edges, labels, n, other)
    a2, forward = strongest_path(edges, labels, n, s, other)
    b2, backward = strongest_path(edges, labels, n, other, s)

    # Control: our own path search must agree with schulze_decisive()
    assert (a2, b2) == (a, b), "Path strengths do not match schulze_decisive"

    return {
        "winner": s,
        "other": other,
        "names": " + ".join(names),
        "forward": forward,
        "backward": backward,
        "green": (edge_g, a),
        "red": (edge_r, b),
    }


# ============================================================
# 3. EDGE LABELS
# ============================================================

def create_edge_labels(edges, labels, trace, step):
    """
    Purpose:
        Build the text next to every edge. Edges not yet examined show only
        their weight. Examined edges show "step: weight" and, if rejected,
        the reason below.

    Inputs:
        edges, labels: The weighted tournament.
        trace: Decisions of River or Ranked Pairs (list of dicts).
        step: Number of edges examined so far.

    Returns:
        Dict {edge: text}.
    """
    edge_labels = {}

    for i, edge in enumerate(edges):
        edge_labels[edge] = str(labels[i])

    for i, item in enumerate(trace[:step], start=1):
        text = f"{i}: {item['weight']}"
        if not item["accepted"]:
            text += f"\n{item['reason']}"
        edge_labels[item["edge"]] = text

    return edge_labels


def draw_edge_labels(ax, edges, positions, edge_labels):
    """
    Purpose:
        Write the labels at 30 % of each edge (near the winner, as in
        visualizedata.py), slightly shifted sideways.

    Inputs:
        ax: Drawing area. edges: Edge list.
        positions: Node positions. edge_labels: Dict {edge: text}.

    Returns:
        Nothing.
    """
    for edge in edges:
        start, end = edge

        x1, y1 = positions[start]
        x2, y2 = positions[end]

        dx = x2 - x1
        dy = y2 - y1
        length = (dx ** 2 + dy ** 2) ** 0.5

        if length == 0:
            continue

        x = x1 + 0.3 * dx + (-dy / length) * 0.06
        y = y1 + 0.3 * dy + (dx / length) * 0.06

        ax.text(
            x, y,
            edge_labels[edge],
            fontsize=7,
            ha="center",
            va="center",
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8},
        )


# ============================================================
# 4. DRAWING RIVER AND RANKED PAIRS (ONE STEP)
# ============================================================

def _winner_list(winner):
    """
    Purpose:
        Make a list of winners out of one winner or a tuple of winners.

    Inputs:
        winner: Node number (2) or tuple of node numbers (0, 2).

    Returns:
        2 -> [2];  (0, 2) -> [0, 2].
    """
    return [winner] if isinstance(winner, int) else list(winner)


def draw_trace(
    ax, edges, labels, trace, n, title, step,
    divergence_edge=None, winner=None, schulze_winner=None,
):
    """
    Purpose:
        Draw River or Ranked Pairs after "step" examined edges.

    Inputs:
        ax: Drawing area. edges, labels, n: The weighted tournament.
        trace: Decisions of the method (list of dicts).
        title: Title of the panel. step: Number of edges examined so far.
        divergence_edge: The orange edge (or None).
        winner: Winner of this method (nodes are coloured in the last step).
        schulze_winner: Used to colour the winner green (agrees with
            Schulze) or pink (disagrees).

    Returns:
        Nothing.
    """
    graph = nx.DiGraph()
    graph.add_nodes_from(range(n))
    graph.add_edges_from(edges)

    positions = pentagon_layout(n)
    current_trace = trace[:step]

    accepted_edges = [i["edge"] for i in current_trace if i["accepted"]]
    rejected_edges = [i["edge"] for i in current_trace if not i["accepted"]]

    # Colour the winner only in the last step
    final = step == len(trace)
    node_colors = []
    for node in range(n):
        if final and winner is not None and node in _winner_list(winner):
            is_schulze = (schulze_winner is not None
                          and node in _winner_list(schulze_winner))
            node_colors.append(COLOR_NODE_S if is_schulze else COLOR_NODE_OTHER)
        else:
            node_colors.append(COLOR_NODE_DEFAULT)

    # All edges in light grey first, then the examined ones on top
    nx.draw_networkx_edges(
        graph, positions, edgelist=edges,
        edge_color=COLOR_UNTESTED, width=1.2,
        arrows=True, arrowsize=18, node_size=NODE_SIZE, ax=ax,
    )

    nx.draw_networkx_edges(
        graph, positions,
        edgelist=[e for e in accepted_edges if e != divergence_edge],
        edge_color=COLOR_ACCEPTED, width=2.8,
        arrows=True, arrowsize=18, node_size=NODE_SIZE, ax=ax,
    )

    nx.draw_networkx_edges(
        graph, positions,
        edgelist=[e for e in rejected_edges if e != divergence_edge],
        edge_color=COLOR_REJECTED, width=1.8, style="dashed",
        arrows=True, arrowsize=18, node_size=NODE_SIZE, ax=ax,
    )

    # The orange edge is drawn only once it has been examined
    if divergence_edge is not None:
        for item in current_trace:
            if item["edge"] == divergence_edge:
                nx.draw_networkx_edges(
                    graph, positions,
                    edgelist=[divergence_edge],
                    edge_color=COLOR_RT, width=3.5,
                    style="solid" if item["accepted"] else "dashed",
                    arrows=True, arrowsize=20, node_size=NODE_SIZE, ax=ax,
                )
                break

    nx.draw_networkx_nodes(
        graph, positions,
        node_color=node_colors, node_size=NODE_SIZE, ax=ax,
    )

    nx.draw_networkx_labels(
        graph, positions,
        labels={node: node_name(node) for node in range(n)},
        font_size=10, font_weight="bold", ax=ax,
    )

    draw_edge_labels(
        ax, edges, positions,
        create_edge_labels(edges, labels, trace, step),
    )

    ax.set_title(title, fontsize=10)
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.35, 1.35)
    ax.axis("off")


# ============================================================
# 5. DRAWING SCHULZE
# ============================================================

def draw_schulze(ax, edges, labels, n, schulze_winner, comparison):
    """
    Purpose:
        Draw the Schulze comparison: the strongest path from the Schulze
        winner to the other winner (light green, bottleneck dark green) and
        the strongest path back (light red, bottleneck dark red).

    Inputs:
        ax: Drawing area. edges, labels, n: The weighted tournament.
        schulze_winner: Node number of the Schulze winner.
        comparison: Dict from schulze_comparison(), or None if all methods
            agree (then only the winner is shown).

    Returns:
        Nothing.
    """
    graph = nx.DiGraph()
    graph.add_nodes_from(range(n))
    graph.add_edges_from(edges)

    positions = pentagon_layout(n)
    weight_text = {edge: str(w) for edge, w in zip(edges, labels)}

    nx.draw_networkx_edges(
        graph, positions, edgelist=edges,
        edge_color=COLOR_UNTESTED, width=1.2,
        arrows=True, arrowsize=18, node_size=NODE_SIZE, ax=ax,
    )

    node_colors = [COLOR_NODE_DEFAULT] * n
    node_colors[schulze_winner] = COLOR_NODE_S

    if comparison is not None:
        edge_g, a = comparison["green"]
        edge_r, b = comparison["red"]

        # The bottleneck edges are drawn separately in the dark colour
        forward = [e for e in comparison["forward"] if e != edge_g]
        backward = [e for e in comparison["backward"] if e != edge_r]

        for edgelist, color, width in (
            (forward, COLOR_S_WIN_PATH, 3.0),
            (backward, COLOR_S_LOSE_PATH, 3.0),
            ([edge_g], COLOR_S_WIN, 4.0),
            ([edge_r], COLOR_S_LOSE, 4.0),
        ):
            nx.draw_networkx_edges(
                graph, positions, edgelist=edgelist,
                edge_color=color, width=width,
                arrows=True, arrowsize=18, node_size=NODE_SIZE, ax=ax,
            )

        weight_text[edge_g] = f"{a}\nbottleneck"
        weight_text[edge_r] = f"{b}\nbottleneck"
        node_colors[comparison["other"]] = COLOR_NODE_OTHER

        title = (f"Schulze: winner {winner_name(schulze_winner)}\n"
                 f"strongest paths {node_name(comparison['winner'])}↔"
                 f"{node_name(comparison['other'])}")
    else:
        title = f"Schulze: winner {winner_name(schulze_winner)}"

    nx.draw_networkx_nodes(
        graph, positions,
        node_color=node_colors, node_size=NODE_SIZE, ax=ax,
    )

    nx.draw_networkx_labels(
        graph, positions,
        labels={node: node_name(node) for node in range(n)},
        font_size=10, font_weight="bold", ax=ax,
    )

    draw_edge_labels(ax, edges, positions, weight_text)

    ax.set_title(title, fontsize=10)
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.35, 1.35)
    ax.axis("off")


# ============================================================
# 6. CAPTION AND LEGEND
# ============================================================

def caption(divergence, river_trace, comparison):
    """
    Purpose:
        Write the explanation under the picture.

    Inputs:
        divergence: Result of first_divergence() (or None).
        river_trace: Decisions of River (to look up the rejection reason).
        comparison: Dict from schulze_comparison() (or None).

    Returns:
        Text with one or two lines.
    """
    lines = []

    if divergence is None:
        lines.append("River and Ranked Pairs decide every edge in the same way.")
    else:
        _, (u, v), weight = divergence
        reason = next(
            (i["reason"] for i in river_trace if i["edge"] == (u, v)), "?"
        )
        lines.append(f"orange {node_name(u)}→{node_name(v)} ({weight}): "
                     f"Ranked Pairs keeps it, River rejects it ({reason})")

    if comparison is not None:
        edge_g, a = comparison["green"]
        edge_r, b = comparison["red"]
        lines.append(
            f"Schulze vs. {comparison['names']} "
            f"({node_name(comparison['winner'])} against {node_name(comparison['other'])}): "
            f"green {edge_name(edge_g)} ({a}) > red {edge_name(edge_r)} ({b})"
        )

    return "\n".join(lines)


def create_legend():
    """
    Purpose:
        Create the legend entries of the picture.

    Inputs:
        None.

    Returns:
        List of matplotlib legend handles.
    """
    return [
        Line2D([0], [0], color=COLOR_ACCEPTED, lw=3,
               label="kept edge (label: step: weight)"),
        Line2D([0], [0], color=COLOR_REJECTED, lw=2, linestyle="--",
               label="rejected edge (reason below: cycle or branching)"),
        Line2D([0], [0], color=COLOR_RT, lw=3,
               label="first difference River / Ranked Pairs"),
        Line2D([0], [0], color=COLOR_S_WIN, lw=4,
               label="Schulze: bottleneck of the strongest path from the Schulze winner (path light green)"),
        Line2D([0], [0], color=COLOR_S_LOSE, lw=4,
               label="reverse path: bottleneck of the strongest path back to the Schulze winner (path light red)"),
        Line2D([0], [0], marker="o", linestyle="", markersize=10,
               markerfacecolor=COLOR_NODE_S, markeredgecolor="grey",
               label="node: Schulze winner"),
        Line2D([0], [0], marker="o", linestyle="", markersize=10,
               markerfacecolor=COLOR_NODE_OTHER, markeredgecolor="grey",
               label="node: winner of a method that disagrees with Schulze"),
    ]


# ============================================================
# 7. COMPARE ALL THREE METHODS
# ============================================================

def visualize_traces(edges, labels, n, filename, steps=False):
    """
    Purpose:
        Draw River, Ranked Pairs and Schulze for one weighted tournament
        and save the picture.

    Inputs:
        edges, labels, n: The weighted tournament.
        filename: Path of the PNG file (the folder is created if needed).
        steps: False = only the final state (one row).
            True = one row per processed edge; Schulze has no steps and is
            shown in the last row.

    Returns:
        Nothing (writes the file and prints its name).
    """
    folder = os.path.dirname(filename)
    if folder:
        os.makedirs(folder, exist_ok=True)

    river_trace, rp_trace = [], []
    w_river = river(edges, labels, n, trace=river_trace)
    w_rp = ranked_pairs(edges, labels, n, trace=rp_trace)
    w_schulze = schulze(edges, labels, n)

    divergence = first_divergence(edges, labels, n)
    divergence_edge = divergence[1] if divergence is not None else None
    comparison = schulze_comparison(edges, labels, n, w_schulze, w_river, w_rp)

    total = len(edges)   # both methods examine every edge
    shown = list(range(1, total + 1)) if steps else [total]

    footer_inches = 2.0
    height = 6.5 * len(shown) + footer_inches
    fig, axes = plt.subplots(
        len(shown), 3, figsize=(19, height), squeeze=False
    )

    methods = (("River", river_trace, w_river),
               ("Ranked Pairs", rp_trace, w_rp))

    for row, step in enumerate(shown):
        for col, (name, trace, winner) in enumerate(methods):
            if step == total:
                title = f"{name}: winner {winner_name(winner)}"
            else:
                title = f"{name} - step {step}"

            draw_trace(
                axes[row][col], edges, labels, trace, n, title, step,
                divergence_edge=divergence_edge,
                winner=winner, schulze_winner=w_schulze,
            )

        if step == total:
            draw_schulze(axes[row][2], edges, labels, n,
                         w_schulze if isinstance(w_schulze, int) else w_schulze[0],
                         comparison)
        else:
            axes[row][2].axis("off")

    footer = footer_inches / height
    fig.text(0.5, 1.0 / height, caption(divergence, river_trace, comparison),
             ha="center", va="bottom", fontsize=9)
    fig.legend(handles=create_legend(), loc="lower center",
               ncol=2, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, footer, 1, 1))

    fig.savefig(filename, dpi=150)
    plt.close(fig)
    print(f"Saved: {filename}")


# ============================================================
# 8. MAIN PROGRAM
# ============================================================

def main():
    """
    Purpose:
        Draw one example of each type (I, II, III) for n = 4, once as a
        final picture and once step by step.

    Inputs:
        None (the examples are listed in EXAMPLES at the top of the file).

    Returns:
        Nothing.

    Editable:
        Add your own weighting to EXAMPLES. The check below stops the
        program if the weighting does not belong to the stated type.
    """
    n = 4

    print_program_header(
        "visualizetrace.py",
        "Draws how River, Ranked Pairs and Schulze reach their winners, "
        "for one example per type (I, II, III).",
        "A worked example explains the mechanism behind the counts "
        "(Chapter 5.3).",
        "See the orange edge (River vs. Ranked Pairs) and the green/red "
        "bottlenecks (Schulze).",
    )
    print()

    orientations = create_all_orientations(create_hamiltonian_cycle_graph(n))
    form = list(canonical_form(orientations))[0]
    edges = edge_list(form, n)

    print("Edge order: " + ", ".join(edge_name(e) for e in edges) + "\n")

    for name, labels, expected_type in EXAMPLES:
        triple = (schulze(edges, labels, n),
                  river(edges, labels, n),
                  ranked_pairs(edges, labels, n))
        found_type = deviation_type(triple)
        assert found_type == expected_type, (
            f"{name}: weighting {labels} is {found_type}, not {expected_type}"
        )

        print(f"{name}: weights {labels} -> Schulze/River/Ranked Pairs = "
              f"{'/'.join(winner_name(w) for w in triple)} ({found_type})")

        visualize_traces(edges, labels, n,
                         f"{OUTPUT_FOLDER}/trace_{name}_final.png")
        visualize_traces(edges, labels, n,
                         f"{OUTPUT_FOLDER}/trace_{name}_steps.png", steps=True)

    print("\nDone. Open the *_final.png files first.")


if __name__ == "__main__":
    main()
