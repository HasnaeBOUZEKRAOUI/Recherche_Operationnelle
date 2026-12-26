"""
Projet 17 - Question 4 et ajout 1 (partie de Douaa, M4)

Q4     : meilleures reductions de 20 % sur au plus 3 etapes (test exhaustif).
Ajout 1: que faudrait-il pour tenir la limite client de 1710 min ?
         - methode simple (gloutonne) : on reduit l'etape la plus utile, puis la suivante...
         - verification exacte (PLNE avec PuLP) : nombre MINIMAL d'etapes a reduire.
Bonus  : comparaison avec le delai moyen des chemins (defini a la question 2).

Fichier necessaire : chaine_donnees.csv (colonnes : depart, arrivee, duree_min)
"""
import csv
import itertools
import time

import networkx as nx

FICHIER = "chaine_donnees.csv"
DEPART, ARRIVEE = "N01", "N30"
LIMITE = 1710.0


# ----------------------------------------------------------------------
# 0. Chargement et outils de base (memes methodes que les questions 1 et 2)
# ----------------------------------------------------------------------
def charger_graphe(fichier=FICHIER):
    G = nx.DiGraph()
    with open(fichier, encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            G.add_edge(ligne["depart"], ligne["arrivee"],
                       weight=float(ligne["duree_min"]))
    return G


def delai_pire_cas(G, ordre, duree):
    """Delai pire-cas = plus long chemin N01 -> N30 (programmation dynamique).

    `duree` est un dictionnaire {(u, v): duree} : on peut ainsi tester une
    reduction SANS modifier le graphe G (pas de copie, donc tres rapide).
    """
    t = {n: 0.0 for n in ordre}                 # dates au plus tot
    for u in ordre:                             # ordre topologique
        for v in G[u]:
            if t[u] + duree[(u, v)] > t[v]:     # on garde le MAXIMUM
                t[v] = t[u] + duree[(u, v)]
    return t[ARRIVEE]


def delai_moyen(G, ordre, duree):
    """Moyenne des durees de tous les chemins N01 -> N30 (definition de la Q2)."""
    nb = {n: 0 for n in ordre}
    S = {n: 0.0 for n in ordre}
    nb[DEPART] = 1
    for u in ordre:
        for v in G[u]:
            nb[v] += nb[u]
            S[v] += S[u] + nb[u] * duree[(u, v)]
    return S[ARRIVEE] / nb[ARRIVEE], nb[ARRIVEE]


def nom(e):
    return f"{e[0]}->{e[1]}"


# ----------------------------------------------------------------------
# QUESTION 4 : meilleures reductions (test exhaustif)
# ----------------------------------------------------------------------
def meilleures_reductions(G, k=3, taux=0.2):
    """Teste toutes les combinaisons de k etapes parmi les 54 (C(54,3) = 24 804),
    applique duree x (1 - taux) a chacune et garde le plus petit delai.

    Retourne (delai_de_base, meilleur_delai, liste_des_meilleures_combinaisons,
              classement_des_5_meilleurs_delais).
    """
    ordre = list(nx.topological_sort(G))
    base = {(u, v): d["weight"] for u, v, d in G.edges(data=True)}
    delai_base = delai_pire_cas(G, ordre, base)

    resultats = []                                   # (delai, combinaison)
    for combi in itertools.combinations(base, k):
        duree = dict(base)
        for e in combi:
            duree[e] = base[e] * (1 - taux)          # reduction de 20 %
        resultats.append((delai_pire_cas(G, ordre, duree), combi))

    meilleur = min(r[0] for r in resultats)
    ex_aequo = [c for d, c in resultats if abs(d - meilleur) < 1e-9]
    top5 = sorted({round(d, 6) for d, _ in resultats})[:5]
    return delai_base, meilleur, ex_aequo, top5, len(resultats)


# ----------------------------------------------------------------------
# AJOUT 1 : que faudrait-il pour tenir 1710 ?  (methode simple, gloutonne)
# ----------------------------------------------------------------------
def reductions_necessaires(G, taux=0.2, limite=LIMITE):
    """Reduit de 20 % l'etape la plus utile, puis la suivante, etc.,
    jusqu'a passer sous la limite. Chaque etape n'est reduite qu'une fois.

    A chaque tour on choisit l'etape qui donne le plus petit delai ; en cas
    d'egalite on prend celle qui diminue le plus le delai moyen des chemins.
    Methode simple : elle ne garantit PAS le minimum (voir verification exacte).
    """
    ordre = list(nx.topological_sort(G))
    duree = {(u, v): d["weight"] for u, v, d in G.edges(data=True)}
    deja = []                                        # etapes deja reduites
    historique = []                                  # (etape, delai apres)

    while delai_pire_cas(G, ordre, duree) > limite:
        candidats = []
        for e in duree:
            if e in deja:
                continue
            essai = dict(duree)
            essai[e] = duree[e] * (1 - taux)
            candidats.append((delai_pire_cas(G, ordre, essai),
                              delai_moyen(G, ordre, essai)[0], e))
        if not candidats:                            # plus rien a reduire
            break
        d_min, _, e_choisie = min(candidats)         # tri : delai, puis delai moyen
        duree[e_choisie] *= (1 - taux)
        deja.append(e_choisie)
        historique.append((e_choisie, d_min))
    return historique


# ----------------------------------------------------------------------
# VERIFICATION EXACTE : nombre minimal d'etapes a reduire (PLNE, PuLP)
# ----------------------------------------------------------------------
def minimum_exact(G, taux=0.2, limite=LIMITE):
    """x[e] = 1 si l'etape e est reduite de 20 %.
       t[v] >= t[u] + d(u,v) * (1 - taux * x[u,v])   pour chaque etape
       t[N30] <= limite ;  on minimise la somme des x."""
    import pulp
    prob = pulp.LpProblem("reductions_minimales", pulp.LpMinimize)
    x = {(u, v): pulp.LpVariable(f"x_{u}_{v}", cat="Binary") for u, v in G.edges}
    t = {n: pulp.LpVariable(f"t_{n}", lowBound=0) for n in G}
    prob += pulp.lpSum(x.values())                   # objectif
    prob += t[DEPART] == 0
    for u, v, d in G.edges(data=True):
        prob += t[v] >= t[u] + d["weight"] * (1 - taux * x[(u, v)])
    prob += t[ARRIVEE] <= limite
    prob.solve(pulp.PULP_CBC_CMD(msg=0))
    choisies = [e for e in x if x[e].value() > 0.5]
    return choisies


# ----------------------------------------------------------------------
# Programme principal
# ----------------------------------------------------------------------
if __name__ == "__main__":
    G = charger_graphe()
    ordre = list(nx.topological_sort(G))
    base = {(u, v): d["weight"] for u, v, d in G.edges(data=True)}
    moyen, nb_chemins = delai_moyen(G, ordre, base)

    print("=== QUESTION 4 : meilleures reductions de 20 % (3 etapes au plus) ===")
    t0 = time.time()
    d0, meilleur, ex_aequo, top5, nb_cas = meilleures_reductions(G, k=3, taux=0.2)
    print(f"Delai de base            : {d0:.0f} min")
    print(f"Combinaisons testees     : {nb_cas}  ({time.time() - t0:.1f} s)")
    print(f"Meilleur delai obtenu    : {meilleur:.0f} min (gain de {d0 - meilleur:.0f} min)")
    print(f"Combinaisons optimales   : {len(ex_aequo)}")
    for c in ex_aequo[:5]:
        gain = sum(base[e] * 0.2 for e in c)
        print("   ", " , ".join(nom(e) for e in c), f"(somme des 20 % = {gain:.0f} min)")
    print("5 meilleurs delais possibles :", [f"{d:.0f}" for d in top5])
    print(f"Limite client            : {LIMITE:.0f} min -> "
          + ("respectee" if meilleur <= LIMITE else
             f"NON atteinte (il reste {meilleur - LIMITE:.0f} min en trop)"))
    print(f"Delai moyen des chemins  : {moyen:.2f} min ({nb_chemins} chemins) "
          f"-> {'tenu' if moyen <= LIMITE else 'non tenu'} en moyenne")

    print("\n=== AJOUT 1 : que faudrait-il pour tenir 1710 min ? (methode simple) ===")
    hist = reductions_necessaires(G, taux=0.2)
    for i, (e, d) in enumerate(hist, 1):
        print(f"  {i:2d}. reduire {nom(e):<9} ({base[e]:.0f} -> {base[e] * 0.8:.0f} min)"
              f"  => delai {d:.0f} min")
    ok = hist and hist[-1][1] <= LIMITE
    print(f"Resultat : {len(hist)} reductions de 20 % "
          + ("suffisent." if ok else "ne suffisent pas."))

    print("\n=== VERIFICATION EXACTE (PLNE) : minimum d'etapes a reduire ===")
    try:
        mini = minimum_exact(G, taux=0.2)
        print(f"Nombre minimal d'etapes a reduire de 20 % : {len(mini)}")
        print("Etapes :", " , ".join(nom(e) for e in sorted(mini)))
        print(f"Methode simple : {len(hist)} reductions ; optimum exact : {len(mini)}.")
    except ImportError:
        print("PuLP n'est pas installe : pip install pulp")
