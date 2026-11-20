"""
Génère le Gantt du projet en deux formats depuis les mêmes données :
  - ../gestion_projet/gantt.excalidraw  (à ouvrir sur https://excalidraw.com : menu > Ouvrir)
  - ../gestion_projet/gantt.png         (aperçu, nécessite matplotlib)
Modifier TASKS / WEEKS / MILESTONES puis relancer : python3 gantt.py
"""

import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "gestion_projet")

# Hypothèse : rendu + soutenance semaine du 11/01. À caler sur les vraies dates des cours.
WEEKS = ["23/11", "30/11", "07/12", "14/12", "21/12\nvacances", "28/12\nvacances", "04/01", "11/01"]

COLORS = {"Teddy": "#a5d8ff", "Ilias": "#b2f2bb", "Binôme": "#ffec99"}

# (phase, tâche, responsable, semaine début (0-based), semaine fin incluse)
TASKS = [
    ("0", "Cadrage (Git, Overleaf, Gantt)", "Binôme", 0, 0),
    ("1", "Rédaction de la spec", "Teddy", 0, 0),
    ("1", "État de l'art", "Ilias", 0, 1),
    ("1", "Validation de la spec par le prof", "Binôme", 1, 1),
    ("2", "Démonstrateur v1 (parser + tests)", "Teddy", 1, 1),
    ("3", "XSD niveau n et n+1", "Ilias", 2, 2),
    ("3", "Validation XSD en Python (lxml)", "Teddy", 2, 2),
    ("4", "Fusion automatique (F1-F6)", "Teddy", 3, 3),
    ("5", "Rapport HTML / IHM", "Teddy", 4, 4),
    ("6", "Évaluation + tableau de résultats", "Binôme", 5, 6),
    ("7", "Rédaction article", "Ilias", 1, 6),
    ("7", "Sections mise en œuvre + résultats", "Teddy", 5, 6),
    ("7", "Relecture croisée", "Binôme", 6, 6),
    ("8", "Slides + script de démo + vidéo secours", "Binôme", 7, 7),
]

# (libellé, semaine, position dans la semaine 0..1)
MILESTONES = [
    ("J1 spec validée", 1, 0.5),
    ("J2 démo v1", 1, 1.0),
    ("J3 XSD", 2, 1.0),
    ("J4 fusion", 3, 1.0),
    ("J5 démo présentable", 4, 1.0),
    ("J6 résultats écrits", 6, 0.5),
    ("J7 relecture finie", 6, 1.0),
    ("Rendu + soutenance", 7, 0.7),
]

# ---------------------------------------------------------------- géométrie
LABEL_W, COL_W, ROW_H, X0, Y0, HEAD_H = 330, 110, 40, 0, 80, 56


def _base(kind, x, y, w, h, **kw):
    el = {
        "id": f"{kind}-{random.randrange(1 << 30)}", "type": kind, "x": x, "y": y,
        "width": w, "height": h, "angle": 0, "strokeColor": "#1e1e1e",
        "backgroundColor": "transparent", "fillStyle": "solid", "strokeWidth": 1,
        "strokeStyle": "solid", "roughness": 1, "opacity": 100, "groupIds": [],
        "frameId": None, "roundness": None, "seed": random.randrange(1 << 30),
        "version": 1, "versionNonce": random.randrange(1 << 30), "isDeleted": False,
        "boundElements": None, "updated": 1, "link": None, "locked": False,
    }
    el.update(kw)
    return el


def text(x, y, s, size=16, align="left", w=None, color="#1e1e1e"):
    lines = s.split("\n")
    width = w or max(len(l) for l in lines) * size * 0.55
    return _base("text", x, y, width, size * 1.25 * len(lines), text=s, originalText=s,
                 fontSize=size, fontFamily=2, textAlign=align, verticalAlign="top",
                 containerId=None, lineHeight=1.25, strokeColor=color, autoResize=True)


def rect(x, y, w, h, bg="transparent", stroke="#1e1e1e", dashed=False, rounded=True):
    return _base("rectangle", x, y, w, h, backgroundColor=bg, strokeColor=stroke,
                 strokeStyle="dashed" if dashed else "solid",
                 roundness={"type": 3} if rounded else None)


def build_excalidraw():
    random.seed(42)
    els = []
    n = len(TASKS)
    total_w = LABEL_W + COL_W * len(WEEKS)
    els.append(text(X0, 0, "Gantt du projet 1 : confidentialité des modèles Capella", 28))
    els.append(text(X0, 40, "Hypothèse : rendu semaine du 11/01, à caler sur les dates des cours", 16,
                    color="#868e96"))
    # en-têtes semaines
    for i, wk in enumerate(WEEKS):
        x = X0 + LABEL_W + i * COL_W
        if "vacances" in wk:
            els.append(rect(x, Y0, COL_W, HEAD_H + n * ROW_H, bg="#f1f3f5", stroke="#ced4da",
                            rounded=False))
        els.append(text(x, Y0 + 8, wk, 16, align="center", w=COL_W))
    els.append(rect(X0, Y0, total_w, HEAD_H + n * ROW_H, rounded=False))
    els.append(text(X0 + 10, Y0 + 16, "Phase · tâche", 18))
    # lignes
    for r, (phase, name, owner, s, e) in enumerate(TASKS):
        y = Y0 + HEAD_H + r * ROW_H
        els.append(_base("line", X0, y, total_w, 0, points=[[0, 0], [total_w, 0]],
                         strokeColor="#dee2e6", lastCommittedPoint=None,
                         startBinding=None, endBinding=None, startArrowhead=None, endArrowhead=None))
        els.append(text(X0 + 10, y + 10, f"{phase} · {name}", 16, w=LABEL_W - 20))
        bx = X0 + LABEL_W + s * COL_W + 6
        bw = (e - s + 1) * COL_W - 12
        els.append(rect(bx, y + 7, bw, ROW_H - 14, bg=COLORS[owner]))
        els.append(text(bx, y + 11, owner, 14, align="center", w=bw))
    # jalons
    yb = Y0 + HEAD_H + n * ROW_H
    for i, (label, wk, pos) in enumerate(MILESTONES):
        x = X0 + LABEL_W + (wk + pos) * COL_W
        c = "#e03131"
        els.append(_base("diamond", x - 10, yb + 10, 20, 20, backgroundColor=c, strokeColor=c))
        els.append(text(x - 70, yb + 36 + (i % 3) * 22, label, 14, align="center", w=140, color=c))
    # légende
    ly = yb + 120
    for i, (k, c) in enumerate(COLORS.items()):
        els.append(rect(X0 + i * 150, ly, 30, 20, bg=c))
        els.append(text(X0 + i * 150 + 40, ly, k, 16))
    return {"type": "excalidraw", "version": 2, "source": "https://excalidraw.com",
            "elements": els, "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None},
            "files": {}}


def build_png(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    n = len(TASKS)
    fig, ax = plt.subplots(figsize=(13, 0.45 * n + 2.8))
    for i, wk in enumerate(WEEKS):
        if "vacances" in wk:
            ax.axvspan(i, i + 1, color="#f1f3f5", zorder=0)
    for r, (phase, name, owner, s, e) in enumerate(TASKS):
        ax.add_patch(FancyBboxPatch((s + 0.06, r + 0.18), e - s + 1 - 0.12, 0.64,
                                    boxstyle="round,pad=0,rounding_size=0.12",
                                    fc=COLORS[owner], ec="#495057",
                                    lw=0.8))
        ax.text((s + e + 1) / 2, r + 0.52, owner,
                ha="center", va="center", fontsize=8.5)
    for label, wk, pos in MILESTONES:
        c = "#e03131"
        ax.plot(wk + pos, n + 0.3, marker="D", color=c, ms=8, clip_on=False)
        ax.axvline(wk + pos, color=c, lw=0.6, ls=":", zorder=0)
    ax.set_yticks([r + 0.5 for r in range(n)], [f"{p} · {t}" for p, t, *_ in TASKS], fontsize=9)
    ax.set_xticks([i + 0.5 for i in range(len(WEEKS))], WEEKS, fontsize=9)
    ax.xaxis.tick_top()
    ax.set_xlim(0, len(WEEKS)); ax.set_ylim(n + 2.0, 0)
    for i, (label, wk, pos) in enumerate(MILESTONES):
        ax.text(wk + pos, n + 0.85 + (i % 3) * 0.4, label, ha="center", fontsize=8.5,
                color="#e03131")
    for s in ["right", "bottom", "left"]:
        ax.spines[s].set_visible(False)
    ax.set_title("Gantt du projet 1 (hypothèse : rendu la semaine du 11/01)", loc="left", pad=28)
    handles = [FancyBboxPatch((0, 0), 1, 1, fc=c, ec="#495057") for c in COLORS.values()]
    ax.legend(handles, COLORS.keys(), loc="upper right", bbox_to_anchor=(1, 1.13), ncol=4,
              fontsize=8.5, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "gantt.excalidraw"), "w", encoding="utf-8") as f:
        json.dump(build_excalidraw(), f, ensure_ascii=False, indent=1)
    print("écrit : gestion_projet/gantt.excalidraw")
    try:
        build_png(os.path.join(OUT, "gantt.png"))
        print("écrit : gestion_projet/gantt.png")
    except ImportError:
        print("matplotlib absent : pas d'aperçu PNG (pip install matplotlib)")
