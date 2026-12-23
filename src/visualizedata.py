"""
visualizedata.py
================

What it does:
    Draws every deviating weighted tournament stored in the database as a
    small picture and collects nine pictures per page (PNG files). Edges
    are coloured by their role:
        orange  first edge that Ranked Pairs keeps and River rejects
        green   bottleneck edge of the strongest Schulze path from the
                Schulze winner to the other winner
        red     bottleneck edge of the strongest path back
    Winner nodes are coloured and labelled with the methods that chose them
    (S = Schulze, R = River, RP = Ranked Pairs).

Why it is needed:
    The tables of analyzedata_n4.py count the decisive edges; these pictures
    show them in the tournament. They are the appendix of the thesis (all 101
    deviating cases for n = 4) and help to find typical patterns by eye.
    visualizetrace.py explains ONE case in detail; this script shows ALL.

What we hope to learn:
    Which structures repeat from case to case: which edges are orange,
    green or red, and where do the winners sit?

Inputs:
    turniere.db (table "results", written by comparedata.py). It contains
    only the deviating cases.

Outputs:
    PNG files in the folder "plots", named
    n<n>_<category>_<page number>.png, for example n4_schulze_river_01.png.

How to run:
    python visualizedata.py
"""

import os
import re
import sqlite3

import matplotlib.pyplot as plt
import networkx as nx

from matplotlib.lines import Line2D
from tournamentsclasses import pentagon_layout, node_name, edge_name
from reporting import print_program_header


# ============================================================
# 1. SETTINGS
# ============================================================

# Colours of the edges
COLOR_RT = "orange"
COLOR_S_WIN = "green"
COLOR_S_LOSE = "red"
COLOR_DEFAULT = "grey"

# Colours of the winner nodes
COLOR_NODE_S = "#a8e6a1"
COLOR_NODE_OTHER = "#f5a3a3"
COLOR_NODE_DEFAULT = "lightgrey"

# Order of the result categories in the output
CATEGORY_ORDER = [
    "Schulze=River",
    "Schulze=Tideman",
    "River=Tideman",
    "Different Winners",
]

# Drawing settings
NODE_SIZE = 500
EDGE_WIDTH = 1.2
HIGHLIGHT_WIDTH = 3.5
PER_PAGE = 9


# ============================================================
# 2. PROCESSING THE DATABASE TEXT
# ============================================================

def parse_edge(text):
    """
    Purpose:
        Convert one edge from the database format into Python data.

    Inputs:
        text: Text like "2>0:7" (edge 2 -> 0 with weight 7).

    Returns:
        Tuple (edge, weight), for example ((2, 0), 7).

    Editable:
        The edge format can be changed here.
    """
    pair, weight = text.strip().split(":")

    start, end = pair.split(">")

    return (int(start), int(end)), int(weight)


def parse_edges(text):
    """
    Purpose:
        Convert several edges from the database into a list.

    Inputs:
        text: Edges separated by commas, for example "0>3:2, 1>0:4".

    Returns:
        List of (edge, weight) tuples.

    Editable:
        The separator between edges can be changed here.
    """
    edges = []

    for part in text.split(","):
        edges.append(parse_edge(part))

    return edges


def winner_nodes(text):
    """
    Purpose:
        Read the winner numbers from a database text.

    Inputs:
        text: A winner such as "2" or "(0, 2)".

    Returns:
        List of node numbers, for example [0, 2].
    """
    numbers = re.findall(r"\d+", text)

    winners = []

    for number in numbers:
        winners.append(int(number))

    return winners


def winner_text(text):
    """
    Purpose:
        Convert winner numbers from the database into letters.

    Inputs:
        text: A winner such as "2" or "(0, 2)".

    Returns:
        "C" for "2", "A/C" for "(0, 2)".

    Editable:
        The separator between several winners can be changed here.
    """
    names = []

    for winner in winner_nodes(text):
        names.append(node_name(winner))

    return "/".join(names)


# ============================================================
# 3. EVALUATING EDGES AND NODES
# ============================================================

def mark_river_difference(row, colors):
    """
    Purpose:
        Mark the first edge on which River and Ranked Pairs differ (orange).

    Inputs:
        row: One row of the database.
        colors: Dict {edge: colour}; it is changed in place.

    Returns:
        Nothing.
    """
    text = row["decisive_rt"]

    if text == "-":
        return

    edge, _ = parse_edge(text)

    colors[edge] = COLOR_RT


def mark_schulze_difference(text, colors):
    """
    Purpose:
        Mark the decisive edges of one Schulze comparison.

    Inputs:
        text: Database text "green edge | red edge" (or "-").
        colors: Dict {edge: colour}; it is changed in place.

    Returns:
        Nothing.
    """
    if "|" not in text:
        return

    winner_side, loser_side = text.split("|")

    winner_edge, _ = parse_edge(winner_side)
    loser_edge, _ = parse_edge(loser_side)

    colors[winner_edge] = COLOR_S_WIN
    colors[loser_edge] = COLOR_S_LOSE


def highlights(row):
    """
    Purpose:
        Decide which edges of the tournament are highlighted in colour.

    Inputs:
        row: One row of the database.

    Returns:
        Dict {edge: colour} for all highlighted edges.
    """
    colors = {}

    # River vs. Ranked Pairs
    mark_river_difference(row, colors)

    # Schulze vs. River
    mark_schulze_difference(row["decisive_s_river"], colors)

    # Schulze vs. Ranked Pairs
    mark_schulze_difference(row["decisive_s_tideman"], colors)

    return colors


def node_styles(row):
    """
    Purpose:
        Decide the colour of every winner node and which methods chose it.

    Inputs:
        row: One row of the database.

    Returns:
        (colours, methods): a dict {node: colour} and a dict
        {node: ["S", "R", "RP"] (the methods that chose it)}.
    """
    schulze_winners = winner_nodes(row["schulze"])

    # Winners of the three methods
    methods = {
        "S": winner_nodes(row["schulze"]),
        "R": winner_nodes(row["river"]),
        "RP": winner_nodes(row["tideman"]),
    }

    # Which methods chose which node?
    node_methods = {}

    for method, winners in methods.items():
        for winner in winners:
            if winner not in node_methods:
                node_methods[winner] = []

            node_methods[winner].append(method)

    # Green if the Schulze winner, pink otherwise
    colors = {}

    for node in node_methods:
        if node in schulze_winners:
            colors[node] = COLOR_NODE_S
        else:
            colors[node] = COLOR_NODE_OTHER

    return colors, node_methods


# ============================================================
# 4. TEXT UNDER AND ABOVE THE PICTURE
# ============================================================

def caption(row):
    """
    Purpose:
        Write the explanation of the coloured edges under a tournament.

    Inputs:
        row: One row of the database.

    Returns:
        Text with one line per explanation.
    """
    lines = []

    # River vs. Ranked Pairs
    if row["decisive_rt"] != "-":
        edge, weight = parse_edge(row["decisive_rt"])

        lines.append(
            f"orange {edge_name(edge)} ({weight}): "
            f"Ranked Pairs keeps it, River rejects it"
        )

    # Merge Schulze comparisons that have the same decisive edges
    schulze_texts = {}

    comparisons = [
        ("decisive_s_river", "River"),
        ("decisive_s_tideman", "Ranked Pairs"),
    ]

    for column, method in comparisons:
        text = row[column]

        if "|" in text:
            if text not in schulze_texts:
                schulze_texts[text] = []

            schulze_texts[text].append(method)

    for text, methods in schulze_texts.items():
        winner_side, loser_side = text.split("|")

        winner_edge, winner_weight = parse_edge(winner_side)
        loser_edge, loser_weight = parse_edge(loser_side)

        lines.append(
            f"Schulze vs. {' + '.join(methods)}: "
            f"green {edge_name(winner_edge)} ({winner_weight}) > "
            f"red {edge_name(loser_edge)} ({loser_weight})"
        )

    return "\n".join(lines)


def draw_title(ax, row):
    """
    Purpose:
        Write the title of a tournament picture.

    Inputs:
        ax: Drawing area. row: One row of the database.

    Returns:
        Nothing.

    Editable:
        Text, font size and order of the information.
    """
    title = (
        f"Tournament class {row['tournament']} | {row['category']}\n"
        f"Schulze: {winner_text(row['schulze'])}, "
        f"River: {winner_text(row['river'])}, "
        f"Ranked Pairs: {winner_text(row['tideman'])}"
    )

    ax.set_title(title, fontsize=8)


# ============================================================
# 5. BUILDING THE GRAPH
# ============================================================

def create_graph(row, n):
    """
    Purpose:
        Build a directed graph with weights from one database row.

    Inputs:
        row: One row of the database. n: Number of nodes.

    Returns:
        A networkx DiGraph; every edge carries its weight.
    """
    graph = nx.DiGraph()

    graph.add_nodes_from(range(n))

    for (start, end), weight in parse_edges(row["edge"]):
        graph.add_edge(start, end, weight=weight)

    return graph


# ============================================================
# 6. DRAWING NODES
# ============================================================

def draw_nodes(graph, positions, ax, row):
    """
    Purpose:
        Draw all nodes with their letters. Winner nodes are coloured and
        marked with the methods that chose them.

    Inputs:
        graph: The tournament graph. positions: Node positions.
        ax: Drawing area. row: One row of the database.

    Returns:
        Dict {node: methods that chose it}.
    """
    node_colors, methods = node_styles(row)

    colors = [node_colors.get(node, COLOR_NODE_DEFAULT)
              for node in graph.nodes()]

    nx.draw_networkx_nodes(
        graph, positions, ax=ax,
        node_color=colors, node_size=NODE_SIZE,
    )

    nx.draw_networkx_labels(
        graph, positions, ax=ax,
        labels={node: node_name(node) for node in graph.nodes()},
        font_weight="bold",
    )

    # Write the method abbreviations below the winner nodes
    for node, abbreviations in methods.items():
        x, y = positions[node]

        ax.text(
            x, y - 0.17,
            "+".join(abbreviations),
            ha="center", va="top",
            fontsize=7, fontweight="bold",
        )

    return methods


# ============================================================
# 7. DRAWING EDGES
# ============================================================

def draw_edges(graph, positions, ax, marked_edges):
    """
    Purpose:
        Draw all edges and their weights.

    Inputs:
        graph: The tournament graph. positions: Node positions.
        ax: Drawing area.
        marked_edges: Dict {edge: colour} of the highlighted edges.

    Returns:
        Nothing.

    Editable:
        Colours, line widths, arrow size and position of the weights.
    """
    colors = []
    widths = []

    for edge in graph.edges():
        if edge in marked_edges:
            colors.append(marked_edges[edge])
            widths.append(HIGHLIGHT_WIDTH)
        else:
            colors.append(COLOR_DEFAULT)
            widths.append(EDGE_WIDTH)

    nx.draw_networkx_edges(
        graph, positions, ax=ax,
        edge_color=colors, width=widths,
        arrowsize=15, node_size=NODE_SIZE,
    )

    # Weights at 30 % of the edge (near the winner of the edge)
    edge_labels = {edge: graph.edges[edge]["weight"] for edge in graph.edges()}

    nx.draw_networkx_edge_labels(
        graph, positions, ax=ax,
        edge_labels=edge_labels,
        label_pos=0.3, font_size=8, rotate=False,
    )


# ============================================================
# 8. ONE TOURNAMENT
# ============================================================

def draw_tournament(ax, row, n):
    """
    Purpose:
        Draw one complete tournament: nodes, coloured edges, title and
        explanation.

    Inputs:
        ax: Drawing area. row: One row of the database. n: Number of nodes.

    Returns:
        Nothing.
    """
    graph = create_graph(row, n)
    positions = pentagon_layout(n)
    marked_edges = highlights(row)

    draw_nodes(graph, positions, ax, row)
    draw_edges(graph, positions, ax, marked_edges)
    draw_title(ax, row)

    # Explanation below the tournament
    ax.text(
        0.5, -0.02,
        caption(row),
        transform=ax.transAxes,
        ha="center", va="top", fontsize=6.5,
    )

    ax.axis("off")
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.35, 1.35)


# ============================================================
# 9. LEGEND
# ============================================================

def create_legend():
    """
    Purpose:
        Create the legend of the pictures.

    Inputs:
        None.

    Returns:
        List of matplotlib legend handles.
    """
    return [
        Line2D([0], [0], color=COLOR_S_WIN, lw=3,
               label="Schulze path: bottleneck of the strongest path from the Schulze winner"),
        Line2D([0], [0], color=COLOR_S_LOSE, lw=3,
               label="Reverse path: bottleneck of the strongest path back to the Schulze winner"),
        Line2D([0], [0], color=COLOR_RT, lw=3,
               label="River / Ranked Pairs: first different edge"),
        Line2D([0], [0], color=COLOR_DEFAULT, lw=1.2,
               label="Other edges: arrow points to the loser, number = weight"),
        Line2D([0], [0], marker="o", linestyle="", markersize=10,
               markerfacecolor=COLOR_NODE_S, markeredgecolor="grey",
               label="Schulze winner"),
        Line2D([0], [0], marker="o", linestyle="", markersize=10,
               markerfacecolor=COLOR_NODE_OTHER, markeredgecolor="grey",
               label="Winner of another method"),
        Line2D([0], [0], linestyle="",
               label="S = Schulze, R = River, RP = Ranked Pairs"),
    ]


# ============================================================
# 10. SAVING SEVERAL TOURNAMENTS AS PICTURES
# ============================================================

def save_pages(rows, n, prefix="plots/deviation", per_page=PER_PAGE):
    """
    Purpose:
        Draw many tournaments and save them as PNG pages of nine pictures.

    Inputs:
        rows: List of database rows. n: Number of nodes.
        prefix: Beginning of the file name (with folder).
        per_page: Number of tournaments per page (the grid is 3 x 3, so
            this must not exceed 9).

    Returns:
        Nothing (the files are written).

    Editable:
        Pictures per page, size, resolution and location.
    """
    legend_items = create_legend()

    for page_start in range(0, len(rows), per_page):
        page_number = page_start // per_page + 1

        chunk = rows[page_start:page_start + per_page]

        fig, axes = plt.subplots(3, 3, figsize=(13, 15))
        axes = axes.flatten()

        for ax, row in zip(axes, chunk):
            draw_tournament(ax, row, n)

        # Hide the unused panels
        for ax in axes[len(chunk):]:
            ax.axis("off")

        fig.legend(
            handles=legend_items, loc="lower center",
            ncol=1, fontsize=8, frameon=False,
        )

        fig.tight_layout(rect=(0, 0.11, 1, 1))

        fig.savefig(f"{prefix}_{page_number:02d}.png", dpi=150)
        plt.close(fig)


# ============================================================
# 11. LOADING THE DATABASE
# ============================================================

def load_rows(db_path, n, category=None):
    """
    Purpose:
        Load the results from the SQLite database, sorted by category and
        tournament class.

    Inputs:
        db_path: Path of the database file. n: Number of nodes.
        category: Optional category; only those rows are loaded.

    Returns:
        Sorted list of database rows.

    Editable:
        The query and the sort order.
    """
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row

    query = "SELECT rowid AS id, * FROM results"

    if category is not None:
        rows = connection.execute(
            query + " WHERE category = ?", (category,)
        ).fetchall()
    else:
        rows = connection.execute(query).fetchall()

    connection.close()

    def sort_key(row):
        category_rank = CATEGORY_ORDER.index(row["category"])

        edge_order = (
            row["decisive_rt"],
            row["decisive_s_river"],
            row["decisive_s_tideman"],
            row["id"],
        )

        if n == 4:
            return (category_rank, row["tournament"]) + edge_order

        return (row["tournament"], category_rank) + edge_order

    return sorted(rows, key=sort_key)


# ============================================================
# 12. GROUPING THE RESULTS
# ============================================================

def create_groups(rows, n):
    """
    Purpose:
        Split the results into groups: one per category (n = 4) or one per
        tournament class and category (n = 5).

    Inputs:
        rows: All database rows. n: Number of nodes.

    Returns:
        List of (group name, rows of the group).
    """
    groups = []

    if n == 4:
        for category in CATEGORY_ORDER:
            group = [row for row in rows if row["category"] == category]
            groups.append((category, group))
    else:
        tournaments = sorted({row["tournament"] for row in rows})

        for tournament in tournaments:
            for category in CATEGORY_ORDER:
                group = [row for row in rows
                         if row["tournament"] == tournament
                         and row["category"] == category]

                groups.append((f"T{tournament}_{category}", group))

    return groups


# ============================================================
# 13. MAIN PROGRAM
# ============================================================

def main():
    """
    Purpose:
        Create the pictures of all deviating tournaments.

    Inputs:
        None (settings are at the top of the function).

    Returns:
        Nothing.

    Editable:
        n, the database path and the output folder.
    """
    n = 4
    db_path = "turniere.db"
    output_folder = "plots"

    print_program_header(
        "visualizedata.py",
        "Draws every deviating weighted tournament from the database and "
        "colours the decisive edges (orange, green, red).",
        "The tables count the decisive edges; the pictures show them in "
        "the tournament (appendix of the thesis).",
        "Recognise typical patterns by eye: which edges are decisive and "
        "where the winners sit.",
    )

    os.makedirs(output_folder, exist_ok=True)

    rows = load_rows(db_path, n)
    print(f"\nLoaded {len(rows)} deviating cases from {db_path}.")

    for name, group in create_groups(rows, n):
        if not group:
            continue

        # Name of the output files, for example "schulze_river"
        short_name = name.replace("=", "_").replace(" ", "_").lower()

        print(f"Drawing {len(group):3d} cases of category {name} ...")

        save_pages(group, n, prefix=f"{output_folder}/n{n}_{short_name}")

    print(f"\nDone. Pictures are in the folder '{output_folder}'.")


if __name__ == "__main__":
    main()
