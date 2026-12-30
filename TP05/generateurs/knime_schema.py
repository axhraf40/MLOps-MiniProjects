"""Schema du workflow KNIME tp5-fraude, dessine a partir de la liste des noeuds et des liens de knime_gen.py."""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams['font.family'] = 'Times New Roman'
N = {1: ('CSV Reader', 0, 1), 2: ('Number To String', 1, 1), 3: ('Partitioning\n75 % / 25 %', 2, 1),
     4: ('Logistic Regression\nLearner', 3, 2), 5: ('Logistic Regression\nPredictor', 4, 2), 6: ('Scorer', 5, 2), 15: ('Excel Writer', 6, 2),
     7: ('Random Forest\nLearner', 3, 1), 8: ('Random Forest\nPredictor', 4, 1), 9: ('Scorer', 5, 1), 16: ('Excel Writer', 6, 1),
     10: ('Gradient Boosted\nTrees Learner', 3, 0), 11: ('Gradient Boosted\nTrees Predictor', 4, 0), 12: ('Scorer', 5, 0), 17: ('Excel Writer', 6, 0)}
L = [(1, 2), (2, 3), (3, 4), (4, 5), (3, 5), (5, 6), (3, 7), (7, 8), (3, 8), (8, 9), (3, 10), (10, 11), (3, 11), (11, 12), (6, 15), (9, 16), (12, 17)]
fig, ax = plt.subplots(figsize=(13, 4.6)); W, H = .78, .5
for a, b in L:
    (_, x1, y1), (_, x2, y2) = N[a], N[b]
    ax.annotate('', (x2 - W/2, y2), (x1 + W/2, y1), arrowprops=dict(arrowstyle='->', color='#555', lw=1, connectionstyle='arc3,rad=0.08' if x2 - x1 > 1 else 'arc3'))
for i, (t, x, y) in N.items():
    ax.add_patch(FancyBboxPatch((x - W/2, y - H/2), W, H, boxstyle='round,pad=0.02', fc='#fff4d6' if 'Learner' in t else '#e8f0fa', ec='#333', zorder=3))
    ax.text(x, y, f'{t}\n(#{i})', ha='center', va='center', fontsize=9.5, zorder=4)
ax.set_xlim(-.6, 6.6); ax.set_ylim(-.5, 2.5); ax.axis('off')
plt.savefig(r'C:\mlops\shots\tp5_16_knime_schema.png', dpi=150, bbox_inches='tight')
