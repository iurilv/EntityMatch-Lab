import psycopg
import unicodedata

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

THRESHOLD_PADRAO = 80.0
LIMITE_PADRAO = 5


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
# ENSEMBLE DE ALGORITMOS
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
# PESQUISA
# ==========================================================

def pesquisar(nome, registros, threshold, limite):

    nome_pesquisa = normalizar(nome)

    resultados = []

    for registro in registros:

        scores = calcular_scores(
            nome_pesquisa,
            registro["nome_comparacao"]
        )

        if scores["score_final"] >= threshold:

            resultados.append({
                **registro,
                **scores
            })

    resultados.sort(
        key=lambda r: r["score_final"],
        reverse=True
    )

    total_candidatos = len(resultados)

    return resultados[:limite], total_candidatos


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    print("=" * 70)
    print("ENTITYMATCH LAB - ENSEMBLE MATCHING")
    print("=" * 70)

    senha = getpass("Senha do PostgreSQL: ")

    inicio = perf_counter()

    registros = carregar_registros(senha)

    tempo_carga = perf_counter() - inicio

    print(f"\nRegistros carregados: {len(registros)}")
    print(f"Tempo de carga:       {tempo_carga:.4f} segundos")

    print("\nPESOS DO ENSEMBLE")

    print(f"Token Set Ratio:  {PESO_TOKEN_SET:.0%}")
    print(f"Jaro-Winkler:     {PESO_JARO_WINKLER:.0%}")
    print(f"Token Sort Ratio: {PESO_TOKEN_SORT:.0%}")

    while True:

        print("\n" + "=" * 70)

        nome = input(
            "Informe o nome para pesquisa (ENTER para sair): "
        ).strip()

        if not nome:
            break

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

        inicio = perf_counter()

        resultados, total_candidatos = pesquisar(
            nome,
            registros,
            threshold,
            limite
        )

        tempo = perf_counter() - inicio

        print(f"\nRegistros avaliados:    {len(registros)}")
        print(f"Comparacoes realizadas: {len(registros) * 3}")
        print(f"Candidatos encontrados: {total_candidatos}")
        print(f"Resultados exibidos:    {len(resultados)}")
        print(f"Tempo de pesquisa:      {tempo:.6f} segundos")

        for posicao, registro in enumerate(resultados, 1):

            print("-" * 70)

            print(f"Posicao:          {posicao}")
            print(f"Inscricao:        {registro['inscricao']}")
            print(f"Nome:             {registro['nome_normalizado']}")
            print(f"Cargo:            {registro['cargo']}")
            print(f"UF:               {registro['uf']}")
            print(f"Localidade:       {registro['localidade']}")

            print("\nSCORES INDIVIDUAIS")

            print(f"Token Set Ratio:  {registro['token_set']:.2f}%")
            print(f"Jaro-Winkler:     {registro['jaro_winkler']:.2f}%")
            print(f"Token Sort Ratio: {registro['token_sort']:.2f}%")

            print(f"\nSCORE COMBINADO:  {registro['score_final']:.2f}%")

    print("\nPesquisa encerrada.")


if __name__ == "__main__":
    main()