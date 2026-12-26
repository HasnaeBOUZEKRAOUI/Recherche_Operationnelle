"""
Projet 17 - Question 5 et ajout 2 (partie de Mariam, M5)

Q1 a Q4 supposent des durees CONSTANTES. On teste cette hypothese :
  Modele A (ajout 2) : chaque duree varie au hasard de -20 % a +20 %.
  Modele B (Q5)      : plus realiste = variabilite dissymetrique + pannes + files d'attente.
Methode : simulation de Monte-Carlo (on recalcule le plus long chemin un grand nombre de fois).

Fichiers necessaires : chaine_donnees.csv et question4_reductions.py
"""
import random

import networkx as nx

from question4_reductions import (LIMITE, DEPART, ARRIVEE, charger_graphe,
                                  reductions_necessaires)

N_SIMULATIONS = 10000
GRAINE = 42                      # memes resultats a chaque execution

# Parametres du modele B : ce sont des HYPOTHESES (aucune mesure dans le sujet)
TRI_MIN, TRI_MAX = 0.9, 1.5      # loi triangulaire (mode = duree prevue)
PROBA_PANNE = 0.02               # probabilite de panne par etape
REPARATION_MOY = 60.0            # duree moyenne d'une reparation (min)
ATTENTE_MOY = 5.0                # attente moyenne en file avant une etape (min)


# ----------------------------------------------------------------------
# 1. Tirage d'une duree aleatoire
# ----------------------------------------------------------------------
def tirage_uniforme(d, rng):
    """Modele A : duree prevue +/- 20 %."""
    return d * rng.uniform(0.8, 1.2)


def tirage_realiste(d, rng):
    """Modele B : attente + traitement variable + panne eventuelle."""
    duree = d * rng.triangular(TRI_MIN, TRI_MAX, 1.0)     # (min, max, mode)
    duree += rng.expovariate(1 / ATTENTE_MOY)
    if rng.random() < PROBA_PANNE:
        duree += rng.expovariate(1 / REPARATION_MOY)
    return duree


# ----------------------------------------------------------------------
# 2. Simulation de Monte-Carlo
# ----------------------------------------------------------------------
def plus_long_chemin(G, ordre, duree):
    """Retourne (delai, arcs du chemin critique) pour un jeu de durees."""
    t = {n: 0.0 for n in ordre}
    pred = {}
    for u in ordre:
        for v in G[u]:
            if t[u] + duree[(u, v)] > t[v]:
                t[v] = t[u] + duree[(u, v)]
                pred[v] = u
    arcs, n = [], ARRIVEE
    while n != DEPART:
        arcs.append((pred[n], n))
        n = pred[n]
    return t[ARRIVEE], arcs


def simuler(G, base, tirage, n=N_SIMULATIONS, graine=GRAINE):
    """Retourne la liste triee des delais et, pour chaque etape, la
    frequence a laquelle elle est critique."""
    rng = random.Random(graine)
    ordre = list(nx.topological_sort(G))
    delais, compteur = [], {e: 0 for e in base}
    for _ in range(n):
        duree = {e: tirage(d, rng) for e, d in base.items()}
        delai, arcs = plus_long_chemin(G, ordre, duree)
        delais.append(delai)
        for e in arcs:
            compteur[e] += 1
    delais.sort()
    return delais, {e: c / n for e, c in compteur.items()}


# ----------------------------------------------------------------------
# 3. Statistiques, tableaux et graphique
# ----------------------------------------------------------------------
def resumer(delais):
    return {
        "min": delais[0],
        "max": delais[-1],
        "moyen": sum(delais) / len(delais),
        "proba": 100 * sum(d <= LIMITE for d in delais) / len(delais),
    }


def variation_uniforme(amplitude):
    """Fabrique le tirage "duree prevue +/- amplitude" (0.2 = 20 %)."""
    def tirage(d, rng):
        return d * rng.uniform(1 - amplitude, 1 + amplitude)
    return tirage


def dessiner(cas, fichier="simulation_q5.png"):
    """Deux graphiques : avant et apres les reductions, avec les delais moyens."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    titres = ["Chaine actuelle", "Apres les reductions de 20 % (ajout 1)"]
    for i, ax in enumerate(axes):
        paires = zip(cas[2 * i:2 * i + 2], ["Modele A", "Modele B"],
                     ["#14284b", "#e0452f"])
        for (_, delais), modele, couleur in paires:
            moyen = resumer(delais)["moyen"]
            ax.hist(delais, bins=60, alpha=0.5, color=couleur, label=modele)
            ax.axvline(moyen, color=couleur, ls="--", lw=2,
                       label=f"Moyenne {modele[-1]} : {moyen:.0f} min")
        ax.axvline(LIMITE, color="#1f9d6b", lw=2.5,
                   label=f"Limite client : {LIMITE:.0f} min")
        ax.set_title(titres[i])
        ax.set_ylabel("Nombre de simulations")
        ax.legend(fontsize=8)
    axes[1].set_xlabel("Delai pire-cas (min)")
    plt.tight_layout()
    plt.savefig(fichier, dpi=200)
    plt.close()
    print(f"\nGraphique enregistre : {fichier}")


# ----------------------------------------------------------------------
# Programme principal
# ----------------------------------------------------------------------
if __name__ == "__main__":
    G = charger_graphe()
    base = {(u, v): d["weight"] for u, v, d in G.edges(data=True)}

    plan = reductions_necessaires(G)           # plan de l'ajout 1 (Douaa)
    reduit = dict(base)
    for e, _ in plan:
        reduit[e] *= 0.8
    n = len(plan)

    print(f"Simulations par cas : {N_SIMULATIONS} | limite client : {LIMITE:.0f} min")

    print("\n=== TABLEAU 1 : comparaison des modeles ===")
    cas = []
    for nom, durees, tirage in [
            ("Modele A", base, tirage_uniforme),
            ("Modele B", base, tirage_realiste),
            (f"Modele A apres {n} reductions", reduit, tirage_uniforme),
            (f"Modele B apres {n} reductions", reduit, tirage_realiste)]:
        cas.append((nom, simuler(G, durees, tirage)[0]))

    print(f"{'Cas':<32}{'Min':>7}{'Max':>7}{'Moyen':>7}{'P(<=limite)':>13}")
    for nom, delais in cas:
        s = resumer(delais)
        print(f"{nom:<32}{s['min']:>7.0f}{s['max']:>7.0f}{s['moyen']:>7.0f}"
              f"{s['proba']:>11.1f} %")

    print("\n=== TABLEAU 2 : influence de l'ampleur de la variation ===")
    print("(Moyen, Min, Max : chaine actuelle)")
    print(f"{'Variation':<11}{'Moyen':>7}{'Min':>7}{'Max':>7}"
          f"{'P actuelle':>13}{'P apres plan':>15}")
    for amplitude in (0.10, 0.20, 0.30):
        tirage = variation_uniforme(amplitude)
        s = resumer(simuler(G, base, tirage)[0])
        r = resumer(simuler(G, reduit, tirage)[0])
        print(f"+/- {100 * amplitude:.0f} %   {s['moyen']:>7.0f}{s['min']:>7.0f}"
              f"{s['max']:>7.0f}{s['proba']:>11.1f} %{r['proba']:>13.1f} %")

    dessiner(cas)
