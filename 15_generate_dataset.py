import csv
import random
import unicodedata

from pathlib import Path
from collections import Counter
from faker import Faker


# ==========================================================
# CONFIGURACAO
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"

SEED = 42

rng = random.Random(SEED)

fake = Faker("pt_BR")
fake.seed_instance(SEED)

nomes_utilizados = set()

CAMPOS = [
    "id",
    "nome_a",
    "nome_b",
    "cenario",
    "match_esperado"
]


# ==========================================================
# GERACAO DE NOMES
# ==========================================================

def remover_acentos(texto):

    return "".join(
        c for c in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(c)
    )


def normalizar(texto):

    return " ".join(
        remover_acentos(texto).lower().split()
    )


def gerar_nome():

    while True:

        nome = " ".join([
            fake.first_name(),
            fake.last_name(),
            fake.last_name()
        ]).lower()

        chave = normalizar(nome)

        if chave not in nomes_utilizados:

            nomes_utilizados.add(chave)

            return nome


# ==========================================================
# TRANSFORMACOES TEXTUAIS
# ==========================================================

def exclusao(nome):

    posicoes = [
        i for i, c in enumerate(nome)
        if c.isalpha()
    ]

    i = rng.choice(posicoes)

    return nome[:i] + nome[i + 1:]


def insercao(nome):

    i = rng.randrange(len(nome))

    letra = rng.choice("abcdefghijklmnopqrstuvwxyz")

    return nome[:i] + letra + nome[i:]


def substituicao(nome):

    posicoes = [
        i for i, c in enumerate(nome)
        if c.isalpha()
    ]

    i = rng.choice(posicoes)

    letras = [
        c for c in "abcdefghijklmnopqrstuvwxyz"
        if c != nome[i]
    ]

    return nome[:i] + rng.choice(letras) + nome[i + 1:]


def transposicao(nome):

    posicoes = [
        i for i in range(len(nome) - 1)
        if nome[i].isalpha()
        and nome[i + 1].isalpha()
        and nome[i] != nome[i + 1]
    ]

    if not posicoes:
        return substituicao(nome)

    i = rng.choice(posicoes)

    caracteres = list(nome)

    caracteres[i], caracteres[i + 1] = (
        caracteres[i + 1],
        caracteres[i]
    )

    return "".join(caracteres)


def inversao_palavras(nome):

    palavras = nome.split()

    return " ".join(reversed(palavras))


def abreviacao(nome):

    palavras = nome.split()

    palavras[1] = palavras[1][0]

    return " ".join(palavras)


def nome_adicional(nome):

    palavras = nome.split()

    palavras.insert(
        1,
        fake.first_name().lower()
    )

    return " ".join(palavras)


def acentuacao(nome):

    return remover_acentos(nome)


def capitalizacao_espacos(nome):

    return "  ".join(nome.upper().split())


def multiplas_divergencias(nome):

    return abreviacao(
        substituicao(nome)
    )


# ==========================================================
# CENARIOS POSITIVOS
# ==========================================================

POSITIVOS = {
    "exclusao": exclusao,
    "insercao": insercao,
    "substituicao": substituicao,
    "transposicao": transposicao,
    "inversao_palavras": inversao_palavras,
    "abreviacao": abreviacao,
    "nome_adicional": nome_adicional,
    "acentuacao": acentuacao,
    "capitalizacao_espacos": capitalizacao_espacos,
    "multiplas_divergencias": multiplas_divergencias
}


def gerar_positivo(cenario):

    while True:

        nome_a = gerar_nome()

        nome_b = POSITIVOS[cenario](nome_a)

        if nome_a != nome_b:

            return nome_a, nome_b


# ==========================================================
# CENARIOS NEGATIVOS
# ==========================================================

def gerar_negativo(cenario):

    while True:

        nome_a = gerar_nome()
        nome_b = gerar_nome()

        a = nome_a.split()
        b = nome_b.split()

        if cenario == "mesmo_sobrenome":

            b[-1] = a[-1]

        elif cenario == "mesmo_primeiro_nome":

            b[0] = a[0]

        elif cenario == "nomes_muito_semelhantes":

            b = a.copy()

            b[1] = fake.last_name().lower()

        nome_b = " ".join(b)

        if normalizar(nome_a) != normalizar(nome_b):

            return nome_a, nome_b


# ==========================================================
# DISTRIBUICAO DOS EXPERIMENTOS
# ==========================================================

def gerar_dataset(fator):

    registros = []

    for cenario in POSITIVOS:

        for _ in range(int(50 * fator)):

            nome_a, nome_b = gerar_positivo(cenario)

            registros.append({
                "nome_a": nome_a,
                "nome_b": nome_b,
                "cenario": cenario,
                "match_esperado": 1
            })

    negativos = {
        "nomes_distintos": 200,
        "mesmo_sobrenome": 100,
        "mesmo_primeiro_nome": 100,
        "nomes_muito_semelhantes": 100
    }

    for cenario, quantidade in negativos.items():

        for _ in range(int(quantidade * fator)):

            nome_a, nome_b = gerar_negativo(cenario)

            registros.append({
                "nome_a": nome_a,
                "nome_b": nome_b,
                "cenario": cenario,
                "match_esperado": 0
            })

    rng.shuffle(registros)

    return registros


def gerar_homonimos(quantidade=50):

    registros = []

    for _ in range(quantidade):

        nome = gerar_nome()

        registros.append({
            "nome_a": nome,
            "nome_b": nome,
            "cenario": "homonimos",
            "match_esperado": 0
        })

    return registros


# ==========================================================
# EXPORTACAO
# ==========================================================

def exportar(nome_arquivo, registros):

    caminho = DATASET_DIR / nome_arquivo

    with caminho.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as arquivo:

        writer = csv.DictWriter(
            arquivo,
            fieldnames=CAMPOS,
            delimiter=";"
        )

        writer.writeheader()

        for i, registro in enumerate(registros, 1):

            writer.writerow({
                "id": i,
                **registro
            })

    print("\n" + "=" * 65)

    print(f"Arquivo: {nome_arquivo}")
    print(f"Total:   {len(registros)}")

    classes = Counter(
        r["match_esperado"] for r in registros
    )

    print(f"Positivos: {classes[1]}")
    print(f"Negativos: {classes[0]}")

    cenarios = Counter(
        r["cenario"] for r in registros
    )

    print("\nDistribuicao por cenario:")

    for cenario, quantidade in sorted(cenarios.items()):

        print(f"{cenario:30} {quantidade:5}")

    print(f"\nSalvo em: {caminho}")


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    DATASET_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 65)
    print("ENTITYMATCH LAB - SYNTHETIC DATASET GENERATOR")
    print("=" * 65)

    print(f"Random seed: {SEED}")

    validacao = gerar_dataset(0.30)

    teste = gerar_dataset(0.70)

    homonimos = gerar_homonimos(50)

    exportar(
        "synthetic_validation.csv",
        validacao
    )

    exportar(
        "synthetic_test.csv",
        teste
    )

    exportar(
        "homonyms_test.csv",
        homonimos
    )

    print("\n" + "=" * 65)
    print("GERACAO CONCLUIDA")
    print("=" * 65)

    print(f"Validacao: {len(validacao)}")
    print(f"Teste:     {len(teste)}")
    print(f"Homonimos: {len(homonimos)}")

    print(
        f"Total:     "
        f"{len(validacao) + len(teste) + len(homonimos)}"
    )


if __name__ == "__main__":
    main()