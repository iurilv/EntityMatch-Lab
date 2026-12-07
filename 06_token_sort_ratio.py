import pandas as pd
from pathlib import Path
from rapidfuzz import fuzz


def comparar(nome_a, nome_b):

    ordenado_a = " ".join(sorted(nome_a.split()))
    ordenado_b = " ".join(sorted(nome_b.split()))

    similaridade = fuzz.token_sort_ratio(
        nome_a, nome_b
    )

    return ordenado_a, ordenado_b, similaridade


if __name__ == "__main__":

    arquivo = Path(__file__).parent / "casos_teste.csv"

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8")

    print("\n06 - TOKEN SORT RATIO\n")

    for _, registro in df.iterrows():

        ordenado_a, ordenado_b, similaridade = comparar(
            registro["nome_a"],
            registro["nome_b"]
        )

        print(f"Caso:         {registro['id']}")
        print(f"Cenario:      {registro['cenario']}")
        print(f"Nome A:       {registro['nome_a']}")
        print(f"Nome B:       {registro['nome_b']}")
        print(f"Ordenado A:   {ordenado_a}")
        print(f"Ordenado B:   {ordenado_b}")
        print(f"Similaridade: {similaridade:.2f}%")
        print(f"Match real:   {registro['match_esperado']}")
        print("-" * 60)