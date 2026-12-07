import pandas as pd
from pathlib import Path

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def comparar(nome_a, nome_b):

    vectorizer = CountVectorizer(
        analyzer="char",
        ngram_range=(2, 3)
    )

    vetores = vectorizer.fit_transform(
        [nome_a, nome_b]
    )

    similaridade = cosine_similarity(
        vetores[0],
        vetores[1]
    )[0][0] * 100

    return similaridade


if __name__ == "__main__":

    arquivo = Path(__file__).parent / "casos_teste.csv"

    df = pd.read_csv(arquivo, sep=";", encoding="utf-8")

    print("\n09 - COSINE SIMILARITY\n")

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