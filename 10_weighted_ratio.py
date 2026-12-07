import pandas as pd
from pathlib import Path
from rapidfuzz import fuzz


def comparar(nome_a, nome_b):

    resultados = {
        "ratio": fuzz.ratio(nome_a, nome_b),
        "partial_ratio": fuzz.partial_ratio(nome_a, nome_b),
        "token_sort": fuzz.token_sort_ratio(nome_a, nome_b),
        "token_set": fuzz.token_set_ratio(nome_a, nome_b),
        "partial_token": fuzz.partial_token_ratio(nome_a, nome_b),
        "weighted_ratio": fuzz.WRatio(nome_a, nome_b)
    }

    return resultados


if __name__ == "__main__":

    arquivo = Path(__file__).parent / "casos_teste.csv"

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8")

    print("\n10 - WEIGHTED RATIO\n")

    for _, registro in df.iterrows():

        resultado = comparar(
            registro["nome_a"],
            registro["nome_b"]
        )

        print(f"Caso:           {registro['id']}")
        print(f"Cenario:        {registro['cenario']}")
        print(f"Nome A:         {registro['nome_a']}")
        print(f"Nome B:         {registro['nome_b']}")

        print(f"Ratio:          {resultado['ratio']:.2f}%")
        print(f"Partial Ratio:  {resultado['partial_ratio']:.2f}%")
        print(f"Token Sort:     {resultado['token_sort']:.2f}%")
        print(f"Token Set:      {resultado['token_set']:.2f}%")
        print(f"Partial Token:  {resultado['partial_token']:.2f}%")

        print(f"Weighted Ratio: {resultado['weighted_ratio']:.2f}%")
        print(f"Match real:     {registro['match_esperado']}")

        print("-" * 60)