"""Gantt simplifié du projet 1 : une barre par phase. python3 gantt_simplifie.py -> gantt.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WEEKS = [f"S{i}" for i in range(1, 9)]
PHASES = [  # (phase, début, fin incluse) en index de semaine
    ("0. Cadrage", 0, 0),
    ("1. Spécification et état de l'art", 0, 1),
    ("2. Démonstrateur v1 (parseur)", 1, 1),
    ("3. Schémas XSD", 2, 2),
    ("4. Fusion automatique", 3, 3),
    ("5. Rapport / interface", 4, 4),
    ("6. Évaluation", 5, 6),
    ("7. Rédaction de l'article", 1, 6),
    ("8. Soutenance", 7, 7),
]
MILESTONES = [("J1 spec validée", 1.5), ("J2 démo v1", 2.0), ("J3 XSD", 3.0),
              ("J4 fusion", 4.0), ("Rendu", 7.7)]

n = len(PHASES)
fig, ax = plt.subplots(figsize=(11, 4.9))
ax.axvspan(4, 6, color="#f1f3f5", zorder=0)
ax.text(5, n + 0.05, "vacances", ha="center", fontsize=8, color="#868e96")
for r, (name, s, e) in enumerate(PHASES):
    ax.barh(r, e - s + 1 - 0.12, left=s + 0.06, height=0.6, color="#a5d8ff", edgecolor="#1c7ed6")
for k, (label, x) in enumerate(MILESTONES):
    ax.axvline(x, color="#e03131", lw=0.7, ls=":", zorder=0)
    ax.plot(x, n - 0.35, marker="D", color="#e03131", ms=7, clip_on=False)
    ax.text(x, n + 0.45 + (k % 2) * 0.4, label, ha="center", fontsize=8.5, color="#c92a2a")
ax.set_yticks(range(n), [p[0] for p in PHASES], fontsize=9.5)
ax.set_xticks([i + 0.5 for i in range(len(WEEKS))], WEEKS, fontsize=9)
ax.xaxis.tick_top()
ax.set_xlim(0, len(WEEKS))
ax.set_ylim(n + 1.2, -0.6)
ax.tick_params(axis="y", length=0)
for side in ["right", "bottom", "left"]:
    ax.spines[side].set_visible(False)
ax.set_title("Gantt du projet 1 : confidentialité des modèles Capella", loc="left", pad=26, fontsize=12)
fig.tight_layout()
fig.savefig("gantt.png", dpi=160)
print("écrit : gantt.png")
