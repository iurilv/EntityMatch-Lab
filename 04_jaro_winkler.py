import pandas as pd
from pathlib import Path
from rapidfuzz.distance import JaroWinkler


def comparar(nome_a, nome_b):

    similaridade = JaroWinkler.similarity(
        nome_a,
        nome_b,
        prefix_weight=0.1
    ) * 100

    return similaridade


if __name__ == "__main__":

    arquivo = Path(__file__).parent / "casos_teste.csv"

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8")

    print("\n04 - JARO-WINKLER SIMILARITY\n")

    for _, registro in df.iterrows():

        similaridade = comparar(
            registro["nome_a"],
            registro["nome_b"]
        )

        print(f"Caso:         {registro['id']}")
        print(f"Cenario:      {registro['cenario']}")
        print(f"Nome A:       {registro['nome_a']}")
        print(f"Nome B:       {registro['nome_b']}")
        print(f"Similaridade: {similaridade:.2f}%")
        print(f"Match real:   {registro['match_esperado']}")
        print("-" * 60)