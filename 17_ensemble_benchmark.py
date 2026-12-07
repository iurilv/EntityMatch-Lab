import importlib.util
import time

from pathlib import Path
from itertools import product

import numpy as np
import pandas as pd


# ==========================================================
# CONFIGURACOES
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

THRESHOLDS = np.arange(0, 101)

RESULTS_DIR.mkdir(exist_ok=True)


# ==========================================================
# REAPROVEITAMENTO DO BENCHMARK ANTERIOR
# ==========================================================

spec = importlib.util.spec_from_file_location(
    "threshold_benchmark",
    BASE_DIR / "16_threshold_benchmark.py"
)

benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)

avaliar = benchmark.avaliar
carregar_dataset = benchmark.carregar_dataset
calcular_scores = benchmark.calcular_scores


# ==========================================================
# CONFIGURACOES FIXAS
# ==========================================================

ESTRATEGIAS = {
    "Baseline_Token_Set": {
        "Token_Set": 1.0
    },

    "E01_Original": {
        "Token_Set": 0.4,
        "Jaro_Winkler": 0.3,
        "Token_Sort": 0.3
    },

    "E02_Complementar": {
        "Token_Set": 0.4,
        "Jaro": 0.3,
        "WRatio": 0.3
    },

    "E03_Alternativo": {
        "Token_Set": 0.4,
        "WRatio": 0.3,
        "Cosine": 0.3
    }
}

ALGORITMOS_OTIMIZACAO = [
    "Token_Set",
    "Jaro",
    "WRatio",
    "Cosine"
]


# ==========================================================
# CALCULO DO SCORE PONDERADO
# ==========================================================

def score_ensemble(df, pesos):

    if not np.isclose(sum(pesos.values()), 1.0):

        raise ValueError(
            "A soma dos pesos deve ser igual a 1."
        )

    score = np.zeros(len(df), dtype=float)

    for algoritmo, peso in pesos.items():

        score += (
            df[algoritmo].to_numpy(dtype=float)
            * peso
        )

    return score


# ==========================================================
# CALIBRACAO VETORIZADA DOS THRESHOLDS
# ==========================================================

def calibrar(scores, y_real):

    scores = np.asarray(scores, dtype=float)
    y_real = np.asarray(y_real, dtype=int)

    predicoes = (
        scores[:, None] >= THRESHOLDS[None, :]
    )

    positivos = y_real[:, None] == 1
    negativos = y_real[:, None] == 0

    tp = np.sum(predicoes & positivos, axis=0)
    fp = np.sum(predicoes & negativos, axis=0)

    fn = np.sum(~predicoes & positivos, axis=0)
    tn = np.sum(~predicoes & negativos, axis=0)

    precision = np.divide(
        tp,
        tp + fp,
        out=np.zeros(len(THRESHOLDS)),
        where=(tp + fp) != 0
    )

    recall = np.divide(
        tp,
        tp + fn,
        out=np.zeros(len(THRESHOLDS)),
        where=(tp + fn) != 0
    )

    f1 = np.divide(
        2 * tp,
        2 * tp + fp + fn,
        out=np.zeros(len(THRESHOLDS)),
        where=(2 * tp + fp + fn) != 0
    )

    ranking = pd.DataFrame({
        "Threshold": THRESHOLDS,
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "Accuracy": (tp + tn) / len(y_real) * 100,
        "Precision": precision * 100,
        "Recall": recall * 100,
        "F1_Score": f1 * 100
    })

    ranking = ranking.sort_values(
        by=[
            "F1_Score",
            "Precision",
            "Recall",
            "Threshold"
        ],
        ascending=False
    )

    return ranking.iloc[0].to_dict()


# ==========================================================
# FORMATACAO DOS PESOS
# ==========================================================

def formatar_pesos(pesos):

    return " | ".join(
        f"{algoritmo}={peso:.0%}"
        for algoritmo, peso in pesos.items()
    )


# ==========================================================
# OTIMIZACAO COMBINATORIA
# ==========================================================

def otimizar_pesos(df):

    resultados = []

    melhor_configuracao = None
    melhor_chave = None

    y_real = df["match_esperado"]

    inicio = time.perf_counter()

    for combinacao in product(range(11), repeat=4):

        if sum(combinacao) != 10:

            continue

        pesos = {
            algoritmo: valor / 10
            for algoritmo, valor in zip(
                ALGORITMOS_OTIMIZACAO,
                combinacao
            )
        }

        scores = score_ensemble(df, pesos)

        metricas = calibrar(scores, y_real)

        resultados.append({
            **pesos,
            **metricas
        })

        chave = (
            metricas["F1_Score"],
            metricas["Precision"],
            metricas["Recall"],
            metricas["Threshold"]
        )

        if melhor_chave is None or chave > melhor_chave:

            melhor_chave = chave

            melhor_configuracao = {
                "pesos": pesos.copy(),
                "metricas": metricas.copy()
            }

    tempo = time.perf_counter() - inicio

    df_resultados = pd.DataFrame(resultados)

    df_resultados = df_resultados.sort_values(
        by=[
            "F1_Score",
            "Precision",
            "Recall",
            "Threshold"
        ],
        ascending=False
    )

    print("\nGRID SEARCH CONCLUIDO")

    print(f"Combinacoes: {len(df_resultados)}")

    print(
        f"Configuracoes avaliadas: "
        f"{len(df_resultados) * len(THRESHOLDS)}"
    )

    print(f"Tempo: {tempo:.4f} segundos")

    print(
        "Melhores pesos:",
        formatar_pesos(
            melhor_configuracao["pesos"]
        )
    )

    print(
        "Melhor threshold:",
        melhor_configuracao["metricas"]["Threshold"]
    )

    return melhor_configuracao, df_resultados


# ==========================================================
# AVALIACAO DAS ESTRATEGIAS
# ==========================================================

def avaliar_estrategia(
    nome,
    pesos,
    threshold,
    df
):

    scores = score_ensemble(df, pesos)

    predicoes = (scores >= threshold).astype(int)

    metricas = avaliar(
        df["match_esperado"],
        predicoes
    )

    return {
        "Estrategia": nome,
        "Pesos": formatar_pesos(pesos),
        "Threshold": int(threshold),
        "Total_Pares": len(df),
        **metricas
    }


# ==========================================================
# AVALIACAO POR CENARIO
# ==========================================================

def avaliar_cenarios(
    nome,
    pesos,
    threshold,
    df
):

    resultados = []

    for cenario, grupo in df.groupby("cenario"):

        resultado = avaliar_estrategia(
            nome,
            pesos,
            threshold,
            grupo
        )

        resultados.append({
            "Cenario": cenario,
            **resultado
        })

    return resultados


# ==========================================================
# AVALIACAO DOS HOMONIMOS
# ==========================================================

def avaliar_homonimos(
    nome,
    pesos,
    threshold,
    df
):

    scores = score_ensemble(df, pesos)

    predicoes = (scores >= threshold).astype(int)

    fp = int(predicoes.sum())

    return {
        "Estrategia": nome,
        "Threshold": int(threshold),
        "Total_Homonimos": len(df),
        "Falsos_Positivos": fp,
        "Taxa_Falsos_Positivos": fp / len(df) * 100
    }


# ==========================================================
# EXPORTACAO
# ==========================================================

def exportar(df, arquivo):

    destino = RESULTS_DIR / arquivo

    df.to_csv(
        destino,
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Gerado: {destino.name}")


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    inicio_total = time.perf_counter()

    print("=" * 80)
    print("ENTITYMATCH LAB - ENSEMBLE BENCHMARK")
    print("=" * 80)

    validacao = carregar_dataset(
        "synthetic_validation.csv"
    )

    teste = carregar_dataset(
        "synthetic_test.csv"
    )

    homonimos = carregar_dataset(
        "homonyms_test.csv"
    )

    nomes_v = benchmark.validar_dataset(
        validacao, "Validacao", 300, 150
    )

    nomes_t = benchmark.validar_dataset(
        teste, "Teste", 700, 350
    )

    nomes_h = benchmark.validar_dataset(
        homonimos, "Homonimos", 50, 0,
        permitir_homonimos=True
    )

    benchmark.validar_independencia(
        nomes_v, nomes_t, nomes_h
    )

    print("\nCALCULANDO SCORES NORMALIZADOS")

    scores_v, _ = calcular_scores(
        validacao, "Normalized"
    )

    scores_t, _ = calcular_scores(
        teste, "Normalized"
    )

    scores_h, _ = calcular_scores(
        homonimos, "Normalized"
    )

    configuracoes = []

    # Calibracao das estrategias fixas

    for nome, pesos in ESTRATEGIAS.items():

        scores = score_ensemble(
            scores_v,
            pesos
        )

        metricas = calibrar(
            scores,
            scores_v["match_esperado"]
        )

        configuracoes.append({
            "nome": nome,
            "pesos": pesos,
            "metricas": metricas
        })

    # Otimizacao automatica dos pesos

    melhor, df_grid = otimizar_pesos(
        scores_v
    )

    configuracoes.append({
        "nome": "E04_Otimizado",
        "pesos": melhor["pesos"],
        "metricas": melhor["metricas"]
    })

    resultados_validacao = []
    resultados_teste = []
    resultados_cenarios = []
    resultados_homonimos = []

    # Avaliacao das configuracoes selecionadas

    for config in configuracoes:

        nome = config["nome"]
        pesos = config["pesos"]
        metricas = config["metricas"]

        threshold = metricas["Threshold"]

        resultados_validacao.append({
            "Estrategia": nome,
            "Pesos": formatar_pesos(pesos),
            **metricas
        })

        resultados_teste.append(
            avaliar_estrategia(
                nome,
                pesos,
                threshold,
                scores_t
            )
        )

        resultados_cenarios.extend(
            avaliar_cenarios(
                nome,
                pesos,
                threshold,
                scores_t
            )
        )

        resultados_homonimos.append(
            avaliar_homonimos(
                nome,
                pesos,
                threshold,
                scores_h
            )
        )

    df_validacao = pd.DataFrame(
        resultados_validacao
    )

    df_teste = pd.DataFrame(
        resultados_teste
    )

    df_cenarios = pd.DataFrame(
        resultados_cenarios
    )

    df_homonimos = pd.DataFrame(
        resultados_homonimos
    )

    df_teste = df_teste.sort_values(
        by=["F1_Score", "Precision", "Recall"],
        ascending=False
    )

    print("\nRANKING FINAL - ENSEMBLE\n")

    print(
        df_teste[
            [
                "Estrategia",
                "Threshold",
                "Accuracy",
                "Precision",
                "Recall",
                "F1_Score",
                "FP",
                "FN"
            ]
        ].round(2).to_string(index=False)
    )

    print("\nPESOS UTILIZADOS\n")

    print(
        df_teste[
            ["Estrategia", "Pesos"]
        ].to_string(index=False)
    )

    print("\nEXPORTACAO DOS RESULTADOS\n")

    exportar(
        df_grid,
        "ensemble_grid_search.csv"
    )

    exportar(
        df_validacao,
        "ensemble_validation.csv"
    )

    exportar(
        df_teste,
        "ensemble_test.csv"
    )

    exportar(
        df_cenarios,
        "ensemble_by_scenario.csv"
    )

    exportar(
        df_homonimos,
        "ensemble_homonyms.csv"
    )

    tempo_total = time.perf_counter() - inicio_total

    print("\n" + "=" * 80)
    print("ENSEMBLE BENCHMARK CONCLUIDO")
    print(f"Tempo total: {tempo_total:.4f} segundos")
    print("=" * 80)


if __name__ == "__main__":

    main()