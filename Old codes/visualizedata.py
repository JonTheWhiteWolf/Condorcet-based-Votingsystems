import os
import re
import sqlite3

import matplotlib.pyplot as plt
import networkx as nx

from matplotlib.lines import Line2D
from tournamentsclasses import pentagon_layout, node_name


# ============================================================
# 1. EINSTELLUNGEN
# ============================================================

# Farben für die verschiedenen Kanten
COLOR_RT = "orange"
COLOR_S_WIN = "green"
COLOR_S_LOSE = "red"
COLOR_DEFAULT = "grey"

# Farben für die Gewinnerknoten
COLOR_NODE_S = "#a8e6a1"
COLOR_NODE_OTHER = "#f5a3a3"
COLOR_NODE_DEFAULT = "lightgrey"

# Reihenfolge der Ergebniskategorien
CATEGORY_ORDER = [
    "Schulze=River",
    "Schulze=Tideman",
    "River=Tideman",
    "Different Winners",
]

# Einstellungen für die Darstellung
NODE_SIZE = 500
EDGE_WIDTH = 1.2
HIGHLIGHT_WIDTH = 3.5
PER_PAGE = 9


# ============================================================
# 2. DATEN VERARBEITEN
# ============================================================

def parse_edge(text):
    """
    Aufgabe:
        Wandelt eine Kante aus dem Datenbankformat in Python-Daten um.

    Eingaben:
        text: Text wie "2>0:7".

    Rückgabe:
        Ein Tupel aus Kante und Gewicht.
        Beispiel: ((2, 0), 7).

    Änderbar:
        Das Format der Kanten kann hier angepasst werden.
    """

    pair, weight = text.strip().split(":")

    start, end = pair.split(">")

    start = int(start)
    end = int(end)
    weight = int(weight)

    edge = (start, end)

    return edge, weight


def parse_edges(text):
    """
    Aufgabe:
        Wandelt mehrere Kanten aus einem Text in eine Liste um.

    Eingaben:
        text: Text mit mehreren Kanten, getrennt durch Kommas.

    Rückgabe:
        Eine Liste mit Kanten und ihren Gewichten.

    Änderbar:
        Das Trennzeichen zwischen den Kanten kann angepasst werden.
    """

    parts = text.split(",")

    edges = []

    for part in parts:
        edge = parse_edge(part)
        edges.append(edge)

    return edges


def winner_nodes(text):
    """
    Aufgabe:
        Liest die Nummern der Gewinner aus einem Text.

    Eingaben:
        text: Gewinnernummer, beispielsweise "2" oder "(0, 2)".

    Rückgabe:
        Eine Liste mit den Gewinnernummern.
        Beispiel: [0, 2].

    Änderbar:
        Die Verarbeitung des Gewinnerformats kann angepasst werden.
    """

    numbers = re.findall(r"\d+", text)

    winners = []

    for number in numbers:
        winners.append(int(number))

    return winners


def winner_text(text):
    """
    Aufgabe:
        Wandelt Gewinnernummern in Buchstaben um.

    Eingaben:
        text: Gewinnernummern als Text.

    Rückgabe:
        Die Gewinner als Buchstaben.
        Beispiel: "(0, 2)" wird zu "A/C".

    Änderbar:
        Das Trennzeichen zwischen mehreren Gewinnern kann geändert werden.
    """

    winners = winner_nodes(text)

    names = []

    for winner in winners:
        name = node_name(winner)
        names.append(name)

    result = "/".join(names)

    return result


def edge_name(edge):
    """
    Aufgabe:
        Wandelt eine Kante in eine lesbare Darstellung um.

    Eingaben:
        edge: Ein Tupel mit Start- und Endknoten.

    Rückgabe:
        Einen Text wie "A→B".

    Änderbar:
        Das Pfeilsymbol kann ausgetauscht werden.
    """

    start = node_name(edge[0])
    end = node_name(edge[1])

    return f"{start}→{end}"


# ============================================================
# 3. KANTEN UND KNOTEN AUSWERTEN
# ============================================================

def mark_river_difference(row, colors):
    """
    Aufgabe:
        Markiert die erste Abweichung zwischen River und Ranked Pairs.

    Eingaben:
        row: Eine Zeile aus der Datenbank.
        colors: Dictionary mit den Farben der Kanten.

    Rückgabe:
        Kein direkter Rückgabewert.
        Das übergebene Dictionary wird verändert.

    Änderbar:
        Die Farbe für diese Abweichung kann geändert werden.
    """

    text = row["decisive_rt"]

    if text == "-":
        return

    edge, weight = parse_edge(text)

    colors[edge] = COLOR_RT


def mark_schulze_difference(text, colors):
    """
    Aufgabe:
        Markiert die entscheidenden Kanten eines Schulze-Vergleichs.

    Eingaben:
        text: Text mit Gewinner- und Gegenkante.
        colors: Dictionary mit den Farben der Kanten.

    Rückgabe:
        Kein direkter Rückgabewert.
        Das Dictionary wird verändert.

    Änderbar:
        Die Farben für Gewinner- und Gegenkante können geändert werden.
    """

    if "|" not in text:
        return

    winner_side, loser_side = text.split("|")

    winner_edge, winner_weight = parse_edge(winner_side)
    loser_edge, loser_weight = parse_edge(loser_side)

    colors[winner_edge] = COLOR_S_WIN
    colors[loser_edge] = COLOR_S_LOSE


def highlights(row):
    """
    Aufgabe:
        Bestimmt, welche Kanten im Turnier farbig hervorgehoben werden.

    Eingaben:
        row: Eine Zeile aus der Datenbank.

    Rückgabe:
        Ein Dictionary.
        Jede Kante erhält ihre entsprechende Farbe.

    Änderbar:
        Hier kann festgelegt werden, welche Kanten hervorgehoben werden.
    """

    colors = {}

    # River und Ranked Pairs vergleichen
    mark_river_difference(row, colors)

    # Schulze und River vergleichen
    mark_schulze_difference(
        row["decisive_s_river"],
        colors
    )

    # Schulze und Ranked Pairs vergleichen
    mark_schulze_difference(
        row["decisive_s_tideman"],
        colors
    )

    return colors


def node_styles(row):
    """
    Aufgabe:
        Bestimmt die Farben und Verfahren der Gewinnerknoten.

    Eingaben:
        row: Eine Zeile aus der Datenbank.

    Rückgabe:
        Zwei Dictionaries:
        1. Farben der Knoten.
        2. Verfahren, die den jeweiligen Knoten als Gewinner haben.

    Änderbar:
        Farben und Kürzel der Verfahren können angepasst werden.
    """

    schulze_winners = winner_nodes(row["schulze"])

    # Gewinner der einzelnen Verfahren sammeln
    methods = {}

    methods["S"] = winner_nodes(row["schulze"])
    methods["R"] = winner_nodes(row["river"])
    methods["RP"] = winner_nodes(row["tideman"])

    # Verfahren den jeweiligen Knoten zuordnen
    node_methods = {}

    for method, winners in methods.items():

        for winner in winners:

            if winner not in node_methods:
                node_methods[winner] = []

            node_methods[winner].append(method)

    # Farben für die Knoten festlegen
    colors = {}

    for node in node_methods:

        if node in schulze_winners:
            colors[node] = COLOR_NODE_S
        else:
            colors[node] = COLOR_NODE_OTHER

    return colors, node_methods


# ============================================================
# 4. BESCHRIFTUNGEN ERSTELLEN
# ============================================================

def caption(row):
    """
    Aufgabe:
        Erstellt eine Erklärung für die farbig markierten Kanten.

    Eingaben:
        row: Eine Zeile aus der Datenbank.

    Rückgabe:
        Einen Text mit den Erklärungen der Abweichungen.

    Änderbar:
        Die Formulierungen und die Reihenfolge der Erklärungen
        können verändert werden.
    """

    lines = []

    # Abweichung zwischen River und Ranked Pairs
    if row["decisive_rt"] != "-":

        edge, weight = parse_edge(row["decisive_rt"])

        explanation = (
            f" {edge_name(edge)} ({weight}): "
            f"Ranked Pairs nimmt auf, River nicht"
        )

        lines.append(explanation)

    # Schulze-Vergleiche zusammenfassen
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

    # Erklärungen für die Schulze-Vergleiche erstellen
    for text, methods in schulze_texts.items():

        winner_side, loser_side = text.split("|")

        winner_edge, winner_weight = parse_edge(winner_side)
        loser_edge, loser_weight = parse_edge(loser_side)

        method_names = " + ".join(methods)

        explanation = (
            f"Schulze vs. {method_names}: "
            f" {edge_name(winner_edge)} ({winner_weight}) > "
            f" {edge_name(loser_edge)} ({loser_weight})"
        )

        lines.append(explanation)

    return "\n".join(lines)


def draw_title(ax, row):
    """
    Aufgabe:
        Zeichnet die Überschrift eines Turniers.

    Eingaben:
        ax: Die Zeichenfläche.
        row: Eine Zeile aus der Datenbank.

    Rückgabe:
        Kein direkter Rückgabewert.

    Änderbar:
        Überschrift, Schriftgröße und Reihenfolge der Informationen
        können angepasst werden.
    """

    title = (
        f"Turnierklasse {row['tournament']} | {row['category']}\n"
        f"Schulze: {winner_text(row['schulze'])}, "
        f"River: {winner_text(row['river'])}, "
        f"Ranked Pairs: {winner_text(row['tideman'])}"
    )

    ax.set_title(title, fontsize=8)


# ============================================================
# 5. GRAPH ERSTELLEN
# ============================================================

def create_graph(row, n):
    """
    Aufgabe:
        Erstellt aus den Daten eines Turniers einen gerichteten Graphen.

    Eingaben:
        row: Eine Zeile aus der Datenbank.
        n: Anzahl der Knoten.

    Rückgabe:
        Einen NetworkX-Graphen mit Knoten und gewichteten Kanten.

    Änderbar:
        Die Anzahl der Knoten und die Darstellung der Kanten
        können unabhängig von den Zeichenfunktionen verändert werden.
    """

    weighted_edges = parse_edges(row["edge"])

    graph = nx.DiGraph()

    # Alle Knoten hinzufügen
    graph.add_nodes_from(range(n))

    # Alle Kanten mit ihren Gewichten hinzufügen
    for edge, weight in weighted_edges:

        start = edge[0]
        end = edge[1]

        graph.add_edge(start, end, weight=weight)

    return graph


# ============================================================
# 6. KNOTEN ZEICHNEN
# ============================================================

def draw_nodes(graph, positions, ax, row):
    """
    Aufgabe:
        Zeichnet alle Knoten und ihre Beschriftungen.

    Eingaben:
        graph: Der gerichtete Turniergraph.
        positions: Positionen der Knoten.
        ax: Die Zeichenfläche.
        row: Eine Zeile aus der Datenbank.

    Rückgabe:
        Die Verfahren, die jeden Knoten als Gewinner haben.

    Änderbar:
        Knotengröße, Farben, Beschriftungen und Schriftgröße
        können angepasst werden.
    """

    node_colors, methods = node_styles(row)

    # Farben für alle Knoten bestimmen
    colors = []

    for node in graph.nodes():

        color = node_colors.get(node, COLOR_NODE_DEFAULT)

        colors.append(color)

    # Knoten zeichnen
    nx.draw_networkx_nodes(
        graph,
        positions,
        ax=ax,
        node_color=colors,
        node_size=NODE_SIZE
    )

    # Namen der Knoten festlegen
    labels = {}

    for node in graph.nodes():
        labels[node] = node_name(node)

    # Namen zeichnen
    nx.draw_networkx_labels(
        graph,
        positions,
        ax=ax,
        labels=labels,
        font_weight="bold"
    )

    # Kürzel der Verfahren unter den Knoten anzeigen
    for node, abbreviations in methods.items():

        x, y = positions[node]

        method_text = "+".join(abbreviations)

        ax.text(
            x,
            y - 0.17,
            method_text,
            ha="center",
            va="top",
            fontsize=7,
            fontweight="bold"
        )

    return methods


# ============================================================
# 7. KANTEN ZEICHNEN
# ============================================================

def draw_edges(graph, positions, ax, marked_edges):
    """
    Aufgabe:
        Zeichnet alle Kanten und ihre Gewichte.

    Eingaben:
        graph: Der gerichtete Turniergraph.
        positions: Positionen der Knoten.
        ax: Die Zeichenfläche.
        marked_edges: Dictionary mit den Farben der wichtigen Kanten.

    Rückgabe:
        Kein direkter Rückgabewert.

    Änderbar:
        Farben, Linienstärken, Pfeilgröße und Position der Gewichte
        können angepasst werden.
    """

    colors = []
    widths = []

    # Farbe und Breite für jede Kante bestimmen
    for edge in graph.edges():

        if edge in marked_edges:
            colors.append(marked_edges[edge])
            widths.append(HIGHLIGHT_WIDTH)

        else:
            colors.append(COLOR_DEFAULT)
            widths.append(EDGE_WIDTH)

    # Kanten zeichnen
    nx.draw_networkx_edges(
        graph,
        positions,
        ax=ax,
        edge_color=colors,
        width=widths,
        arrowsize=15,
        node_size=NODE_SIZE
    )

    # Gewichte der Kanten anzeigen
    edge_labels = {}

    for edge in graph.edges():

        weight = graph.edges[edge]["weight"]

        edge_labels[edge] = weight

    nx.draw_networkx_edge_labels(
        graph,
        positions,
        ax=ax,
        edge_labels=edge_labels,
        label_pos=0.3,
        font_size=8,
        rotate=False
    )


# ============================================================
# 8. EINZELNES TURNIER ZEICHNEN
# ============================================================

def draw_tournament(ax, row, n):
    """
    Aufgabe:
        Zeichnet ein vollständiges Turnier mit allen wichtigen
        Informationen und farbigen Kanten.

    Eingaben:
        ax: Die Zeichenfläche.
        row: Eine Zeile aus der Datenbank.
        n: Anzahl der Knoten.

    Rückgabe:
        Kein direkter Rückgabewert.

    Änderbar:
        Die Reihenfolge der einzelnen Zeichenfunktionen
        kann verändert werden.
    """

    # Graph aus den Daten erstellen
    graph = create_graph(row, n)

    # Positionen der Knoten festlegen
    positions = pentagon_layout(n)

    # Wichtige Kanten bestimmen
    marked_edges = highlights(row)

    # Knoten zeichnen
    draw_nodes(graph, positions, ax, row)

    # Kanten zeichnen
    draw_edges(graph, positions, ax, marked_edges)

    # Überschrift hinzufügen
    draw_title(ax, row)

    # Erklärung unter dem Turnier anzeigen
    explanation = caption(row)

    ax.text(
        0.5,
        -0.02,
        explanation,
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=6.5
    )

    # Achsen ausblenden
    ax.axis("off")

    # Größe des Zeichenbereichs festlegen
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.35, 1.35)


# ============================================================
# 9. LEGENDE ERSTELLEN
# ============================================================

def create_legend():
    """
    Aufgabe:
        Erstellt die Legende für die Turniergrafiken.

    Eingaben:
        Keine.

    Rückgabe:
        Eine Liste mit den Legenden-Einträgen.

    Änderbar:
        Farben und Erklärungstexte der Legende können angepasst werden.
    """

    legend_items = [

        Line2D(
            [0], [0],
            color=COLOR_S_WIN,
            lw=3,
            label="Schulze-Weg: Engpass des stärksten Weges vom Schulze-Gewinner"
        ),

        Line2D(
            [0], [0],
            color=COLOR_S_LOSE,
            lw=3,
            label="Gegenweg: Engpass des stärksten Weges zum Schulze-Gewinner"
        ),

        Line2D(
            [0], [0],
            color=COLOR_RT,
            lw=3,
            label="River/Ranked Pairs: erste unterschiedliche Kante"
        ),

        Line2D(
            [0], [0],
            color=COLOR_DEFAULT,
            lw=1.2,
            label="Übrige Kanten: Pfeil zeigt Sieger, Zahl zeigt Gewicht"
        ),

        Line2D(
            [0], [0],
            marker="o",
            linestyle="",
            markersize=10,
            markerfacecolor=COLOR_NODE_S,
            markeredgecolor="grey",
            label="Schulze-Gewinner"
        ),

        Line2D(
            [0], [0],
            marker="o",
            linestyle="",
            markersize=10,
            markerfacecolor=COLOR_NODE_OTHER,
            markeredgecolor="grey",
            label="Gewinner eines anderen Verfahrens"
        ),

        Line2D(
            [0], [0],
            linestyle="",
            label="S = Schulze, R = River, RP = Ranked Pairs"
        )
    ]

    return legend_items


# ============================================================
# 10. MEHRERE TURNIERE ALS BILDER SPEICHERN
# ============================================================

def save_pages(rows, n, prefix="plots/deviation", per_page=PER_PAGE):
    """
    Aufgabe:
        Zeichnet mehrere Turniere und speichert sie als PNG-Bilder.
        Pro Seite werden bis zu neun Turniere dargestellt.

    Eingaben:
        rows: Liste mit den Turnierergebnissen.
        n: Anzahl der Knoten.
        prefix: Anfang des Dateinamens.
        per_page: Anzahl der Turniere pro Seite.

    Rückgabe:
        Kein direkter Rückgabewert.
        Die Bilder werden im angegebenen Ordner gespeichert.

    Änderbar:
        Anzahl der Turniere pro Seite, Bildgröße, Auflösung
        und Speicherort können angepasst werden.
    """

    legend_items = create_legend()

    # Turniere auf mehrere Seiten verteilen
    for page_start in range(0, len(rows), per_page):

        page_number = page_start // per_page + 1

        # Turniere für die aktuelle Seite auswählen
        chunk = rows[page_start:page_start + per_page]

        # Zeichenfläche mit neun Bereichen erstellen
        fig, axes = plt.subplots(3, 3, figsize=(13, 15))

        axes = axes.flatten()

        # Jedes Turnier zeichnen
        for ax, row in zip(axes, chunk):

            draw_tournament(ax, row, n)

        # Nicht benötigte Zeichenflächen ausblenden
        for ax in axes[len(chunk):]:
            ax.axis("off")

        # Legende hinzufügen
        fig.legend(
            handles=legend_items,
            loc="lower center",
            ncol=1,
            fontsize=8,
            frameon=False
        )

        # Abstände anpassen
        fig.tight_layout(rect=(0, 0.11, 1, 1))

        # Bild speichern
        filename = f"{prefix}_{page_number:02d}.png"

        fig.savefig(filename, dpi=150)

        # Zeichenfläche schließen
        plt.close(fig)


# ============================================================
# 11. DATENBANK LADEN
# ============================================================

def load_rows(db_path, n, category=None):
    """
    Aufgabe:
        Lädt die Turnierergebnisse aus einer SQLite-Datenbank
        und sortiert sie nach ihrer Kategorie und Turniernummer.

    Eingaben:
        db_path: Pfad zur Datenbankdatei.
        n: Anzahl der Knoten.
        category: Optionale Kategorie, nach der gefiltert wird.

    Rückgabe:
        Eine sortierte Liste mit den Datenbankzeilen.

    Änderbar:
        Datenbankabfrage und Sortierreihenfolge können angepasst werden.
    """

    # Verbindung zur Datenbank herstellen
    connection = sqlite3.connect(db_path)

    connection.row_factory = sqlite3.Row

    # Grundlegende SQL-Abfrage
    query = "SELECT rowid AS id, * FROM results"

    # Optional nach einer Kategorie filtern
    if category is not None:

        query += " WHERE category = ?"

        rows = connection.execute(
            query,
            (category,)
        ).fetchall()

    else:

        rows = connection.execute(query).fetchall()

    # Datenbankverbindung schließen
    connection.close()

    # Sortierschlüssel für jede Zeile bestimmen
    def sort_key(row):

        category_rank = CATEGORY_ORDER.index(row["category"])

        edge_order = (
            row["decisive_rt"],
            row["decisive_s_river"],
            row["decisive_s_tideman"],
            row["id"]
        )

        if n == 4:
            return (category_rank, row["tournament"]) + edge_order

        return (row["tournament"], category_rank) + edge_order

    # Ergebnisse sortieren
    sorted_rows = sorted(rows, key=sort_key)

    return sorted_rows


# ============================================================
# 12. ERGEBNISSE IN GRUPPEN EINTEILEN
# ============================================================

def create_groups(rows, n):
    """
    Aufgabe:
        Teilt die Turnierergebnisse nach Kategorien und Turniernummern
        in Gruppen ein.

    Eingaben:
        rows: Liste mit allen Turnierergebnissen.
        n: Anzahl der Knoten.

    Rückgabe:
        Eine Liste mit Gruppennamen und den dazugehörigen Ergebnissen.

    Änderbar:
        Die Gruppierung und Reihenfolge der Kategorien können verändert
        werden.
    """

    groups = []

    # Bei vier Knoten nach Ergebniskategorien gruppieren
    if n == 4:

        for category in CATEGORY_ORDER:

            group = []

            for row in rows:

                if row["category"] == category:
                    group.append(row)

            groups.append((category, group))

    # Bei fünf Knoten zusätzlich nach Turniernummer gruppieren
    else:

        tournaments = set()

        for row in rows:
            tournaments.add(row["tournament"])

        tournaments = sorted(tournaments)

        for tournament in tournaments:

            for category in CATEGORY_ORDER:

                group = []

                for row in rows:

                    if (row["tournament"] == tournament
                            and row["category"] == category):

                        group.append(row)

                group_name = f"T{tournament}_{category}"

                groups.append((group_name, group))

    return groups


# ============================================================
# 13. HAUPTPROGRAMM
# ============================================================

def main():
    """
    Aufgabe:
        Steuert den gesamten Ablauf der Visualisierung.

    Eingaben:
        Keine direkten Eingaben.
        Die Einstellungen werden im Programm festgelegt.

    Rückgabe:
        Kein direkter Rückgabewert.
        Die fertigen Turniergrafiken werden gespeichert.

    Änderbar:
        Anzahl der Knoten, Datenbankpfad und Speicherort
        können hier eingestellt werden.
    """

    # --------------------------------------------------------
    # Einstellungen
    # --------------------------------------------------------

    n = 4

    db_path = "turniere.db"

    output_folder = "plots"

    # --------------------------------------------------------
    # Speicherordner erstellen
    # --------------------------------------------------------

    os.makedirs(output_folder, exist_ok=True)

    # --------------------------------------------------------
    # Datenbank laden
    # --------------------------------------------------------

    rows = load_rows(db_path, n)

    print("Anzahl der geladenen Ergebnisse:", len(rows))

    # --------------------------------------------------------
    # Ergebnisse gruppieren
    # --------------------------------------------------------

    groups = create_groups(rows, n)

    # --------------------------------------------------------
    # Bilder für jede Gruppe erstellen
    # --------------------------------------------------------

    for name, group in groups:

        # Leere Gruppen überspringen
        if not group:
            continue

        # Gruppennamen für Dateinamen vorbereiten
        short_name = name.replace("Only ", "")
        short_name = short_name.replace("=", "_")
        short_name = short_name.replace(" ", "_")
        short_name = short_name.lower()

        print("Erstelle Bilder für:", name)
        print("Anzahl der Turniere:", len(group))

        # Dateipfad festlegen
        prefix = f"{output_folder}/n{n}_{short_name}"

        # Bilder speichern
        save_pages(
            group,
            n,
            prefix=prefix
        )

    print("Visualisierung abgeschlossen.")


# ============================================================
# 14. PROGRAMM STARTEN
# ============================================================

if __name__ == "__main__":
    main()
