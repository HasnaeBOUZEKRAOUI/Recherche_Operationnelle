import csv
import networkx as nx

DEPART, ARRIVEE, LIMITE = "N01", "N30", 1710


def charger_graphe(fichier="chaine_donnees.csv"):
    G = nx.DiGraph()
    with open(fichier, encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            G.add_edge(ligne["depart"], ligne["arrivee"], weight=float(ligne["duree_min"]))
    return G


def calculer_marges(G):
    ordre = list(nx.topological_sort(G))

    # Passe aller : dates au plus tôt (ES)
    tot = {n: 0.0 for n in G}
    for u in ordre:
        for v, data in G[u].items():
            tot[v] = max(tot[v], tot[u] + data["weight"])

    T = tot[ARRIVEE]

    # Passe retour : dates au plus tard (LF)
    tard = {n: T for n in G}
    for u in reversed(ordre):
        for v, data in G[u].items():
            tard[u] = min(tard[u], tard[v] - data["weight"])

    lignes = []
    for u, v, data in G.edges(data=True):
        d = data["weight"]
        marge_totale = tard[v] - tot[u] - d
        marge_libre = tot[v] - tot[u] - d
        critique = abs(marge_totale) < 1e-9
        lignes.append({
            "depart": u,
            "arrivee": v,
            "duree_min": d,
            "tot_u": tot[u],
            "tard_v": tard[v],
            "marge_totale": marge_totale,
            "marge_libre": marge_libre,
            "critique": critique,
        })

    lignes.sort(key=lambda x: (x["marge_totale"], x["depart"], x["arrivee"]))
    return T, lignes


def delai_moyen_des_chemins(G):
    ordre = list(nx.topological_sort(G))
    nb = {n: 0 for n in G}
    somme = {n: 0.0 for n in G}
    nb[DEPART] = 1
    for u in ordre:
        for v, data in G[u].items():
            nb[v] += nb[u]
            somme[v] += somme[u] + nb[u] * data["weight"]
    return somme[ARRIVEE] / nb[ARRIVEE], nb[ARRIVEE]


if __name__ == "__main__":
    G = charger_graphe("chaine_donnees.csv")
    T, lignes = calculer_marges(G)
    critiques = [x for x in lignes if x["critique"]]
    moyen, nb_chemins = delai_moyen_des_chemins(G)

    print(f"Delai pire-cas : {T:.0f} min (limite {LIMITE} min)")
    print(f"Etapes critiques : {len(critiques)} / {len(lignes)}")
    print(f"Delai moyen des {nb_chemins} chemins : {moyen:.2f} min")

    with open("resultats_q2_marges.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "depart", "arrivee", "duree_min",
                "tot_u", "tard_v", "marge_totale", "marge_libre", "critique"
            ],
        )
        writer.writeheader()
        writer.writerows(lignes)

    print("Export OK -> resultats_q2_marges.csv")