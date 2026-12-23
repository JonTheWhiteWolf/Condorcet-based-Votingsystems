import re, ast, sqlite3
import pandas as pd

LETTERS = "ABCD"
PATTERN = re.compile(r"(\d)>(\d):(\d+)")
TYPES = {"Schulze=River": "Typ I (Ranked Pairs weicht ab)",
         "Schulze=Tideman": "Typ II (River weicht ab)",
         "River=Tideman": "Typ III (Schulze weicht ab)"}

def parse(text):
    return [(f"{LETTERS[int(u)]}→{LETTERS[int(v)]}", int(w))
            for u, v, w in PATTERN.findall(text)]

def block(nr, title, question, why, how_to_read):
    print("\n" + "=" * 70)
    print(f"{nr}. {title}")
    print("=" * 70)
    print(f"Frage:     {question}")
    print(f"Warum:     {why}")
    print(f"Lesehilfe: {how_to_read}\n")

def finding(text):
    print(f"\n-> Befund: {text}")

con = sqlite3.connect("n4_alle.db")
df = pd.read_sql("SELECT labeling, category, decisive_rt, decisive_s_river, "
                 "decisive_s_tideman FROM results", con)

# Korrigiert: Typ I vergleicht Schulze mit dem Ranked-Pairs-Gewinner
df["s_text"] = df.apply(lambda r: r.decisive_s_tideman if r.category == "Schulze=River"
                        else r.decisive_s_river, axis=1)
dev = df[df.category != "Same Winner"].copy()
orange = dev.decisive_rt.apply(parse)
pairs = dev.s_text.apply(parse)
dev["orange_edge"], dev["orange_w"] = orange.str[0].str[0], orange.str[0].str[1]
dev["green_edge"], dev["green_w"] = pairs.str[0].str[0], pairs.str[0].str[1]
dev["red_edge"], dev["red_w"] = pairs.str[1].str[0], pairs.str[1].str[1]

# --- 1: Überblick ---
block(1, "Wie oft stimmen die Verfahren überein?",
      "Wie viele der 720 Gewichtungen führen zu welchem Ergebnis?",
      "Das ist der Nenner für alles Weitere.",
      "Zahl = Anzahl der Gewichtungen je Kategorie.")
print(df.category.map(lambda c: TYPES.get(c, "Alle drei gleich")).value_counts())
finding(f"{len(dev)} von {len(df)} Gewichtungen weichen ab ({len(dev)/len(df):.1%}).")

# --- 2: orange ---
block(2, "Orange Kante: Wo trennen sich River und Ranked Pairs?",
      "An welcher Kante und mit welchem Gewicht gehen die beiden zuerst verschieden vor?",
      "Nur River verwirft eine Kante, wenn ihr Ziel schon eine eingehende Kante hat.",
      "Zeile = Kante, Spalte = Gewicht, Zahl = Anzahl Fälle (nur Typ I und II).")
o = dev.dropna(subset=["orange_edge"])
print(pd.crosstab(o.orange_edge, o.orange_w))
targets = sorted({e[-1] for e in o.orange_edge})
finding(f"Alle {len(o)} orangen Kanten zeigen auf: {', '.join(targets)}.")

# --- 3: grün und rot ---
block(3, "Grün und Rot: Warum gewinnt bei Schulze ein anderer?",
      "Welche Engpasskanten entscheiden den Schulze-Vergleich?",
      "Schulze vergleicht die stärksten Wege. Die schwächste Kante des Weges "
      "entscheidet, und der Weg mit dem stärkeren Engpass gewinnt.",
      "Grün = Engpass des Weges vom Schulze-Gewinner, Rot = Engpass des Gegenweges.")
for color in ("green", "red"):
    print(f"\n{color}:")
    print(pd.crosstab(dev[f"{color}_edge"], dev[f"{color}_w"]))
finding(f"Grün größer als Rot in {(dev.green_w > dev.red_w).sum()} von {len(dev)} Fällen.")

# --- 4: Gewichtspaar (A→D, D→C) ---
block(4, "Gewichtspaar A→D / D→C: Welche Kombinationen führen zu Abweichungen?",
      "Bei welchen Gewichten von A→D und D→C weichen die Verfahren ab?",
      "A→D und D→C tauchen als grüne und rote Kante besonders oft auf. "
      "Hier prüfst du, ob die zwei Gewichte allein den Ausgang festlegen.",
      "Zeile = Gewicht von A→D, Spalte = Gewicht von D→C, Zahl = Anzahl abweichender "
      "Gewichtungen von jeweils 24 möglichen.")

df["w_AD"] = df.labeling.apply(lambda t: ast.literal_eval(t)[0])
df["w_DC"] = df.labeling.apply(lambda t: ast.literal_eval(t)[5])
df["abweichend"] = df.category != "Same Winner"

tab = df.pivot_table(index="w_AD", columns="w_DC", values="abweichend", aggfunc="sum")
print(tab.to_string(na_rep="-", float_format="%.0f"))

zero   = int((tab == 0).sum().sum())
always = [(int(a), int(d)) for a in tab.index for d in tab.columns if tab.loc[a, d] == 24]
total  = int(tab.notna().sum().sum())
finding(f"{zero} von {total} Paaren haben keine einzige Abweichung; "
        f"immer abweichend: {always}.")