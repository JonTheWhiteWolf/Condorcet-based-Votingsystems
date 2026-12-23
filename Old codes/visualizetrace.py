import os

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx

from tournamentsclasses import (
    pentagon_layout,
    node_name,
    canonical_form,
)
from condorcetmethods import (
    river,
    ranked_pairs,
    first_divergence,
    schulze,
    schulze_decisive,
)
from candidategraph import (
    create_hamiltonian_cycle_graph,
    create_all_orientations,
)
from edgeassignment import edge_list


# --------------------------------------------------
# 0. Farben und kleine Helfer
#    (bewusst nicht aus visualizedata.py importiert,
#     weil dessen Schleife beim Import mitläuft)
# --------------------------------------------------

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


def winner_list(w):
    """2 -> [2], (0, 2) -> [0, 2]"""
    return [w] if isinstance(w, int) else list(w)


def winner_name(w):
    """2 -> 'C', (0, 2) -> 'A/C'"""
    return "/".join(node_name(x) for x in winner_list(w))


def edge_name(edge):
    return f"{node_name(edge[0])}→{node_name(edge[1])}"


# --------------------------------------------------
# 1. Schulze: stärkste Wege und Vergleich
# --------------------------------------------------

def strongest_path(edges, labels, n, src, dst):
    """
    Stärkster Weg src -> dst (Stärke = schwächste Kante des Weges).
    Rückgabe: (Stärke, Liste der Kanten des Weges).

    Vorgehen: Schwelle t von hoch nach niedrig; sobald dst über Kanten
    mit Gewicht >= t erreichbar ist, ist t die Stärke des stärksten Weges.
    """
    for t in sorted(set(labels), reverse=True):
        adj = {v: [] for v in range(n)}
        for (u, v), w in zip(edges, labels):
            if w >= t:
                adj[u].append(v)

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
    Vergleich des Schulze-Gewinners mit dem (ersten) abweichenden Gewinner.
    None, falls alle gleich sind oder Mehrfachgewinner auftreten.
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

    # Kontrolle: eigene Wegsuche muss zu schulze_decisive passen
    assert (a2, b2) == (a, b), "Wegstärken passen nicht zu schulze_decisive"

    return {
        "winner": s,
        "other": other,
        "names": " + ".join(names),
        "forward": forward,
        "backward": backward,
        "green": (edge_g, a),
        "red": (edge_r, b),
    }


# --------------------------------------------------
# 2. Kantenbeschriftungen
# --------------------------------------------------

def create_edge_labels(edges, labels, trace, step):
    """
    Noch nicht untersuchte Kanten zeigen nur ihr Gewicht.
    Untersuchte Kanten zeigen 'Schritt: Gewicht' und bei
    verworfenen Kanten darunter den Grund.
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
    Beschriftung bei 30 % der Kante (nahe am Sieger, wie in
    visualizedata.py), leicht seitlich versetzt.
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


# --------------------------------------------------
# 3. River / Ranked Pairs: einen Schritt zeichnen
# --------------------------------------------------

def draw_trace(
    ax, edges, labels, trace, n, title, step,
    divergence_edge=None, winner=None, schulze_winner=None,
):
    """
    hellgrau:         noch nicht untersuchte Kanten
    dunkel:           aufgenommene Kanten
    grau gestrichelt: verworfene Kanten
    orange:           erste Abweichung River / Ranked Pairs
    Knoten:           nur im letzten Schritt gefärbt (Gewinner)
    """
    graph = nx.DiGraph()
    graph.add_nodes_from(range(n))
    graph.add_edges_from(edges)

    positions = pentagon_layout(n)
    current_trace = trace[:step]

    accepted_edges = [i["edge"] for i in current_trace if i["accepted"]]
    rejected_edges = [i["edge"] for i in current_trace if not i["accepted"]]

    final = step == len(trace)
    node_colors = []
    for node in range(n):
        if final and winner is not None and node in winner_list(winner):
            is_schulze = (schulze_winner is not None
                          and node in winner_list(schulze_winner))
            node_colors.append(COLOR_NODE_S if is_schulze else COLOR_NODE_OTHER)
        else:
            node_colors.append(COLOR_NODE_DEFAULT)

    nx.draw_networkx_edges(
        graph, positions, edgelist=edges,
        edge_color=COLOR_UNTESTED, width=1.2,
        arrows=True, arrowsize=18, node_size=500, ax=ax,
    )

    nx.draw_networkx_edges(
        graph, positions,
        edgelist=[e for e in accepted_edges if e != divergence_edge],
        edge_color=COLOR_ACCEPTED, width=2.8,
        arrows=True, arrowsize=18, node_size=500, ax=ax,
    )

    nx.draw_networkx_edges(
        graph, positions,
        edgelist=[e for e in rejected_edges if e != divergence_edge],
        edge_color=COLOR_REJECTED, width=1.8, style="dashed",
        arrows=True, arrowsize=18, node_size=500, ax=ax,
    )

    if divergence_edge is not None:
        for item in current_trace:
            if item["edge"] == divergence_edge:
                nx.draw_networkx_edges(
                    graph, positions,
                    edgelist=[divergence_edge],
                    edge_color=COLOR_RT, width=3.5,
                    style="solid" if item["accepted"] else "dashed",
                    arrows=True, arrowsize=20, node_size=500, ax=ax,
                )
                break

    nx.draw_networkx_nodes(
        graph, positions,
        node_color=node_colors, node_size=500, ax=ax,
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


# --------------------------------------------------
# 4. Schulze zeichnen
# --------------------------------------------------

def draw_schulze(ax, edges, labels, n, schulze_winner, comparison):
    """
    hell + dick grün:  stärkster Weg vom Schulze-Gewinner zum anderen Gewinner,
                       die Engpasskante dunkelgrün
    hell + dick rot:   stärkster Gegenweg, die Engpasskante dunkelrot
    """
    graph = nx.DiGraph()
    graph.add_nodes_from(range(n))
    graph.add_edges_from(edges)

    positions = pentagon_layout(n)
    weight_text = {edge: str(w) for edge, w in zip(edges, labels)}

    nx.draw_networkx_edges(
        graph, positions, edgelist=edges,
        edge_color=COLOR_UNTESTED, width=1.2,
        arrows=True, arrowsize=18, node_size=500, ax=ax,
    )

    node_colors = [COLOR_NODE_DEFAULT] * n
    node_colors[schulze_winner] = COLOR_NODE_S

    if comparison is not None:
        edge_g, a = comparison["green"]
        edge_r, b = comparison["red"]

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
                arrows=True, arrowsize=18, node_size=500, ax=ax,
            )

        weight_text[edge_g] = f"{a}\nEngpass"
        weight_text[edge_r] = f"{b}\nEngpass"
        node_colors[comparison["other"]] = COLOR_NODE_OTHER

        title = (f"Schulze: Gewinner {winner_name(schulze_winner)}\n"
                 f"stärkste Wege {node_name(comparison['winner'])}↔"
                 f"{node_name(comparison['other'])}")
    else:
        title = f"Schulze: Gewinner {winner_name(schulze_winner)}"

    nx.draw_networkx_nodes(
        graph, positions,
        node_color=node_colors, node_size=500, ax=ax,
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


# --------------------------------------------------
# 5. Caption und Legende
# --------------------------------------------------

def caption(divergence, river_trace, comparison):
    lines = []

    if divergence is None:
        lines.append("River und Ranked Pairs treffen alle Kantenentscheidungen gleich.")
    else:
        _, (u, v), weight = divergence
        reason = next(
            (i["reason"] for i in river_trace if i["edge"] == (u, v)), "?"
        )
        lines.append(f"orange {node_name(u)}→{node_name(v)} ({weight}): "
                     f"Ranked Pairs nimmt auf, River nicht ({reason})")

    if comparison is not None:
        edge_g, a = comparison["green"]
        edge_r, b = comparison["red"]
        lines.append(
            f"Schulze vs. {comparison['names']} "
            f"({node_name(comparison['winner'])} gegen {node_name(comparison['other'])}): "
            f"grün {edge_name(edge_g)} ({a}) > rot {edge_name(edge_r)} ({b})"
        )

    return "\n".join(lines)


def create_legend():
    return [
        Line2D([0], [0], color=COLOR_ACCEPTED, lw=3,
               label="aufgenommene Kante (Beschriftung: Schritt: Gewicht)"),
        Line2D([0], [0], color=COLOR_REJECTED, lw=2, linestyle="--",
               label="verworfene Kante (darunter der Grund: cycle oder branching)"),
        Line2D([0], [0], color=COLOR_RT, lw=3,
               label="erste Abweichung River/Ranked Pairs"),
        Line2D([0], [0], color=COLOR_S_WIN, lw=4,
               label="Schulze: Engpass des stärksten Weges vom Schulze-Gewinner (Weg hellgrün)"),
        Line2D([0], [0], color=COLOR_S_LOSE, lw=4,
               label="Gegenweg: Engpass des stärksten Weges zum Schulze-Gewinner (Weg hellrot)"),
        Line2D([0], [0], marker="o", linestyle="", markersize=10,
               markerfacecolor=COLOR_NODE_S, markeredgecolor="grey",
               label="Knoten: Schulze-Gewinner"),
        Line2D([0], [0], marker="o", linestyle="", markersize=10,
               markerfacecolor=COLOR_NODE_OTHER, markeredgecolor="grey",
               label="Knoten: Gewinner eines anderen Verfahrens"),
    ]


# --------------------------------------------------
# 6. Alle drei Verfahren vergleichen
# --------------------------------------------------

def visualize_traces(edges, labels, n, filename, steps=False):
    """
    Spalte 1: River, Spalte 2: Ranked Pairs, Spalte 3: Schulze.
    steps=False: nur der Endstand (eine Zeile).
    steps=True:  jede Zeile ein weiterer Schritt von River/Ranked Pairs;
                 Schulze hat keine Schritte und steht in der letzten Zeile.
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

    total = len(edges)   # beide Verfahren prüfen alle Kanten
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
                title = f"{name}: Gewinner {winner_name(winner)}"
            else:
                title = f"{name} – Schritt {step}"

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
    print(f"Gespeichert: {filename}")


# --------------------------------------------------
# 7. Programm starten
# --------------------------------------------------

def main():
    n = 4

    orientations = create_all_orientations(create_hamiltonian_cycle_graph(n))
    forms = canonical_form(orientations)

    # Reihenfolge der Kanten: A→D, B→A, C→A, C→B, D→B, D→C
    labels = (4, 6, 5, 1, 3, 2)

    for number, form in enumerate(forms, start=1):
        edges = edge_list(form, n)

        visualize_traces(edges, labels, n,
                         f"plots/trace_form_{number}_final_{labels}.png")
        visualize_traces(edges, labels, n,
                         f"plots/trace_form_{number}_steps_{labels}.png", steps=True)


if __name__ == "__main__":
    main()