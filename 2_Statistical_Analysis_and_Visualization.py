# =========================================================
# STATISTICAL ANALYSIS AND VISUALIZATION
# Description: Compares two populations using Mann-Whitney U test,
# calculates Spearman correlation, and generates a multi-panel figure.
# =========================================================

import pandas as pd
import numpy as np
import os
import glob
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import warnings

warnings.filterwarnings('ignore')

# --- SETTINGS ---
LANG = "EN" # Choose "EN" for English or "RU" for Russian

GROUP_A_PREFIX = "silt"
GROUP_A_RANGE = (1, 7)
GROUP_B_PREFIX = "sand"
GROUP_B_RANGE = (1, 10)

GROUP_A = [f"{GROUP_A_PREFIX}_{i}" for i in range(GROUP_A_RANGE[0], GROUP_A_RANGE[1] + 1)]
GROUP_B = [f"{GROUP_B_PREFIX}_{i}" for i in range(GROUP_B_RANGE[0], GROUP_B_RANGE[1] + 1)]

# --- TRANSLATIONS ---
TRANS = {
    "EN": {
        "label_a": "Silt", "label_b": "Sand",
        "length_axis": "Length (mm)", "tort_axis": "Tortuosity (a.u.)", "curv_axis": "Mean Curvature",
        "outlier_text": "*Outlier (1.32)\nnot shown", "filename": "Figure_Morphometrics_EN.png"
    },
    "RU": {
        "label_a": "Ил", "label_b": "Песок",
        "length_axis": "Длина (мм)", "tort_axis": "Извилистость (отн. ед.)", "curv_axis": "Средняя кривизна",
        "outlier_text": "*Выброс (1.32)\nне показан", "filename": "Figure_Morphometrics_RU.png"
    }
}
T = TRANS[LANG]
LABEL_A, LABEL_B = T["label_a"], T["label_b"]

sns.set_theme(style="whitegrid", font_scale=1.3)
plt.rcParams['figure.dpi'] = 300
plt.rcParams['font.family'] = 'sans-serif'
palette = {LABEL_A: "#66c2a5", LABEL_B: "#fc8d62"}

# --- LOAD DATA ---
csv_files = glob.glob("curvature_results_3D*.csv")
df_list = [pd.read_csv(f) for f in csv_files]
df = pd.concat(df_list, ignore_index=True)

df['Average_Length_mm'] = (df['Length_View1_mm'] + df['Length_View2_mm']) / 2.0
df['Group'] = 'Unknown'
df.loc[df['Filename'].isin(GROUP_A), 'Group'] = LABEL_A
df.loc[df['Filename'].isin(GROUP_B), 'Group'] = LABEL_B
df = df[df['Group'] != 'Unknown'].copy()

# --- STATISTICAL TESTS ---
print("--- DESCRIPTIVE STATISTICS (Median [IQR]) ---")
for group in [LABEL_A, LABEL_B]:
    group_df = df[df['Group'] == group]
    if len(group_df) == 0: continue
    print(f"\n{group} (N={len(group_df)}):")
    for col in ['Average_Length_mm', 'Mean_Curvature_3D', 'Tortuosity']:
        median = group_df[col].median()
        q1 = group_df[col].quantile(0.25)
        q3 = group_df[col].quantile(0.75)
        print(f"  {col}: {median:.4f} [{q1:.4f} - {q3:.4f}]")

print("\n--- MANN-WHITNEY U TEST ---")
for metric in ['Average_Length_mm', 'Mean_Curvature_3D', 'Tortuosity']:
    a_vals = df[df['Group'] == LABEL_A][metric]
    b_vals = df[df['Group'] == LABEL_B][metric]
    if len(a_vals) < 2 or len(b_vals) < 2: continue
    stat, p_value = stats.mannwhitneyu(a_vals, b_vals, alternative='two-sided')
    print(f"{metric}: p-value: {p_value:.5f}")

print("\n--- SPEARMAN CORRELATION ---")
rho1, p1 = stats.spearmanr(df['Average_Length_mm'], df['Mean_Curvature_3D'])
print(f"Length vs Mean Curvature: rho={rho1:.3f}, p={p1:.5f}")
rho2, p2 = stats.spearmanr(df['Average_Length_mm'], df['Tortuosity'])
print(f"Length vs Tortuosity: rho={rho2:.3f}, p={p2:.5f}")

# --- MULTI-PANEL VISUALIZATION (VERTICAL) ---
fig, axes = plt.subplots(3, 1, figsize=(7, 15)) 

# Panel A: Length
sns.boxplot(x='Group', y='Average_Length_mm', data=df, ax=axes[0], width=0.5, palette=palette, showfliers=False)
sns.stripplot(x='Group', y='Average_Length_mm', data=df, ax=axes[0], color='black', size=7, alpha=0.8, jitter=0.15)
axes[0].set_xlabel('')
axes[0].set_ylabel(T["length_axis"], fontsize=14)
axes[0].text(0.02, 0.95, 'A', transform=axes[0].transAxes, fontsize=20, fontweight='bold', va='top')

# Panel B: Tortuosity
sns.boxplot(x='Group', y='Tortuosity', data=df, ax=axes[1], width=0.5, palette=palette, showfliers=False)
sns.stripplot(x='Group', y='Tortuosity', data=df, ax=axes[1], color='black', size=7, alpha=0.8, jitter=0.15)
axes[1].set_xlabel('')
axes[1].set_ylabel(T["tort_axis"], fontsize=14)
axes[1].text(0.02, 0.95, 'B', transform=axes[1].transAxes, fontsize=20, fontweight='bold', va='top')
axes[1].set_ylim(1.0, 1.15)
axes[1].text(1, 1.11, T["outlier_text"], ha='center', va='center', fontsize=10, 
             bbox=dict(facecolor='white', alpha=0.8, edgecolor='gray'))

# Panel C: Correlation
sns.scatterplot(x='Average_Length_mm', y='Mean_Curvature_3D', hue='Group', 
                data=df, ax=axes[2], s=100, palette=palette, alpha=0.9, edgecolor='black')
sns.regplot(x='Average_Length_mm', y='Mean_Curvature_3D', data=df, ax=axes[2],
            scatter=False, color='gray', line_kws={"linestyle":"--", "alpha":0.6})
axes[2].set_xlabel(T["length_axis"], fontsize=14)
axes[2].set_ylabel(T["curv_axis"], fontsize=14)
axes[2].text(0.02, 0.95, 'C', transform=axes[2].transAxes, fontsize=20, fontweight='bold', va='top')

handles, labels = axes[2].get_legend_handles_labels()
axes[2].legend(handles=handles, labels=labels, title=None, loc='upper left', bbox_to_anchor=(0.05, 0.85), frameon=True)

plt.tight_layout()
plt.savefig(T["filename"], bbox_inches='tight')
print(f"\nGraph saved as: {T['filename']}")