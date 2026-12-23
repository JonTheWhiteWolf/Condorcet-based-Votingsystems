Code for the thesis "Systematischer Vergleich Condorcet-basierter Wahlverfahren"

Compares Schulze, River and Ranked Pairs (Tideman) on strongly connected weighted tournaments with n = 4 and n = 5 candidates. Every weighting uses the distinct weights 1..m, so each weighted tournament is evaluated exactly once.


Order of execution (n = 4)
comparedata.py
analyzedata_n4.py
families.py
visualizetrace.py
visualizedata.py

Order of execution (n = 5)
In comparedata.py set n = 5 in main() and choose different database names (deviations_db, all_cases_db) so the n = 4 databases are not overwritten.

NOTE:
analyzedata_n4.py, families.py and visualizetrace.py are written for the single n = 4 class
