from condorcetmethods import river, ranked_pairs

def test_trace_beispiel():
    edges = [(0, 3), (1, 0), (2, 0), (2, 1), (3, 1), (3, 2)]
    labels = (2, 4, 5, 3, 6, 1)

    t_river = []
    assert river(edges, labels, 4, trace=t_river) == 2          # C

    erwartet = [
        ((3, 1), 6, True,  None),
        ((2, 0), 5, True,  None),
        ((1, 0), 4, False, "branching"),
        ((2, 1), 3, False, "branching"),
        ((0, 3), 2, True,  None),
        ((3, 2), 1, False, "cycle"),
    ]
    assert [(e["edge"], e["weight"], e["accepted"], e["reason"])
            for e in t_river] == erwartet

    t_rp = []
    assert ranked_pairs(edges, labels, 4, trace=t_rp) == 3      # D
    assert [e["accepted"] for e in t_rp] == [True, True, True, True, False, True]

def test_trace_aendert_nichts():
    from itertools import permutations
    edges = [(0, 3), (1, 0), (2, 0), (2, 1), (3, 1), (3, 2)]
    for labels in permutations(range(1, 7)):
        assert river(edges, labels, 4) == river(edges, labels, 4, trace=[])
        assert ranked_pairs(edges, labels, 4) == ranked_pairs(edges, labels, 4, trace=[])

def test_erste_abweichung_passt_zu_first_divergence():
    edges = [(0, 3), (1, 0), (2, 0), (2, 1), (3, 1), (3, 2)]
    labels = (2, 4, 5, 3, 6, 1)
    t_r, t_rp = [], []
    river(edges, labels, 4, trace=t_r)
    ranked_pairs(edges, labels, 4, trace=t_rp)
    erste = next(a for a, b in zip(t_r, t_rp) if a["accepted"] != b["accepted"])
    assert (erste["edge"], erste["weight"]) == ((1, 0), 4)


test_trace_beispiel()
test_trace_aendert_nichts()
test_erste_abweichung_passt_zu_first_divergence()
print("alle Tests bestanden")
