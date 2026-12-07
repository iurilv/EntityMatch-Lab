import psycopg
import unicodedata

from getpass import getpass
from time import perf_counter
from rapidfuzz import fuzz, process
from psycopg.rows import dict_row


# ==========================================================
# CONFIGURACAO
# ==========================================================

HOST = "127.0.0.1"
PORT = 55433
DATABASE = "dataprev_lab"
USER = "lab_user"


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

            return cursor.fetchall()


# ==========================================================
# FUZZY MATCHING
# ==========================================================

def pesquisar(nome, registros, threshold, limite):

    nome_pesquisa = normalizar(nome)

    nomes = [
        normalizar(registro["nome_normalizado"])
        for registro in registros
    ]

    correspondencias = process.extract(
        nome_pesquisa,
        nomes,
        scorer=fuzz.token_set_ratio,
        score_cutoff=threshold,
        limit=limite
    )

    resultados = []

    for _, score, indice in correspondencias:

        resultados.append({
            **registros[indice],
            "score": score
        })

    return resultados


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    print("=" * 70)
    print("ENTITYMATCH LAB - DATAPREV SEARCH")
    print("=" * 70)

    senha = getpass("Senha do PostgreSQL: ")

    inicio = perf_counter()

    registros = carregar_registros(senha)

    tempo_carga = perf_counter() - inicio

    print(f"\nRegistros carregados: {len(registros)}")
    print(f"Tempo de carga:       {tempo_carga:.4f} segundos")
    print("Algoritmo:            Token Set Ratio")

    while True:

        print("\n" + "=" * 70)

        nome = input(
            "Informe o nome para pesquisa (ENTER para sair): "
        ).strip()

        if not nome:
            break

        try:

            threshold = float(
                input("Threshold [90]: ") or "90"
            )

            limite = int(
                input("Quantidade de resultados [5]: ") or "5"
            )

            if not 0 <= threshold <= 100 or limite < 1:
                raise ValueError

        except ValueError:

            print("Parametros invalidos.")
            continue

        inicio = perf_counter()

        resultados = pesquisar(
            nome,
            registros,
            threshold,
            limite
        )

        tempo = perf_counter() - inicio

        print(f"\nResultados encontrados: {len(resultados)}")
        print(f"Tempo de pesquisa:      {tempo:.6f} segundos")

        for posicao, registro in enumerate(resultados, 1):

            print("-" * 70)

            print(f"Posicao:    {posicao}")
            print(f"Inscricao:  {registro['inscricao']}")
            print(f"Nome:       {registro['nome_normalizado']}")
            print(f"Cargo:      {registro['cargo']}")
            print(f"UF:         {registro['uf']}")
            print(f"Localidade: {registro['localidade']}")
            print(f"Score:      {registro['score']:.2f}%")

    print("\nPesquisa encerrada.")


if __name__ == "__main__":
    main()