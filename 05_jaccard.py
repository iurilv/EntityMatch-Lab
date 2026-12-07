import pandas as pd
from pathlib import Path


def comparar(nome_a, nome_b):

    conjunto_a = set(nome_a.split())
    conjunto_b = set(nome_b.split())

    intersecao = conjunto_a & conjunto_b
    uniao = conjunto_a | conjunto_b

    similaridade = (
        len(intersecao) / len(uniao) * 100
        if uniao else 100.0
    )

    return intersecao, uniao, similaridade


if __name__ == "__main__":

    arquivo = Path(__file__).parent / "casos_teste.csv"

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8")

    print("\n05 - JACCARD SIMILARITY\n")

    for _, registro in df.iterrows():

        intersecao, uniao, similaridade = comparar(
            registro["nome_a"],
            registro["nome_b"]
        )

        print(f"Caso:         {registro['id']}")
        print(f"Cenario:      {registro['cenario']}")
        print(f"Nome A:       {registro['nome_a']}")
        print(f"Nome B:       {registro['nome_b']}")
        print(f"Intersecao:   {sorted(intersecao)}")
        print(f"Uniao:        {sorted(uniao)}")
        print(f"Similaridade: {similaridade:.2f}%")
        print(f"Match real:   {registro['match_esperado']}")
        print("-" * 60)