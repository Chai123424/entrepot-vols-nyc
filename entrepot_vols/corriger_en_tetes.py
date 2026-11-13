import csv

fichiers = ["flights", "airlines", "airports", "planes"]

for nom in fichiers:
    chemin = f"seeds/{nom}.csv"
    with open(chemin, newline="", encoding="utf-8") as f:
        lignes = list(csv.reader(f))
    lignes[0][0] = "row_id"
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(lignes)
    print(f"{nom}.csv : en-tete corrigee")