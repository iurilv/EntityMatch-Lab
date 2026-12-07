import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path
from matplotlib.ticker import FuncFormatter


# ==========================================================
# CONFIGURACOES
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent

RESULTS_DIR = BASE_DIR / "results"
CHARTS_DIR = BASE_DIR / "charts"

CHARTS_DIR.mkdir(exist_ok=True)

DPI = 300

BACKGROUND = "#F8FAFC"
PRIMARY = "#2563EB"
SECONDARY = "#64748B"
SUCCESS = "#059669"
WARNING = "#D97706"
DANGER = "#DC2626"
TEXT = "#0F172A"
GRID = "#E2E8F0"


# ==========================================================
# IDENTIDADE VISUAL
# ==========================================================

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 19,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.labelcolor": TEXT,
    "text.color": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "figure.facecolor": BACKGROUND,
    "axes.facecolor": BACKGROUND,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.spines.bottom": False,
    "axes.axisbelow": True,
    "grid.color": GRID
})


# ==========================================================
# NOMES PARA EXIBICAO
# ==========================================================

ALGORITMOS = {
    "Levenshtein": "Levenshtein",
    "Damerau_Levenshtein": "Damerau-Levenshtein",
    "Jaro": "Jaro",
    "Jaro_Winkler": "Jaro-Winkler",
    "Jaccard": "Jaccard",
    "Token_Sort": "Token Sort Ratio",
    "Token_Set": "Token Set Ratio",
    "Soundex": "Soundex",
    "Cosine": "Cosine Similarity",
    "WRatio": "Weighted Ratio"
}

CENARIOS = {
    "abreviacao": "Abbreviation",
    "acentuacao": "Accent variation",
    "capitalizacao_espacos": "Case and whitespace",
    "exclusao": "Character deletion",
    "insercao": "Character insertion",
    "inversao_palavras": "Word reordering",
    "mesmo_primeiro_nome": "Same first name",
    "mesmo_sobrenome": "Same last name",
    "multiplas_divergencias": "Multiple variations",
    "nome_adicional": "Additional name",
    "nomes_distintos": "Different names",
    "nomes_muito_semelhantes": "Highly similar names",
    "substituicao": "Character substitution",
    "transposicao": "Character transposition"
}

ESTRATEGIAS = {
    "Baseline_Token_Set": "Token Set (Baseline)",
    "E01_Original": "E01 - Original",
    "E02_Complementar": "E02 - Complementary",
    "E03_Alternativo": "E03 - Alternative",
    "E04_Otimizado": "E04 - Optimized"
}

BLOCKING = {
    "Exhaustive": "Exhaustive Search",
    "Blocking_OR": "Blocking OR",
    "Blocking_AND2": "Blocking AND-2"
}


# ==========================================================
# FUNCOES AUXILIARES
# ==========================================================

def carregar(arquivo):

    return pd.read_csv(
        RESULTS_DIR / arquivo,
        sep=";",
        encoding="utf-8-sig"
    )


def criar_figura(titulo, subtitulo, tamanho=(12, 7)):

    fig, ax = plt.subplots(figsize=tamanho)

    fig.suptitle(
        titulo,
        x=0.06,
        y=0.96,
        ha="left",
        fontsize=21,
        fontweight="bold"
    )

    fig.text(
        0.06,
        0.905,
        subtitulo,
        fontsize=11,
        color=SECONDARY
    )

    return fig, ax


def rodape(fig, observacao):

    fig.text(
        0.06,
        0.045,
        "ENTITYMATCH LAB  |  Iuri Locatelli Vieira",
        fontsize=10,
        fontweight="bold",
        color=PRIMARY
    )

    fig.text(
        0.06,
        0.018,
        observacao,
        fontsize=8,
        color=SECONDARY
    )


def salvar(fig, arquivo):

    destino = CHARTS_DIR / arquivo

    fig.savefig(
        destino,
        dpi=DPI,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
        pad_inches=0.25
    )

    plt.close(fig)

    print(f"Gerado: {arquivo}")


def rotular_barras_horizontais(
    ax,
    barras,
    formato="{:.2f}%",
    deslocamento=0.8
):

    for barra in barras:

        valor = barra.get_width()

        ax.text(
            valor + deslocamento,
            barra.get_y() + barra.get_height() / 2,
            formato.format(valor),
            va="center",
            fontsize=10,
            fontweight="bold"
        )


# ==========================================================
# GRAFICO 01 - RANKING DOS ALGORITMOS
# ==========================================================

def grafico_ranking():

    df = carregar("benchmark_test.csv")

    df = df[
        df["Modalidade"] == "Normalized"
    ].copy()

    df = df.sort_values("F1_Score")

    nomes = df["Algoritmo"].map(ALGORITMOS)

    cores = [
        SUCCESS if algoritmo == "Token_Set"
        else PRIMARY
        for algoritmo in df["Algoritmo"]
    ]

    fig, ax = criar_figura(
        "Text Similarity Algorithm Benchmark",
        "10 algorithms | 700 test pairs | Calibrated thresholds"
    )

    barras = ax.barh(
        nomes,
        df["F1_Score"],
        color=cores,
        height=0.65
    )

    rotular_barras_horizontais(ax, barras)

    ax.set_xlim(0, 108)
    ax.set_xlabel("F1-score (%)")
    ax.grid(axis="x", alpha=0.8)

    fig.subplots_adjust(
        left=0.25,
        right=0.96,
        top=0.84,
        bottom=0.15
    )

    rodape(
        fig,
        "Synthetic Brazilian names | Normalized matching"
    )

    salvar(fig, "01_algorithm_ranking.png")


# ==========================================================
# GRAFICO 02 - IMPACTO DA NORMALIZACAO
# ==========================================================

def grafico_normalizacao():

    df = carregar("benchmark_test.csv")

    tabela = df.pivot(
        index="Algoritmo",
        columns="Modalidade",
        values="F1_Score"
    )

    tabela = tabela.sort_values(
        "Normalized"
    )

    nomes = [
        ALGORITMOS[nome]
        for nome in tabela.index
    ]

    y = np.arange(len(tabela))

    altura = 0.34

    fig, ax = criar_figura(
        "The Impact of Data Normalization",
        "F1-score comparison | Independently calibrated thresholds",
        tamanho=(13, 8)
    )

    barras_raw = ax.barh(
        y - altura / 2,
        tabela["Raw"],
        height=altura,
        color=SECONDARY,
        label="Raw"
    )

    barras_norm = ax.barh(
        y + altura / 2,
        tabela["Normalized"],
        height=altura,
        color=PRIMARY,
        label="Normalized"
    )

    rotular_barras_horizontais(
        ax,
        barras_raw,
        formato="{:.1f}%"
    )

    rotular_barras_horizontais(
        ax,
        barras_norm,
        formato="{:.1f}%"
    )

    ax.set_yticks(y)
    ax.set_yticklabels(nomes)

    ax.set_xlim(0, 108)
    ax.set_xlabel("F1-score (%)")
    ax.grid(axis="x", alpha=0.8)

    ax.legend(
        loc="lower right",
        frameon=False
    )

    fig.subplots_adjust(
        left=0.25,
        right=0.96,
        top=0.84,
        bottom=0.14
    )

    rodape(
        fig,
        "Normalization improved F1-score in 9 of 10 algorithms."
    )

    salvar(fig, "02_normalization_impact.png")


# ==========================================================
# GRAFICO 03 - ACURACIA POR CENARIO
# ==========================================================

def grafico_cenarios():

    df = carregar("benchmark_by_scenario.csv")

    df = df[
        (df["Modalidade"] == "Normalized")
        & (df["Algoritmo"] == "Token_Set")
    ].copy()

    df = df.sort_values(
        ["Accuracy", "Cenario"]
    )

    nomes = df["Cenario"].map(CENARIOS)

    cores = [
        SUCCESS if valor >= 99.99
        else WARNING if valor >= 70
        else DANGER
        for valor in df["Accuracy"]
    ]

    fig, ax = criar_figura(
        "Token Set Ratio: Scenario Analysis",
        "14 experimental scenarios | Threshold = 87",
        tamanho=(13, 9)
    )

    barras = ax.barh(
        nomes,
        df["Accuracy"],
        color=cores,
        height=0.65
    )

    rotular_barras_horizontais(ax, barras)

    ax.set_xlim(0, 110)
    ax.set_xlabel("Accuracy (%)")
    ax.grid(axis="x", alpha=0.8)

    fig.subplots_adjust(
        left=0.27,
        right=0.96,
        top=0.85,
        bottom=0.13
    )

    rodape(
        fig,
        "100% accuracy in 12 of 14 synthetic scenarios."
    )

    salvar(fig, "03_scenario_accuracy.png")


# ==========================================================
# GRAFICO 04 - ENSEMBLE
# ==========================================================

def grafico_ensemble():

    df = carregar("ensemble_test.csv")

    df = df.sort_values("F1_Score")

    nomes = df["Estrategia"].map(ESTRATEGIAS)

    cores = [
        SUCCESS
        if estrategia == "Baseline_Token_Set"
        else PRIMARY
        for estrategia in df["Estrategia"]
    ]

    fig, ax = criar_figura(
        "Single Algorithm vs. Ensemble Matching",
        "286 weight combinations | 28,886 grid search configurations"
    )

    barras = ax.barh(
        nomes,
        df["F1_Score"],
        color=cores,
        height=0.60
    )

    rotular_barras_horizontais(ax, barras)

    ax.set_xlim(0, 108)
    ax.set_xlabel("F1-score (%)")
    ax.grid(axis="x", alpha=0.8)

    fig.subplots_adjust(
        left=0.25,
        right=0.96,
        top=0.82,
        bottom=0.16
    )

    rodape(
        fig,
        "Exploratory results | The individual baseline remained superior."
    )

    salvar(fig, "04_ensemble_comparison.png")


# ==========================================================
# GRAFICO 05 - REDUCAO DAS COMPARACOES
# ==========================================================

def grafico_blocking_reducao():

    df = carregar("blocking_summary.csv")

    ordem = [
        "Exhaustive",
        "Blocking_OR",
        "Blocking_AND2"
    ]

    df = (
        df.set_index("Estrategia")
        .loc[ordem]
        .reset_index()
    )

    nomes = df["Estrategia"].map(BLOCKING)

    fig, ax = criar_figura(
        "Blocking: Reducing the Search Space",
        "10,000 reference records | 350 queries | Token Set Ratio"
    )

    barras = ax.barh(
        nomes,
        df["Comparacoes"],
        color=[SECONDARY, PRIMARY, SUCCESS],
        height=0.50
    )

    ax.invert_yaxis()

    for barra, registro in zip(
        barras,
        df.to_dict("records")
    ):

        valor = registro["Comparacoes"]

        reducao = registro["Reducao_Percentual"]

        ax.text(
            valor + 35000,
            barra.get_y() + barra.get_height() / 2,
            f"{valor:,.0f} ({reducao:.2f}% reduction)",
            va="center",
            fontsize=10,
            fontweight="bold"
        )

    ax.set_xlim(
        0,
        df["Comparacoes"].max() * 1.45
    )

    ax.xaxis.set_major_formatter(
        FuncFormatter(
            lambda x, _: f"{x / 1000000:.1f}M"
        )
    )

    ax.set_xlabel("Similarity comparisons")
    ax.grid(axis="x", alpha=0.8)

    fig.subplots_adjust(
        left=0.23,
        right=0.96,
        top=0.82,
        bottom=0.16
    )

    rodape(
        fig,
        "Blocking AND-2 avoided 3,494,797 similarity comparisons."
    )

    salvar(fig, "05_blocking_reduction.png")


# ==========================================================
# GRAFICO 06 - SPEEDUP
# ==========================================================

def grafico_blocking_speedup():

    df = carregar("blocking_summary.csv")

    ordem = [
        "Exhaustive",
        "Blocking_OR",
        "Blocking_AND2"
    ]

    df = (
        df.set_index("Estrategia")
        .loc[ordem]
        .reset_index()
    )

    nomes = df["Estrategia"].map(BLOCKING)

    fig, ax = criar_figura(
        "Blocking: Computational Performance",
        "Search speedup relative to exhaustive matching"
    )

    barras = ax.barh(
        nomes,
        df["Speedup"],
        color=[SECONDARY, PRIMARY, SUCCESS],
        height=0.50
    )

    ax.invert_yaxis()

    for barra, registro in zip(
        barras,
        df.to_dict("records")
    ):

        speedup = registro["Speedup"]

        recall = registro["Recall_Baseline"]

        ax.text(
            speedup + 1.5,
            barra.get_y() + barra.get_height() / 2,
            f"{speedup:.2f}x",
            va="center",
            fontsize=12,
            fontweight="bold"
        )

        ax.text(
            0,
            barra.get_y() + barra.get_height() + 0.12,
            f"Baseline recall: {recall:.2f}%",
            fontsize=10,
            color=SECONDARY
        )

    ax.set_xlim(
        0,
        df["Speedup"].max() * 1.25
    )

    ax.set_ylim(2.6, -0.5)

    ax.set_xlabel("Speedup (x)")
    ax.grid(axis="x", alpha=0.8)

    fig.subplots_adjust(
        left=0.23,
        right=0.96,
        top=0.82,
        bottom=0.16
    )

    rodape(
        fig,
        "Single-run benchmark | Index construction time excluded."
    )

    salvar(fig, "06_blocking_speedup.png")


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    print("=" * 80)
    print("ENTITYMATCH LAB - CHART GENERATOR")
    print("=" * 80)

    grafico_ranking()

    grafico_normalizacao()

    grafico_cenarios()

    grafico_ensemble()

    grafico_blocking_reducao()

    grafico_blocking_speedup()

    print("\n" + "=" * 80)
    print("6 GRAFICOS GERADOS COM SUCESSO")
    print(f"Diretorio: {CHARTS_DIR}")
    print(f"Resolucao: {DPI} DPI")
    print("=" * 80)


if __name__ == "__main__":

    main()