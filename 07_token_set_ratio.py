import pandas as pd
from pathlib import Path
from rapidfuzz import fuzz


def comparar(nome_a, nome_b):

    conjunto_a = set(nome_a.split())
    conjunto_b = set(nome_b.split())

    intersecao = conjunto_a & conjunto_b

    exclusivo_a = conjunto_a - conjunto_b
    exclusivo_b = conjunto_b - conjunto_a

    similaridade = fuzz.token_set_ratio(
        nome_a, nome_b
    )

    return (
        intersecao,
        exclusivo_a,
        exclusivo_b,
        similaridade
    )


if __name__ == "__main__":

    arquivo = Path(__file__).parent / "casos_teste.csv"

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8")

    print("\n07 - TOKEN SET RATIO\n")

    for _, registro in df.iterrows():

        intersecao, exclusivo_a, exclusivo_b, similaridade = comparar(
            registro["nome_a"],
            registro["nome_b"]
        )

        print(f"Caso:         {registro['id']}")
        print(f"Cenario:      {registro['cenario']}")
        print(f"Nome A:       {registro['nome_a']}")
        print(f"Nome B:       {registro['nome_b']}")
        print(f"Intersecao:   {sorted(intersecao)}")
        print(f"Exclusivo A:  {sorted(exclusivo_a)}")
        print(f"Exclusivo B:  {sorted(exclusivo_b)}")
        print(f"Similaridade: {similaridade:.2f}%")
        print(f"Match real:   {registro['match_esperado']}")
        print("-" * 60)