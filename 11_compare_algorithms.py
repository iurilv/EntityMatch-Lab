import argparse
import pandas as pd
import jellyfish

from pathlib import Path

from rapidfuzz import fuzz
from rapidfuzz.distance import (
    Levenshtein,
    DamerauLevenshtein,
    Jaro,
    JaroWinkler
)

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from sklearn.metrics import (
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)


BASE_DIR = Path(__file__).parent


# ==========================================================
# ALGORITMOS
# ==========================================================

def jaccard(a, b):

    conjunto_a = set(a.split())
    conjunto_b = set(b.split())

    intersecao = conjunto_a & conjunto_b
    uniao = conjunto_a | conjunto_b

    return len(intersecao) / len(uniao) * 100 if uniao else 100.0


def soundex(a, b):

    codigo_a = sorted(
        jellyfish.soundex(token)
        for token in a.split()
    )

    codigo_b = sorted(
        jellyfish.soundex(token)
        for token in b.split()
    )

    return int(codigo_a == codigo_b)


def cosine(a, b):

    vectorizer = CountVectorizer(
        analyzer="char",
        ngram_range=(2, 3)
    )

    vetores = vectorizer.fit_transform([a, b])

    return cosine_similarity(
        vetores[0],
        vetores[1]
    )[0][0] * 100


def comparar(a, b):

    return {
        "Levenshtein":
            Levenshtein.normalized_similarity(a, b) * 100,

        "Damerau_Levenshtein":
            DamerauLevenshtein.normalized_similarity(a, b) * 100,

        "Jaro":
            Jaro.similarity(a, b) * 100,

        "Jaro_Winkler":
            JaroWinkler.similarity(a, b, prefix_weight=0.1) * 100,

        "Jaccard":
            jaccard(a, b),

        "Token_Sort":
            fuzz.token_sort_ratio(a, b),

        "Token_Set":
            fuzz.token_set_ratio(a, b),

        "Soundex":
            soundex(a, b),

        "Cosine":
            cosine(a, b),

        "WRatio":
            fuzz.WRatio(a, b)
    }


# ==========================================================
# METRICAS DE CLASSIFICACAO
# ==========================================================

def avaliar(y_real, y_predito):

    tn, fp, fn, tp = confusion_matrix(
        y_real,
        y_predito,
        labels=[0, 1]
    ).ravel()

    return {
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,

        "Accuracy":
            accuracy_score(y_real, y_predito) * 100,

        "Precision":
            precision_score(
                y_real, y_predito, zero_division=0
            ) * 100,

        "Recall":
            recall_score(
                y_real, y_predito, zero_division=0
            ) * 100,

        "F1_Score":
            f1_score(
                y_real, y_predito, zero_division=0
            ) * 100
    }


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main(threshold):

    arquivo = BASE_DIR / "casos_teste.csv"

    df = pd.read_csv(
        arquivo,
        sep=";",
        encoding="utf-8"
    )

    resultados = []

    for _, registro in df.iterrows():

        scores = comparar(
            registro["nome_a"],
            registro["nome_b"]
        )

        resultados.append({
            **registro.to_dict(),
            **scores
        })

    df_resultados = pd.DataFrame(resultados)

    algoritmos = list(scores.keys())

    print("\n" + "=" * 100)
    print("ENTITYMATCH LAB - COMPARADOR DE ALGORITMOS")
    print("=" * 100)

    print(f"\nTotal de casos: {len(df_resultados)}")
    print(f"Threshold:      {threshold:.2f}%")
    print(f"Algoritmos:     {len(algoritmos)}")

    # MATRIZ DE SIMILARIDADE

    print("\nMATRIZ DE SIMILARIDADE\n")

    print(
        df_resultados[
            ["id", "match_esperado"] + algoritmos
        ].round(2).to_string(index=False)
    )

    # AVALIACAO DOS ALGORITMOS

    ranking = []

    y_real = df_resultados["match_esperado"]

    for algoritmo in algoritmos:

        if algoritmo == "Soundex":

            y_predito = df_resultados[algoritmo].astype(int)

        else:

            y_predito = (
                df_resultados[algoritmo] >= threshold
            ).astype(int)

        metricas = avaliar(y_real, y_predito)

        ranking.append({
            "Algoritmo": algoritmo,
            **metricas
        })

    df_ranking = pd.DataFrame(ranking)

    df_ranking = df_ranking.sort_values(
        by=["F1_Score", "Precision", "Recall"],
        ascending=False
    ).reset_index(drop=True)

    print("\nRANKING DOS ALGORITMOS\n")

    print(
        df_ranking.round(2).to_string(index=False)
    )

    # EXPORTACAO

    arquivo_scores = BASE_DIR / "resultado_comparativo.csv"

    arquivo_ranking = BASE_DIR / "ranking_algoritmos.csv"

    df_resultados.to_csv(
        arquivo_scores,
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    df_ranking.to_csv(
        arquivo_ranking,
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nARQUIVOS GERADOS")

    print(arquivo_scores)
    print(arquivo_ranking)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="EntityMatch Lab - Comparador de algoritmos"
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=80.0,
        help="Threshold de similaridade entre 0 e 100"
    )

    args = parser.parse_args()

    if not 0 <= args.threshold <= 100:
        parser.error("O threshold deve estar entre 0 e 100.")

    main(args.threshold)