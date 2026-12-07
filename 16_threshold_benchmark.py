import importlib.util
import time
import unicodedata

from pathlib import Path

import pandas as pd


# ==========================================================
# CONFIGURACOES
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent

DATASETS_DIR = BASE_DIR / "datasets"
RESULTS_DIR = BASE_DIR / "results"

RESULTS_DIR.mkdir(exist_ok=True)

THRESHOLDS = range(0, 101)

MODALIDADES = ["Raw", "Normalized"]


# ==========================================================
# IMPORTACAO DO COMPARADOR ORIGINAL
# ==========================================================

spec = importlib.util.spec_from_file_location(
    "comparador_original",
    BASE_DIR / "11_compare_algorithms.py"
)

comparador = importlib.util.module_from_spec(spec)

spec.loader.exec_module(comparador)

comparar = comparador.comparar
avaliar = comparador.avaliar


ALGORITMOS = [
    "Levenshtein",
    "Damerau_Levenshtein",
    "Jaro",
    "Jaro_Winkler",
    "Jaccard",
    "Token_Sort",
    "Token_Set",
    "Soundex",
    "Cosine",
    "WRatio"
]


# ==========================================================
# NORMALIZACAO
# ==========================================================

def normalizar(nome):

    nome = unicodedata.normalize("NFKD", nome)

    nome = "".join(
        c for c in nome
        if not unicodedata.combining(c)
    )

    return " ".join(nome.lower().split())


# ==========================================================
# CARREGAMENTO DOS DATASETS
# ==========================================================

def carregar_dataset(arquivo):

    return pd.read_csv(
        DATASETS_DIR / arquivo,
        sep=";",
        encoding="utf-8-sig"
    )


# ==========================================================
# VALIDACAO DOS DATASETS
# ==========================================================

def validar_dataset(df, nome, total_esperado,
                    positivos_esperados,
                    permitir_homonimos=False):

    print(f"\nValidando dataset: {nome}")

    colunas = {
        "id",
        "nome_a",
        "nome_b",
        "cenario",
        "match_esperado"
    }

    if not colunas.issubset(df.columns):

        raise ValueError(
            f"{nome}: colunas obrigatorias ausentes."
        )

    if len(df) != total_esperado:

        raise ValueError(
            f"{nome}: quantidade incorreta de registros."
        )

    if df.isna().any().any():

        raise ValueError(
            f"{nome}: valores nulos encontrados."
        )

    if not df["match_esperado"].isin([0, 1]).all():

        raise ValueError(
            f"{nome}: rotulos invalidos."
        )

    if df["id"].duplicated().any():

        raise ValueError(
            f"{nome}: IDs duplicados."
        )

    if df["match_esperado"].sum() != positivos_esperados:

        raise ValueError(
            f"{nome}: balanceamento incorreto."
        )

    nomes_a = df["nome_a"].map(normalizar)
    nomes_b = df["nome_b"].map(normalizar)

    if nomes_a.eq("").any() or nomes_b.eq("").any():

        raise ValueError(
            f"{nome}: nomes vazios."
        )

    pares = pd.Series(
        [
            tuple(sorted([a, b]))
            for a, b in zip(nomes_a, nomes_b)
        ],
        index=df.index
    )

    duplicados = pares.duplicated().sum()

    contraditorios = (
        df.assign(par=pares)
        .groupby("par")["match_esperado"]
        .nunique()
        .gt(1)
        .sum()
    )

    negativos_identicos = (
        (df["match_esperado"] == 0)
        & (nomes_a == nomes_b)
    ).sum()

    print(f"Registros: {len(df)}")
    print(f"Pares duplicados: {duplicados}")
    print(f"Rotulos contraditorios: {contraditorios}")
    print(f"Negativos identicos: {negativos_identicos}")

    if duplicados or contraditorios:

        raise ValueError(
            f"{nome}: inconsistencias nos pares."
        )

    if negativos_identicos and not permitir_homonimos:

        raise ValueError(
            f"{nome}: negativos identicos inesperados."
        )

    if permitir_homonimos:

        if negativos_identicos != len(df):

            raise ValueError(
                f"{nome}: homonimos invalidos."
            )

    print("Dataset validado.")

    return set(nomes_a) | set(nomes_b)


def validar_independencia(nomes_v, nomes_t, nomes_h):

    vt = nomes_v & nomes_t
    vh = nomes_v & nomes_h
    th = nomes_t & nomes_h

    print("\nINDEPENDENCIA DOS DATASETS")

    print(f"Validacao x Teste: {len(vt)}")
    print(f"Validacao x Homonimos: {len(vh)}")
    print(f"Teste x Homonimos: {len(th)}")

    if vt or vh or th:

        print("Exemplos:", sorted(vt | vh | th)[:10])

        raise ValueError(
            "Sobreposicao de nomes entre datasets."
        )


# ==========================================================
# CALCULO DOS SCORES
# ==========================================================

def calcular_scores(df, modalidade):

    resultados = []

    inicio = time.perf_counter()

    for registro in df.to_dict("records"):

        a = registro["nome_a"]
        b = registro["nome_b"]

        if modalidade == "Normalized":

            a = normalizar(a)
            b = normalizar(b)

        scores = comparar(a, b)

        resultados.append({
            **registro,
            **scores
        })

    tempo = time.perf_counter() - inicio

    print(
        f"{modalidade}: "
        f"{len(df)} pares processados "
        f"em {tempo:.4f} segundos."
    )

    return pd.DataFrame(resultados), tempo


# ==========================================================
# CLASSIFICACAO
# ==========================================================

def classificar(scores, algoritmo, threshold):

    if algoritmo == "Soundex":

        return scores.astype(int)

    return (scores >= threshold).astype(int)


# ==========================================================
# CALIBRACAO DOS THRESHOLDS
# ==========================================================

def calibrar_thresholds(df, modalidade):

    resultados = []

    y_real = df["match_esperado"]

    for algoritmo in ALGORITMOS:

        print(f"Calibrando: {algoritmo}")

        thresholds = (
            [1]
            if algoritmo == "Soundex"
            else THRESHOLDS
        )

        for threshold in thresholds:

            y_predito = classificar(
                df[algoritmo],
                algoritmo,
                threshold
            )

            metricas = avaliar(
                y_real,
                y_predito
            )

            resultados.append({
                "Modalidade": modalidade,
                "Algoritmo": algoritmo,
                "Threshold": threshold,
                **metricas
            })

    return pd.DataFrame(resultados)


# ==========================================================
# SELECAO DOS MELHORES THRESHOLDS
# ==========================================================

def selecionar_melhores(df):

    ranking = df.sort_values(
        by=[
            "F1_Score",
            "Precision",
            "Recall",
            "Threshold"
        ],
        ascending=False
    )

    return (
        ranking
        .drop_duplicates(
            subset=["Modalidade", "Algoritmo"]
        )
        .reset_index(drop=True)
    )


# ==========================================================
# AVALIACAO NO DATASET DE TESTE
# ==========================================================

def avaliar_teste(df, melhores):

    resultados = []

    for registro in melhores.to_dict("records"):

        algoritmo = registro["Algoritmo"]
        threshold = registro["Threshold"]
        modalidade = registro["Modalidade"]

        y_predito = classificar(
            df[algoritmo],
            algoritmo,
            threshold
        )

        metricas = avaliar(
            df["match_esperado"],
            y_predito
        )

        resultados.append({
            "Modalidade": modalidade,
            "Algoritmo": algoritmo,
            "Threshold": threshold,
            "Total_Pares": len(df),
            **metricas
        })

    return pd.DataFrame(resultados)


# ==========================================================
# AVALIACAO POR CENARIO
# ==========================================================

def avaliar_cenarios(df, melhores):

    resultados = []

    for registro in melhores.to_dict("records"):

        algoritmo = registro["Algoritmo"]
        threshold = registro["Threshold"]
        modalidade = registro["Modalidade"]

        for cenario, grupo in df.groupby("cenario"):

            y_predito = classificar(
                grupo[algoritmo],
                algoritmo,
                threshold
            )

            metricas = avaliar(
                grupo["match_esperado"],
                y_predito
            )

            resultados.append({
                "Modalidade": modalidade,
                "Algoritmo": algoritmo,
                "Threshold": threshold,
                "Cenario": cenario,
                "Total_Pares": len(grupo),
                "Positivos": int(
                    grupo["match_esperado"].sum()
                ),
                "Negativos": int(
                    (grupo["match_esperado"] == 0).sum()
                ),
                "Score_Medio": grupo[algoritmo].mean(),
                **metricas
            })

    return pd.DataFrame(resultados)


# ==========================================================
# AVALIACAO DOS HOMONIMOS
# ==========================================================

def avaliar_homonimos(df, melhores):

    resultados = []

    for registro in melhores.to_dict("records"):

        algoritmo = registro["Algoritmo"]
        threshold = registro["Threshold"]
        modalidade = registro["Modalidade"]

        y_predito = classificar(
            df[algoritmo],
            algoritmo,
            threshold
        )

        falsos_positivos = int(y_predito.sum())

        resultados.append({
            "Modalidade": modalidade,
            "Algoritmo": algoritmo,
            "Threshold": threshold,
            "Total_Homonimos": len(df),
            "Falsos_Positivos": falsos_positivos,
            "Taxa_Falsos_Positivos":
                falsos_positivos / len(df) * 100,
            "Score_Medio": df[algoritmo].mean()
        })

    return pd.DataFrame(resultados)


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
    print("ENTITYMATCH LAB - THRESHOLD BENCHMARK")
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

    nomes_v = validar_dataset(
        validacao, "Validacao", 300, 150
    )

    nomes_t = validar_dataset(
        teste, "Teste", 700, 350
    )

    nomes_h = validar_dataset(
        homonimos, "Homonimos", 50, 0,
        permitir_homonimos=True
    )

    validar_independencia(
        nomes_v, nomes_t, nomes_h
    )

    resultados_validacao = []
    resultados_melhores = []
    resultados_teste = []
    resultados_cenarios = []
    resultados_homonimos = []
    resultados_tempos = []

    for modalidade in MODALIDADES:

        print("\n" + "=" * 80)
        print(f"MODALIDADE: {modalidade}")
        print("=" * 80)

        scores_v, tempo_v = calcular_scores(
            validacao, modalidade
        )

        calibracao = calibrar_thresholds(
            scores_v, modalidade
        )

        melhores = selecionar_melhores(
            calibracao
        )

        scores_t, tempo_t = calcular_scores(
            teste, modalidade
        )

        scores_h, tempo_h = calcular_scores(
            homonimos, modalidade
        )

        resultados_validacao.append(calibracao)
        resultados_melhores.append(melhores)

        resultados_teste.append(
            avaliar_teste(scores_t, melhores)
        )

        resultados_cenarios.append(
            avaliar_cenarios(scores_t, melhores)
        )

        resultados_homonimos.append(
            avaliar_homonimos(scores_h, melhores)
        )

        for dataset, total, tempo in [
            ("Validacao", len(validacao), tempo_v),
            ("Teste", len(teste), tempo_t),
            ("Homonimos", len(homonimos), tempo_h)
        ]:

            resultados_tempos.append({
                "Modalidade": modalidade,
                "Dataset": dataset,
                "Total_Pares": total,
                "Algoritmos": len(ALGORITMOS),
                "Tempo_Segundos": tempo,
                "Pares_Por_Segundo": total / tempo
            })

    df_validacao = pd.concat(
        resultados_validacao,
        ignore_index=True
    )

    df_melhores = pd.concat(
        resultados_melhores,
        ignore_index=True
    )

    df_teste = pd.concat(
        resultados_teste,
        ignore_index=True
    )

    df_cenarios = pd.concat(
        resultados_cenarios,
        ignore_index=True
    )

    df_homonimos = pd.concat(
        resultados_homonimos,
        ignore_index=True
    )

    df_tempos = pd.DataFrame(
        resultados_tempos
    )

    df_teste = df_teste.sort_values(
        by=[
            "Modalidade",
            "F1_Score",
            "Precision",
            "Recall"
        ],
        ascending=[True, False, False, False]
    )

    print("\nRANKING FINAL - DATASET DE TESTE\n")

    print(
        df_teste[
            [
                "Modalidade",
                "Algoritmo",
                "Threshold",
                "Accuracy",
                "Precision",
                "Recall",
                "F1_Score"
            ]
        ].round(2).to_string(index=False)
    )

    print("\nEXPORTACAO DOS RESULTADOS\n")

    exportar(
        df_validacao,
        "threshold_validation.csv"
    )

    exportar(
        df_melhores,
        "best_thresholds.csv"
    )

    exportar(
        df_teste,
        "benchmark_test.csv"
    )

    exportar(
        df_cenarios,
        "benchmark_by_scenario.csv"
    )

    exportar(
        df_homonimos,
        "benchmark_homonyms.csv"
    )

    exportar(
        df_tempos,
        "benchmark_execution_times.csv"
    )

    tempo_total = time.perf_counter() - inicio_total

    print("\n" + "=" * 80)
    print("BENCHMARK CONCLUIDO")
    print(f"Tempo total: {tempo_total:.4f} segundos")
    print("=" * 80)


if __name__ == "__main__":

    main()