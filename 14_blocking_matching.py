import psycopg
import unicodedata

from collections import defaultdict, Counter
from getpass import getpass
from time import perf_counter
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler
from psycopg.rows import dict_row


# ==========================================================
# CONFIGURACAO
# ==========================================================

HOST = "127.0.0.1"
PORT = 55433
DATABASE = "dataprev_lab"
USER = "lab_user"

PESO_TOKEN_SET = 0.40
PESO_JARO_WINKLER = 0.30
PESO_TOKEN_SORT = 0.30

THRESHOLD_PADRAO = 85.0
LIMITE_PADRAO = 5

STOPWORDS = {
    "de", "da", "do", "das", "dos", "e"
}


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


def extrair_tokens(nome):

    return {
        token
        for token in nome.split()
        if token not in STOPWORDS
    }


# ==========================================================
# ACESSO AO POSTGRESQL
# ==========================================================

def carregar_registros(senha):

    sql = """
        SELECT DISTINCT
            concurso,
            inscricao,
            nome_normalizado,
            cargo,
            uf,
            localidade
        FROM dataprev_lab.resultado_publicado
        ORDER BY inscricao
    """

    with psycopg.connect(
        host=HOST,
        port=PORT,
        dbname=DATABASE,
        user=USER,
        password=senha,
        row_factory=dict_row
    ) as conn:

        with conn.cursor() as cursor:

            cursor.execute(sql)

            registros = cursor.fetchall()

    for registro in registros:

        registro["nome_comparacao"] = normalizar(
            registro["nome_normalizado"]
        )

    return registros


# ==========================================================
# CONSTRUCAO DO INDICE INVERTIDO
# ==========================================================

def construir_indice(registros):

    indice = defaultdict(set)

    for posicao, registro in enumerate(registros):

        tokens = extrair_tokens(
            registro["nome_comparacao"]
        )

        for token in tokens:

            indice[token].add(posicao)

    return indice


# ==========================================================
# BLOCKING OR
# Pelo menos um token em comum
# ==========================================================

def blocking_or(nome, indice):

    tokens = extrair_tokens(nome)

    candidatos = set()

    for token in tokens:

        candidatos.update(
            indice.get(token, set())
        )

    return candidatos


# ==========================================================
# BLOCKING AND-2
# Pelo menos dois tokens em comum
# ==========================================================

def blocking_and2(nome, indice):

    tokens = extrair_tokens(nome)

    contagem = Counter()

    for token in tokens:

        for posicao in indice.get(token, set()):

            contagem[posicao] += 1

    # Permite pesquisas com apenas um token
    minimo_tokens = min(2, len(tokens))

    return {
        posicao
        for posicao, quantidade in contagem.items()
        if quantidade >= minimo_tokens
    }


# ==========================================================
# ENSEMBLE MATCHING
# ==========================================================

def calcular_scores(nome_a, nome_b):

    token_set = fuzz.token_set_ratio(
        nome_a,
        nome_b
    )

    jaro_winkler = JaroWinkler.similarity(
        nome_a,
        nome_b,
        prefix_weight=0.1
    ) * 100

    token_sort = fuzz.token_sort_ratio(
        nome_a,
        nome_b
    )

    score_final = (
        token_set * PESO_TOKEN_SET
        + jaro_winkler * PESO_JARO_WINKLER
        + token_sort * PESO_TOKEN_SORT
    )

    return {
        "token_set": token_set,
        "jaro_winkler": jaro_winkler,
        "token_sort": token_sort,
        "score_final": score_final
    }


# ==========================================================
# AVALIACAO DOS CANDIDATOS
# ==========================================================

def avaliar_candidatos(
    nome,
    registros,
    candidatos,
    threshold
):

    resultados = []

    for posicao in candidatos:

        registro = registros[posicao]

        scores = calcular_scores(
            nome,
            registro["nome_comparacao"]
        )

        if scores["score_final"] >= threshold:

            resultados.append({
                **registro,
                **scores
            })

    resultados.sort(
        key=lambda r: (
            -r["score_final"],
            r["inscricao"]
        )
    )

    return resultados


# ==========================================================
# EXECUCAO DE UMA ESTRATEGIA
# ==========================================================

def executar_estrategia(
    estrategia,
    nome,
    registros,
    indice,
    threshold
):

    inicio = perf_counter()

    if estrategia == "EXAUSTIVA":

        candidatos = range(len(registros))

    elif estrategia == "BLOCKING OR":

        candidatos = blocking_or(nome, indice)

    elif estrategia == "BLOCKING AND-2":

        candidatos = blocking_and2(nome, indice)

    else:

        raise ValueError("Estrategia invalida.")

    tempo_blocking = perf_counter() - inicio

    inicio_matching = perf_counter()

    resultados = avaliar_candidatos(
        nome,
        registros,
        candidatos,
        threshold
    )

    tempo_matching = (
        perf_counter() - inicio_matching
    )

    tempo_total = perf_counter() - inicio

    total_registros = len(registros)

    total_candidatos = len(candidatos)

    reducao = (
        1 - total_candidatos / total_registros
    ) * 100 if total_registros else 0

    return {
        "estrategia": estrategia,
        "registros": total_registros,
        "candidatos": total_candidatos,
        "comparacoes": total_candidatos * 3,
        "reducao": reducao,
        "tempo_blocking": tempo_blocking,
        "tempo_matching": tempo_matching,
        "tempo_total": tempo_total,
        "resultados": resultados
    }


# ==========================================================
# COMPARACAO COM O BASELINE
# ==========================================================

def comparar_baseline(baseline, estrategia):

    ids_baseline = {
        (r["concurso"], r["inscricao"])
        for r in baseline["resultados"]
    }

    ids_estrategia = {
        (r["concurso"], r["inscricao"])
        for r in estrategia["resultados"]
    }

    recuperados = (
        ids_baseline & ids_estrategia
    )

    perdidos = (
        ids_baseline - ids_estrategia
    )

    if ids_baseline:

        recall = (
            len(recuperados) / len(ids_baseline)
        ) * 100

    else:

        recall = None

    return {
        "recuperados": len(recuperados),
        "perdidos": len(perdidos),
        "ids_perdidos": sorted(perdidos),
        "recall": recall
    }


# ==========================================================
# EXIBICAO DAS METRICAS
# ==========================================================

def exibir_metricas(resultado, baseline):

    comparacao = comparar_baseline(
        baseline,
        resultado
    )

    print("\n" + "-" * 70)

    print(resultado["estrategia"])

    print("-" * 70)

    print(
        f"Registros disponiveis: "
        f"{resultado['registros']}"
    )

    print(
        f"Candidatos avaliados:  "
        f"{resultado['candidatos']}"
    )

    print(
        f"Comparacoes:          "
        f"{resultado['comparacoes']}"
    )

    print(
        f"Reducao:              "
        f"{resultado['reducao']:.2f}%"
    )

    print(
        f"Resultados aprovados: "
        f"{len(resultado['resultados'])}"
    )

    print(
        f"Tempo blocking:       "
        f"{resultado['tempo_blocking'] * 1000:.4f} ms"
    )

    print(
        f"Tempo matching:       "
        f"{resultado['tempo_matching'] * 1000:.4f} ms"
    )

    print(
        f"Tempo total:          "
        f"{resultado['tempo_total'] * 1000:.4f} ms"
    )

    print(
        f"Resultados recuperados: "
        f"{comparacao['recuperados']}"
    )

    print(
        f"Resultados perdidos:    "
        f"{comparacao['perdidos']}"
    )

    if comparacao["recall"] is None:

        print("Recall do baseline:     N/A")

    else:

        print(
            f"Recall do baseline:     "
            f"{comparacao['recall']:.2f}%"
        )

    if comparacao["ids_perdidos"]:

        print(
            "Inscricoes perdidas:",
            comparacao["ids_perdidos"]
        )


# ==========================================================
# EXIBICAO DOS RESULTADOS
# ==========================================================

def exibir_resultados(resultado, limite):

    print("\n" + "=" * 70)

    print(
        f"TOP {limite} - "
        f"{resultado['estrategia']}"
    )

    print("=" * 70)

    if not resultado["resultados"]:

        print("Nenhum resultado encontrado.")

        return

    for posicao, registro in enumerate(
        resultado["resultados"][:limite],
        1
    ):

        print("-" * 70)

        print(f"Posicao:   {posicao}")

        print(
            f"Inscricao: {registro['inscricao']}"
        )

        print(
            f"Nome:      {registro['nome_normalizado']}"
        )

        print(
            f"UF:        {registro['uf']}"
        )

        print(
            f"Score:     {registro['score_final']:.2f}%"
        )


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    print("=" * 70)

    print("ENTITYMATCH LAB - BLOCKING MATCHING")

    print("=" * 70)

    senha = getpass("Senha do PostgreSQL: ")

    inicio = perf_counter()

    registros = carregar_registros(senha)

    tempo_carga = perf_counter() - inicio

    inicio = perf_counter()

    indice = construir_indice(registros)

    tempo_indice = perf_counter() - inicio

    print(f"\nRegistros carregados: {len(registros)}")

    print(
        f"Tempo de carga:       "
        f"{tempo_carga * 1000:.4f} ms"
    )

    print(f"Tokens distintos:     {len(indice)}")

    print(
        f"Entradas no indice:   "
        f"{sum(len(ids) for ids in indice.values())}"
    )

    print(
        f"Tempo de indexacao:   "
        f"{tempo_indice * 1000:.4f} ms"
    )

    print("\nESTRATEGIAS DISPONIVEIS")

    print("1. Busca exaustiva")

    print("2. Blocking OR")

    print("3. Blocking AND-2")

    while True:

        print("\n" + "=" * 70)

        nome = input(
            "Informe o nome para pesquisa (ENTER para sair): "
        ).strip()

        if not nome:

            break

        nome = normalizar(nome)

        try:

            threshold = float(
                input(f"Threshold [{THRESHOLD_PADRAO:g}]: ")
                or str(THRESHOLD_PADRAO)
            )

            limite = int(
                input(f"Quantidade de resultados [{LIMITE_PADRAO}]: ")
                or str(LIMITE_PADRAO)
            )

            if not 0 <= threshold <= 100 or limite < 1:

                raise ValueError

        except ValueError:

            print("Parametros invalidos.")

            continue

        print(
            f"\nTokens pesquisados: "
            f"{sorted(extrair_tokens(nome))}"
        )

        baseline = executar_estrategia(
            "EXAUSTIVA",
            nome,
            registros,
            indice,
            threshold
        )

        resultado_or = executar_estrategia(
            "BLOCKING OR",
            nome,
            registros,
            indice,
            threshold
        )

        resultado_and2 = executar_estrategia(
            "BLOCKING AND-2",
            nome,
            registros,
            indice,
            threshold
        )

        for resultado in (
            baseline,
            resultado_or,
            resultado_and2
        ):

            exibir_metricas(
                resultado,
                baseline
            )

        for resultado in (
            baseline,
            resultado_or,
            resultado_and2
        ):

            exibir_resultados(
                resultado,
                limite
            )

    print("\nPesquisa encerrada.")


if __name__ == "__main__":

    main()