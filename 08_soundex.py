import pandas as pd
from pathlib import Path
import jellyfish


def gerar_codigo(nome):

    tokens = nome.split()

    codigos = [
        jellyfish.soundex(token)
        for token in tokens
    ]

    return sorted(codigos)


def comparar(nome_a, nome_b):

    codigo_a = gerar_codigo(nome_a)
    codigo_b = gerar_codigo(nome_b)

    match_fonetico = codigo_a == codigo_b

    return codigo_a, codigo_b, match_fonetico


if __name__ == "__main__":

    arquivo = Path(__file__).parent / "casos_teste.csv"

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8")

    print("\n08 - SOUNDEX\n")

    for _, registro in df.iterrows():

        codigo_a, codigo_b, match_fonetico = comparar(
            registro["nome_a"],
            registro["nome_b"]
        )

        print(f"Caso:           {registro['id']}")
        print(f"Cenario:        {registro['cenario']}")
        print(f"Nome A:         {registro['nome_a']}")
        print(f"Nome B:         {registro['nome_b']}")
        print(f"Soundex A:      {codigo_a}")
        print(f"Soundex B:      {codigo_b}")
        print(f"Match fonetico: {int(match_fonetico)}")
        print(f"Match real:     {registro['match_esperado']}")
        print("-" * 60)