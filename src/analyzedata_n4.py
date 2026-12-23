"""
analyzedata_n4.py
=================

What it does:
    Reads the database with all 720 weightings of the n = 4 tournament
    (n4_alle.db, written by comparedata.py) and prints four tables about the
    101 cases in which the three methods do not agree.

Why it is needed:
    comparedata.py only counts HOW OFTEN the methods differ. This script
    looks at WHERE and WHY: which edges decide the difference (orange, green,
    red edges) and whether two edge weights alone predict a deviation. These
    tables are the raw material for Chapter 5.3 of the thesis.

What we hope to learn:
    1. How are the 720 cases distributed over the categories (Block 1)?
    2. On which edge, with which weight, do River and Ranked Pairs separate
       (orange edge, Block 2)?
    3. Which bottleneck edges decide the Schulze comparison (green and red
       edge, Block 3)?
    4. Do the weights of the edges A->D and D->C alone decide whether a
       deviation occurs (Block 4)?

Inputs:
    n4_alle.db  (table "results"; create it with comparedata.py).

Outputs:
    Four report blocks on the screen. Every block states its question, why
    it matters and how to read it, and ends with a one-sentence finding.

Colour terms (used in the figures and tables):
    orange  first edge that Ranked Pairs keeps and River rejects.
    green   bottleneck edge of the strongest Schulze path from the Schulze
            winner to the other method's winner.
    red     bottleneck edge of the strongest path back.

Edge names for n = 4: A->D, B->A, C->A, C->B, D->B, D->C
(weighting position 0 = A->D, ..., 5 = D->C).

How to run:
    python analyzedata_n4.py
"""

import ast
import re
import sqlite3

import pandas as pd

from reporting import print_program_header, print_section, print_finding
from tournamentsclasses import node_name


# ============================================================
# 1. SETTINGS
# ============================================================

DB_PATH = "n4_alle.db"

# Text in the database: "2>0:7" = edge 2 -> 0 with weight 7
EDGE_PATTERN = re.compile(r"(\d)>(\d):(\d+)")

# Names of the deviation types (database category -> type)
TYPE_NAMES = {
    "Schulze=River": "Type I   (Ranked Pairs deviates)",
    "Schulze=Tideman": "Type II  (River deviates)",
    "River=Tideman": "Type III (Schulze deviates)",
}

SAME_WINNER = "Same Winner"


# ============================================================
# 2. LOADING AND PREPARING THE DATA
# ============================================================

def parse_edges(text):
    """
    Purpose:
        Read edges with weights from the database text format.

    Inputs:
        text: For example "2>0:7" or "1>0:4 | 3>2:1".

    Returns:
        List of (edge name, weight), for example [("C→A", 7)].
        An empty list if the text contains no edge (for example "-").
    """
    return [
        (f"{node_name(int(u))}→{node_name(int(v))}", int(w))
        for u, v, w in EDGE_PATTERN.findall(text)
    ]


def load_data(db_path=DB_PATH):
    """
    Purpose:
        Load all cases from the database and add the decisive edges as
        separate columns.

    Inputs:
        db_path: Path of the database written by comparedata.py.

    Returns:
        (all cases, deviating cases) as two pandas tables. The deviating
        cases have the extra columns orange_edge, orange_w, green_edge,
        green_w, red_edge, red_w.
    """
    connection = sqlite3.connect(db_path)
    df = pd.read_sql(
        "SELECT labeling, category, decisive_rt, decisive_s_river, "
        "decisive_s_tideman FROM results",
        connection,
    )
    connection.close()

    # The Schulze comparison is made against the method that deviates:
    # Type I -> Ranked Pairs, Type II -> River, Type III -> either one
    # (River and Ranked Pairs agree there).
    df["s_text"] = df.apply(
        lambda row: row.decisive_s_tideman
        if row.category == "Schulze=River"
        else row.decisive_s_river,
        axis=1,
    )

    dev = df[df.category != SAME_WINNER].copy()

    orange = dev.decisive_rt.apply(parse_edges)
    pairs = dev.s_text.apply(parse_edges)

    dev["orange_edge"] = orange.str[0].str[0]
    dev["orange_w"] = orange.str[0].str[1]
    dev["green_edge"] = pairs.str[0].str[0]
    dev["green_w"] = pairs.str[0].str[1]
    dev["red_edge"] = pairs.str[1].str[0]
    dev["red_w"] = pairs.str[1].str[1]

    return df, dev


# ============================================================
# 3. REPORT BLOCKS
# ============================================================

def report_overview(df, dev):
    """
    Purpose:
        Block 1: how many cases fall into each category.

    Inputs:
        df: All cases. dev: The deviating cases.

    Returns:
        Nothing (prints to the screen).
    """
    print_section(
        1, "How often do the methods agree?",
        f"How many of the {len(df)} weightings lead to which result?",
        "This is the denominator for everything that follows.",
        "Number = number of weightings in that group.",
    )

    groups = df.category.map(lambda c: TYPE_NAMES.get(c, "All three equal"))
    print(groups.value_counts().rename_axis("result").to_string())

    print_finding(
        f"{len(dev)} of {len(df)} weightings deviate ({len(dev) / len(df):.1%})."
    )


def report_orange(dev):
    """
    Purpose:
        Block 2: on which edge and with which weight River and Ranked
        Pairs separate.

    Inputs:
        dev: The deviating cases.

    Returns:
        Nothing (prints to the screen).
    """
    print_section(
        2, "Orange edge: where do River and Ranked Pairs separate?",
        "On which edge, and with which weight, do the two methods first "
        "decide differently?",
        "Only River rejects an edge whose target already has an incoming "
        "edge (branching). So the orange edge must point to a node with two "
        "incoming edges.",
        "Row = edge, column = weight, number = cases. Only Types I and II "
        "are shown, because the database stores the orange edge only if "
        "the River and Ranked Pairs winners differ.",
    )

    orange_cases = dev.dropna(subset=["orange_edge"]).copy()
    orange_cases["orange_w"] = orange_cases.orange_w.astype(int)
    print(pd.crosstab(orange_cases.orange_edge, orange_cases.orange_w).to_string())

    targets = sorted({edge[-1] for edge in orange_cases.orange_edge})
    weights = sorted(orange_cases.orange_w.unique())
    print_finding(
        f"All {len(orange_cases)} orange edges point to {', '.join(targets)}; "
        f"their weights are {', '.join(str(w) for w in weights)}."
    )


def report_green_red(dev):
    """
    Purpose:
        Block 3: which bottleneck edges decide the Schulze comparison.

    Inputs:
        dev: The deviating cases.

    Returns:
        Nothing (prints to the screen).
    """
    print_section(
        3, "Green and red edge: why does Schulze choose a different winner?",
        "Which bottleneck edges decide the comparison of the Schulze winner "
        "with the other method's winner?",
        "Schulze compares strongest paths. The weakest edge of a path "
        "decides, and the path with the stronger bottleneck wins.",
        "Green = bottleneck of the path from the Schulze winner. Red = "
        "bottleneck of the path back. Row = edge, column = weight, "
        "number = cases.",
    )

    for color in ("green", "red"):
        print(f"\n{color}:")
        print(pd.crosstab(dev[f"{color}_edge"], dev[f"{color}_w"]).to_string())

    greener = int((dev.green_w > dev.red_w).sum())
    print_finding(
        f"Green is stronger than red in {greener} of {len(dev)} cases. "
        f"This holds by the definition of Schulze, so it is a check of the "
        f"program, not a result."
    )


def report_weight_pair(df):
    """
    Purpose:
        Block 4: do the weights of A->D and D->C alone decide whether a
        deviation occurs?

    Inputs:
        df: All cases.

    Returns:
        Nothing (prints to the screen).
    """
    print_section(
        4, "Weight pair (A->D, D->C): which combinations deviate?",
        "For which weights of A->D and D->C do the methods deviate?",
        "A->D and D->C appear especially often as the green and red edge. "
        "Here we test whether these two weights alone fix the outcome.",
        "Row = weight of A->D, column = weight of D->C, number = deviating "
        "weightings out of 24 per cell (the other 4 edges can be arranged "
        "in 4! = 24 ways). '-' = combination impossible (same weight).",
    )

    work = df.copy()
    work["w_AD"] = work.labeling.apply(lambda t: ast.literal_eval(t)[0])
    work["w_DC"] = work.labeling.apply(lambda t: ast.literal_eval(t)[5])
    work["deviating"] = work.category != SAME_WINNER

    table = work.pivot_table(
        index="w_AD", columns="w_DC", values="deviating", aggfunc="sum"
    )
    print(table.to_string(na_rep="-", float_format="%.0f"))

    no_deviation = int((table == 0).sum().sum())
    always = [
        (int(a), int(d))
        for a in table.index for d in table.columns
        if table.loc[a, d] == 24
    ]
    pairs_total = int(table.notna().sum().sum())

    partial = pairs_total - no_deviation - len(always)
    print_finding(
        f"{no_deviation} of {pairs_total} weight pairs never deviate and "
        f"{len(always)} always deviates {always}. The other {partial} pairs "
        f"deviate in only some of the 24 arrangements, so two weights do "
        f"not explain everything."
    )


# ============================================================
# 4. MAIN PROGRAM
# ============================================================

def main():
    """
    Purpose:
        Load the n = 4 data and print the four report blocks.

    Inputs:
        None (the database name is DB_PATH at the top of the file).

    Returns:
        Nothing.
    """
    print_program_header(
        "analyzedata_n4.py",
        "Reads all 720 weightings of the n = 4 tournament from the database "
        "and tabulates the decisive edges of the 101 deviating cases.",
        "The counts of comparedata.py say how often the methods differ; "
        "this script shows where and why (Chapter 5.3).",
        "Find which edges and weights are responsible for a deviation.",
    )

    df, dev = load_data()

    report_overview(df, dev)
    report_orange(dev)
    report_green_red(dev)
    report_weight_pair(df)


if __name__ == "__main__":
    main()
