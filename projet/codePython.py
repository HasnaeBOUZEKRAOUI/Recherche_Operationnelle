import csv
import networkx as nx

DEPART, ARRIVEE, LIMITE = "N01", "N30", 1710   # limite du client (minutes)

########################################  QUESTION 1 : HASNAE BOUZEKRAOUI  ###########################
# ============================================================
# PARTIE 0 : charger et vérifier les données
# ============================================================
def charger_graphe(fichier="chaine_donnees.csv"):
    G = nx.DiGraph()                              # graphe orienté (les flèches ont un sens)
    with open(fichier, encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            # chaque ligne du CSV = une flèche (étape) avec sa durée en minutes
            G.add_edge(ligne["depart"], ligne["arrivee"], weight=float(ligne["duree_min"]))
    return G


def partie0_verification(G):
    print("=== PARTIE 0 : verification des donnees ===")
    print("Nombre de noeuds :", G.number_of_nodes(), "(attendu : 30)")
    print("Nombre d'etapes :", G.number_of_edges(), "(attendu : 54)")
    durees = [a["weight"] for _, _, a in G.edges(data=True)]
    print("Duree min / max / somme :", min(durees), "/", max(durees), "/", sum(durees))
    print("Noeuds sans etape entrante (sources) :", [n for n in G if G.in_degree(n) == 0])
    print("Noeuds sans etape sortante (puits)   :", [n for n in G if G.out_degree(n) == 0])
    print("Etapes qui boucle sur le meme noeud   :", list(nx.selfloop_edges(G)))
    print()


# ============================================================
# PARTIE 1 : y a-t-il un circuit ?
# ============================================================
def partie1_sans_circuit(G):
    print("=== PARTIE 1 : absence de circuit ===")
    # Preuve "à la main" : chaque flèche va-t-elle vers un numéro PLUS GRAND ?
    tous_croissants = all(int(u[1:]) < int(v[1:]) for u, v in G.edges())
    print("Toutes les fleches vont vers un numero plus grand :", tous_croissants)
    # verification automatique par networkx
    sans_circuit = nx.is_directed_acyclic_graph(G)
    print("Graphe sans circuit (NetworkX) :", sans_circuit)
    print()
    return sans_circuit


# ============================================================
# PARTIE 2 : ordre topologique
# ============================================================
def partie2_ordre_topologique(G):
    print("=== PARTIE 2 : ordre topologique ===")
    ordre = list(nx.topological_sort(G))
    print(" -> ".join(ordre))
    print()
    return ordre


# ============================================================
# PARTIE 3 : délai pire-cas, calcul "à la main" puis vérification NetworkX
# ============================================================
def partie3_delai_pire_cas(G, ordre):
    print("=== PARTIE 3 : dates au plus tot et delai pire-cas ===")
    # t[n] = date au plus tôt (en minutes) à laquelle on peut atteindre le nœud n
    t = {n: 0 for n in G}
    pred = {}                                    # pred[n] = nœud qui impose cette date
    for u in ordre:                              # on parcourt dans l'ordre topologique
        for v, a in G[u].items():
            if t[u] + a["weight"] > t[v]:        # on garde le MAXIMUM (la plus lente des étapes d'arrivée)
                t[v] = t[u] + a["weight"]
                pred[v] = u
    print("Date au plus tet de chaque noeud (min) :")
    for n in ordre:
        print(f"  {n} : {t[n]:6.0f}   (predecesseur retenu : {pred.get(n, '-')})")

    # On remonte de N30 vers N01 avec les prédécesseurs pour retrouver le chemin critique
    chemin = [ARRIVEE]
    while chemin[-1] != DEPART:
        chemin.append(pred[chemin[-1]])
    chemin.reverse()

    print("\nChemin critique (calcul manuel) :", " -> ".join(chemin))
    print(f"Nombre d'etapes du chemin critique : {len(chemin) - 1}")
    print(f"Delai pire-cas (calcul manuel) : {t[ARRIVEE]:.0f} min = {t[ARRIVEE] / 60:.1f} h")

    # Vérification avec les fonctions toutes faites de NetworkX : on doit trouver la même chose
    chemin_nx = nx.dag_longest_path(G)
    delai_nx = nx.dag_longest_path_length(G)
    print(f"Verification NetworkX : {delai_nx:.0f} min | même chemin : {chemin_nx == chemin}")

    print("\nDetail du chemin critique (etape, duree, cumul) :")
    cumul = 0
    for u, v in zip(chemin, chemin[1:]):
        d = G[u][v]["weight"]
        cumul += d
        print(f"  {u} -> {v} : {d:4.0f} min   cumul = {cumul:5.0f} min")
    print()
    return t, chemin, t[ARRIVEE]


# ============================================================
# PARTIE 4 : comparaison avec la limite du client
# ============================================================
def partie4_comparaison(delai):
    print("=== PARTIE 4 : comparaison avec la limite du client ===")
    print(f"Delai pire-cas : {delai:.0f} min ({delai / 60:.1f} h)")
    print(f"Limite client  : {LIMITE} min ({LIMITE / 60:.1f} h)")
    if delai <= LIMITE:
        print("-> Limite RESPECTEE.")
    else:
        exces = delai - LIMITE
        print(f"-> Limite NON respectee : depassement de {exces:.0f} min "
              f"({exces / 60:.1f} h, soit {100 * exces / LIMITE:.1f} % de la limite).")
    print()

# ============================================================
# PARTIE 5 (facultative) : dessiner le graphe, chemin critique en rouge
# ============================================================
NAVY, RED, SLATE, GREEN = "#14284b", "#e0452f", "#8c9bb0", "#1f9d6b"
BAND = ["#eef3fb", "#f6f2fb", "#eef7f3"]


def partie5_dessin(G, chemin, delai, limite=LIMITE, fichier="graphe.png"):
    import matplotlib
    matplotlib.use("Agg")                   
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle
    from matplotlib.lines import Line2D
    crit=set(zip(chemin,chemin[1:]))
    pos={}
    for n in G:
        i=int(n[1:])-1; r=i//10; c=i%10
        if r==1: c=9-c
        pos[n]=(c*2.0,-r*3.6)
    fig,ax=plt.subplots(figsize=(14,10)); fig.patch.set_facecolor("white")
    # bandes de rangees
    noms=["Étapes 1 à 10  (N01 → N10)","Étapes 11 à 20  (N11 → N20, lu de droite à gauche)","Étapes 21 à 30  (N21 → N30)"]
    for r in range(3):
        y=-r*3.6
        ax.add_patch(FancyBboxPatch((-0.9,y-1.15),19.8,2.3,boxstyle="round,pad=0,rounding_size=0.35",fc=BAND[r],ec="none",zorder=0))
        ax.text(18.75,y+0.9,noms[r],fontsize=8.5,color="#5b6b84",va="center",ha="right",style="italic",zorder=9,
                bbox=dict(boxstyle="round,pad=0.25",fc=BAND[r],ec="none",alpha=0.95))
    # arcs gris puis arcs critiques
    for crit_pass in (False,True):
        for u,v,a in G.edges(data=True):
            c=(u,v) in crit
            if c!=crit_pass: continue
            (x1,y1),(x2,y2)=pos[u],pos[v]
            span=int(v[1:])-int(u[1:]); same=abs(y1-y2)<1e-9
            if same and span==1: rad=0
            elif same: rad=-0.35 if x2>x1 else 0.35
            else: rad=0.15
            if c:
                ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),connectionstyle=f"arc3,rad={rad}",arrowstyle="-",
                    color="white",lw=7,shrinkA=17,shrinkB=17,zorder=3))
            p=FancyArrowPatch((x1,y1),(x2,y2),connectionstyle=f"arc3,rad={rad}",
                arrowstyle="-|>,head_length=0.55,head_width=0.28" if c else "-|>,head_length=0.4,head_width=0.18",
                mutation_scale=17 if c else 10,color=RED if c else SLATE,alpha=1 if c else 0.55,
                lw=3.2 if c else 0.9,shrinkA=17,shrinkB=17,zorder=4 if c else 2)
            ax.add_patch(p)
            if c:
                mx,my=(x1+x2)/2,(y1+y2)/2
                if same and span==1: my+=0.33
                elif same: my+=0.175*abs(x2-x1)
                else: mx,my=mx+0.5*rad*(y2-y1),my-0.5*rad*(x2-x1)
                d=int(a["weight"]); big=d>=240
                ax.text(mx,my,f"{d}",fontsize=9 if big else 8,fontweight="bold",color="white",ha="center",va="center",zorder=7,
                    bbox=dict(boxstyle="round,pad=0.22",fc=NAVY if big else RED,ec="white",lw=1.2))
    # noeuds
    for n,(x,y) in pos.items():
        if n=="N01": fc,tc=GREEN,"white"
        elif n=="N30": fc,tc=NAVY,"white"
        elif n in chemin: fc,tc=RED,"white"
        else: fc,tc="white",NAVY
        ax.add_patch(Circle((x+0.03,y-0.05),0.47,fc="#00000022",ec="none",zorder=5))      # ombre
        ax.add_patch(Circle((x,y),0.46,fc=fc,ec=NAVY if fc=="white" else "white",lw=1.6,zorder=6))
        ax.text(x,y,n,ha="center",va="center",fontsize=8.5,fontweight="bold",color=tc,zorder=8)
    ax.text(pos["N01"][0],pos["N01"][1]-0.85,"DÉBUT",ha="center",fontsize=9,fontweight="bold",color=GREEN)
    ax.text(pos["N30"][0],pos["N30"][1]-0.85,"FIN",ha="center",fontsize=9,fontweight="bold",color=NAVY)
    # titre
    ax.text(9,2.75,"Chaîne de traitement de données",ha="center",fontsize=19,fontweight="bold",color=NAVY)
    ax.text(9,2.1,"30 nœuds · 54 étapes · durées en minutes · le chemin critique est en rouge",ha="center",fontsize=10.5,color="#5b6b84")
    # légende
    leg=[Line2D([0],[0],color=RED,lw=3.4,label="Chemin critique (20 étapes)"),
         Line2D([0],[0],color=SLATE,lw=1,alpha=.7,label="Autres étapes"),
         Line2D([0],[0],marker="s",color="w",markerfacecolor=NAVY,markersize=11,label="Étape de 240 min (la plus longue)"),
         Line2D([0],[0],marker="o",color="w",markerfacecolor=GREEN,markersize=11,label="Départ N01"),
         Line2D([0],[0],marker="o",color="w",markerfacecolor=NAVY,markersize=11,label="Arrivée N30")]
    ax.legend(handles=leg,loc="lower left",bbox_to_anchor=(0.0,0.0),ncol=5,frameon=False,fontsize=9,handletextpad=0.5,columnspacing=1.6)
    # encadré résultat
    ex=delai-limite
    ax.add_patch(FancyBboxPatch((4.2,-9.95),9.6,1.15,boxstyle="round,pad=0.02,rounding_size=0.25",fc="white",ec=RED,lw=2,zorder=8))
    ax.text(9,-9.25,f"Délai pire-cas : {delai:.0f} min  (33 h 30)",ha="center",fontsize=13,fontweight="bold",color=NAVY,zorder=9)
    ax.text(9,-9.72,f"Limite du client : {limite} min  →  dépassement de {ex:.0f} min (5 h)",ha="center",fontsize=10.5,color=RED,fontweight="bold",zorder=9)
    ax.set_xlim(-1.1,19.1); ax.set_ylim(-11.0,3.4); ax.axis("off")
    plt.tight_layout(pad=0.4); plt.savefig(fichier,dpi=200,facecolor="white"); plt.close()
    print(f"=== PARTIE 5 : dessin enregistre dans {fichier} ===")

# ============================================================
if __name__ == "__main__":
    G = charger_graphe()
    partie0_verification(G)
    if partie1_sans_circuit(G):
        ordre = partie2_ordre_topologique(G)
        t, chemin, delai = partie3_delai_pire_cas(G, ordre)
        partie4_comparaison(delai)
        partie5_dessin(G, chemin, delai)
    else:
        print("Il y a un circuit : le calcul du plus long chemin n'est pas possible.")

