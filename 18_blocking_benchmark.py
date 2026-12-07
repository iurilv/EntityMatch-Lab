import importlib.util
import time

from pathlib import Path

import pandas as pd

from faker import Faker
from rapidfuzz import fuzz


# ==========================================================
# CONFIGURACOES
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent
DATASETS_DIR = BASE_DIR / "datasets"
RESULTS_DIR = BASE_DIR / "results"

TOTAL_REGISTROS = 10000
THRESHOLD = 87
SEED = 42

RESULTS_DIR.mkdir(exist_ok=True)


# ==========================================================
# IMPORTACAO DO BLOCKING ORIGINAL
# ==========================================================

spec = importlib.util.spec_from_file_location(
    "blocking_original",
    BASE_DIR / "14_blocking_matching.py"
)

blocking = importlib.util.module_from_spec(spec)
spec.loader.exec_module(blocking)

normalizar = blocking.normalizar
construir_indice = blocking.construir_indice
blocking_or = blocking.blocking_or
blocking_and2 = blocking.blocking_and2


# ==========================================================
# GERACAO DA BASE SINTETICA
# ==========================================================

def gerar_base():

    fake = Faker("pt_BR")
    fake.seed_instance(SEED)

    teste = pd.read_csv(
        DATASETS_DIR / "synthetic_test.csv",
        sep=";",
        encoding="utf-8-sig"
    )

    positivos = teste[
        teste["match_esperado"] == 1
    ]

    registros = []
    consultas = []
    nomes_utilizados = set()

    for registro in positivos.to_dict("records"):

        nome = normalizar(registro["nome_a"])

        posicao = len(registros)

        registros.append({
            "id": posicao,
            "nome_comparacao": nome
        })

        consultas.append({
            "id_consulta": registro["id"],
            "id_esperado": posicao,
            "nome_consulta": normalizar(
                registro["nome_b"]
            ),
            "cenario": registro["cenario"]
        })

        nomes_utilizados.add(nome)

    while len(registros) < TOTAL_REGISTROS:

        nome = normalizar(
            f"{fake.first_name()} "
            f"{fake.last_name()} "
            f"{fake.last_name()}"
        )

        if nome in nomes_utilizados:
            continue

        registros.append({
            "id": len(registros),
            "nome_comparacao": nome
        })

        nomes_utilizados.add(nome)

    return registros, consultas


# ==========================================================
# SELECAO DOS CANDIDATOS
# ==========================================================

def selecionar_candidatos(
    estrategia,
    nome,
    registros,
    indice
):

    if estrategia == "Exhaustive":

        return range(len(registros))

    if estrategia == "Blocking_OR":

        return blocking_or(nome, indice)

    if estrategia == "Blocking_AND2":

        return blocking_and2(nome, indice)

    raise ValueError("Estrategia invalida.")


# ==========================================================
# EXECUCAO DA BUSCA
# ==========================================================

def executar_busca(
    estrategia,
    consulta,
    registros,
    indice
):

    nome = consulta["nome_consulta"]

    inicio_total = time.perf_counter()

    candidatos = selecionar_candidatos(
        estrategia,
        nome,
        registros,
        indice
    )

    tempo_blocking = (
        time.perf_counter() - inicio_total
    )

    inicio_matching = time.perf_counter()

    encontrados = set()

    for posicao in candidatos:

        registro = registros[posicao]

        score = fuzz.token_set_ratio(
            nome,
            registro["nome_comparacao"]
        )

        if score >= THRESHOLD:

            encontrados.add(registro["id"])

    tempo_matching = (
        time.perf_counter() - inicio_matching
    )

    tempo_total = (
        time.perf_counter() - inicio_total
    )

    return {
        "candidatos": len(candidatos),
        "comparacoes": len(candidatos),
        "encontrados": encontrados,
        "esperado_encontrado": int(
            consulta["id_esperado"] in encontrados
        ),
        "tempo_blocking": tempo_blocking,
        "tempo_matching": tempo_matching,
        "tempo_total": tempo_total
    }


# ==========================================================
# BENCHMARK
# ==========================================================

def executar_benchmark(
    registros,
    consultas,
    indice
):

    resultados = []

    estrategias = [
        "Exhaustive",
        "Blocking_OR",
        "Blocking_AND2"
    ]

    total_registros = len(registros)

    for numero, consulta in enumerate(
        consultas, start=1
    ):

        baseline = executar_busca(
            "Exhaustive",
            consulta,
            registros,
            indice
        )

        ids_baseline = baseline["encontrados"]

        for estrategia in estrategias:

            if estrategia == "Exhaustive":

                resultado = baseline

            else:

                resultado = executar_busca(
                    estrategia,
                    consulta,
                    registros,
                    indice
                )

            encontrados = resultado["encontrados"]

            recuperados = len(
                ids_baseline & encontrados
            )

            perdidos = len(
                ids_baseline - encontrados
            )

            recall_baseline = (
                recuperados / len(ids_baseline) * 100
                if ids_baseline
                else None
            )

            resultados.append({
                "ID_Consulta": consulta["id_consulta"],
                "Cenario": consulta["cenario"],
                "Estrategia": estrategia,
                "Threshold": THRESHOLD,
                "Total_Registros": total_registros,
                "Candidatos": resultado["candidatos"],
                "Comparacoes": resultado["comparacoes"],
                "Reducao_Percentual": (
                    1 - resultado["candidatos"]
                    / total_registros
                ) * 100,
                "Resultados_Baseline": len(ids_baseline),
                "Resultados_Encontrados": len(encontrados),
                "Resultados_Recuperados": recuperados,
                "Resultados_Perdidos": perdidos,
                "Recall_Baseline": recall_baseline,
                "Esperado_Encontrado":
                    resultado["esperado_encontrado"],
                "Tempo_Blocking":
                    resultado["tempo_blocking"],
                "Tempo_Matching":
                    resultado["tempo_matching"],
                "Tempo_Total":
                    resultado["tempo_total"]
            })

        if numero % 50 == 0:

            print(
                f"Consultas processadas: "
                f"{numero}/{len(consultas)}"
            )

    return pd.DataFrame(resultados)


# ==========================================================
# CONSOLIDACAO DAS METRICAS
# ==========================================================

def consolidar(df):

    resultados = []

    baseline = df[
        df["Estrategia"] == "Exhaustive"
    ]

    tempo_baseline = baseline["Tempo_Total"].sum()

    comparacoes_baseline = (
        baseline["Comparacoes"].sum()
    )

    for estrategia, grupo in df.groupby("Estrategia"):

        comparacoes = grupo["Comparacoes"].sum()

        tempo = grupo["Tempo_Total"].sum()

        total_resultados = (
            grupo["Resultados_Baseline"].sum()
        )

        recuperados = (
            grupo["Resultados_Recuperados"].sum()
        )

        resultados.append({
            "Estrategia": estrategia,
            "Consultas": len(grupo),
            "Comparacoes": comparacoes,
            "Comparacoes_Evitadas":
                comparacoes_baseline - comparacoes,
            "Reducao_Percentual": (
                1 - comparacoes / comparacoes_baseline
            ) * 100,
            "Recall_Baseline": (
                recuperados / total_resultados * 100
                if total_resultados
                else None
            ),
            "Recall_Esperado":
                grupo["Esperado_Encontrado"].mean() * 100,
            "Tempo_Total_Segundos": tempo,
            "Tempo_Medio_ms":
                grupo["Tempo_Total"].mean() * 1000,
            "Speedup":
                tempo_baseline / tempo if tempo else None
        })

    return pd.DataFrame(resultados)


# ==========================================================
# EXPORTACAO
# ==========================================================

def exportar(df, arquivo):

    df.to_csv(
        RESULTS_DIR / arquivo,
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Gerado: {arquivo}")


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    inicio_total = time.perf_counter()

    print("=" * 80)
    print("ENTITYMATCH LAB - BLOCKING BENCHMARK")
    print("=" * 80)

    print("\nGerando base sintetica...")

    registros, consultas = gerar_base()

    print(f"Registros: {len(registros)}")
    print(f"Consultas: {len(consultas)}")
    print(f"Threshold: {THRESHOLD}")

    inicio = time.perf_counter()

    indice = construir_indice(registros)

    tempo_indice = time.perf_counter() - inicio

    total_entradas = sum(
        len(ids) for ids in indice.values()
    )

    print("\nINDICE INVERTIDO")

    print(f"Tokens distintos: {len(indice)}")
    print(f"Entradas no indice: {total_entradas}")
    print(f"Tempo de indexacao: {tempo_indice:.6f} s")

    print("\nEXECUTANDO BENCHMARK\n")

    detalhes = executar_benchmark(
        registros,
        consultas,
        indice
    )

    resumo = consolidar(detalhes)

    cenarios = (
        detalhes.groupby(
            ["Estrategia", "Cenario"]
        )
        .agg(
            Consultas=("ID_Consulta", "count"),
            Comparacoes=("Comparacoes", "sum"),
            Reducao_Media=("Reducao_Percentual", "mean"),
            Recall_Esperado=("Esperado_Encontrado", "mean"),
            Tempo_Total=("Tempo_Total", "sum")
        )
        .reset_index()
    )

    cenarios["Recall_Esperado"] *= 100

    indexacao = pd.DataFrame([{
        "Total_Registros": len(registros),
        "Tokens_Distintos": len(indice),
        "Entradas_Indice": total_entradas,
        "Tempo_Indexacao_Segundos": tempo_indice
    }])

    print("\nRESULTADOS CONSOLIDADOS\n")

    print(
        resumo.round(4).to_string(index=False)
    )

    print("\nEXPORTACAO DOS RESULTADOS\n")

    exportar(
        detalhes,
        "blocking_details.csv"
    )

    exportar(
        resumo,
        "blocking_summary.csv"
    )

    exportar(
        cenarios,
        "blocking_by_scenario.csv"
    )

    exportar(
        indexacao,
        "blocking_index.csv"
    )

    tempo_total = time.perf_counter() - inicio_total

    print("\n" + "=" * 80)
    print("BLOCKING BENCHMARK CONCLUIDO")
    print(f"Tempo total: {tempo_total:.4f} segundos")
    print("=" * 80)


if __name__ == "__main__":

    main()