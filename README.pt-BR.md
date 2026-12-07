**Idioma:** [English](README.md) | Português (Brasil)

# EntityMatch Lab

### Similaridade Textual, Resolução de Entidades e Otimização Computacional

**Autor:** Iuri Locatelli Vieira  
**Linguagem:** Python 3.13  
**Abordagem:** Algoritmos determinísticos e benchmarking experimental  
**Ano:** 2026

## 1. Visão geral

Projeto experimental de engenharia de software e de dados que avalia similaridade textual, fuzzy matching, normalização, calibração de limiares, ensembles determinísticos e blocking com índice invertido para resolução de entidades. Aplicações potenciais incluem MDM, qualidade de dados, deduplicação, vinculação de registros, integração, governança, identificação, busca corporativa e sistemas do setor público. Não há treinamento de modelos preditivos de aprendizado de máquina.

## 2. Principais resultados experimentais

| Métrica | Resultado |
| --- | ---: |
| Algoritmos | 10 |
| Pares sintéticos (incluindo homônimos) | 1,050 |
| Cenários principais | 14 |
| Pares de homônimos avaliados separadamente | 50 |
| Configurações individuais de limiar | 1,820 |
| Combinações de pesos do ensemble | 286 |
| Configurações da busca em grade | 28,886 |
| Melhor F1 individual | 95.58% |
| Registros de referência no blocking | 10,000 |
| Consultas | 350 |
| Redução máxima de comparações | 99.85% |
| Aceleração máxima observada na busca | 106.74x |
| Recall do OR em relação à busca exaustiva | 100.00% |
| Recall do AND2 em relação à busca exaustiva | 98.67% |


## 3. Arquitetura do projeto

```text
Geração de dados sintéticos
    |
    v
Validação da integridade
    |
    v
Normalização textual
    |
    v
Cálculo de similaridade
    |
    v
Calibração de limiares
    |
    v
Avaliação individual
    |
    v
Avaliação de ensembles
    |
    v
Construção do índice invertido
    |
    v
Blocking e seleção de candidatos
    |
    v
Comparação por similaridade
    |
    v
Avaliação de desempenho e qualidade
    |
    v
Relatórios CSV e gráficos
```

A integração com PostgreSQL é opcional; os benchmarks sintéticos não exigem banco de dados.

## 4. Algoritmos de similaridade

| Algoritmo | Abordagem |
| --- | ---: |
| Levenshtein | Distância de edição de caracteres |
| Damerau-Levenshtein | Distância de edição com transposições |
| Jaro | Correspondência de caracteres e transposições |
| Jaro-Winkler | Similaridade ponderada pelo prefixo |
| Jaccard | Interseção e união de tokens |
| Token Sort Ratio | Similaridade de tokens ordenados |
| Token Set Ratio | Similaridade fuzzy de conjuntos de tokens |
| Soundex | Correspondência fonética binária |
| Cosine Similarity | Vetores de n-gramas de caracteres |
| Weighted Ratio | Heurísticas fuzzy combinadas |
O cosseno utiliza n-gramas de caracteres, não embeddings semânticos.

## 5. Construção dos datasets sintéticos

Faker, localização português brasileiro, semente aleatória 42.

| Conjunto | Positivos | Negativos | Total |
| --- | ---: | ---: | ---: |
| Validação | 150 | 150 | 300 |
| Teste | 350 | 350 | 700 |
| Homônimos | 0 | 50 | 50 |
| Total | 500 | 550 | 1050 |

Cenários positivos: exclusão, inserção, substituição, transposição, inversão de palavras, abreviação, nome adicional, acentuação, capitalização/espaços e múltiplas divergências. Cenários negativos: nomes distintos, mesmo primeiro nome, mesmo sobrenome e nomes muito semelhantes. As verificações abrangem tamanhos, balanceamento, duplicidades, rótulos contraditórios, negativos idênticos inesperados e sobreposição de nomes normalizados. Não foi detectada sobreposição entre os conjuntos. Os datasets não contêm registros pessoais coletados intencionalmente.

## 6. Normalização de dados

Unicode NFKD, remoção de acentos combinantes, conversão para minúsculas e padronização de espaços. Raw não utiliza a normalização explícita; Normalized utiliza esse pipeline. Algoritmos individuais podem realizar pré-processamento interno. Nove dos dez algoritmos melhoraram o F1 após a normalização.
![02_normalization_impact](charts/02_normalization_impact.png)


## 7. Calibração de limiares

Limiares inteiros de 0 a 100 para nove scores contínuos; Soundex utiliza correspondência binária no limiar 1. Duas modalidades totalizam 1.820 configurações. A seleção em 300 pares de validação maximiza F1, seguido de precisão, recall e limiar. Os limiares selecionados são aplicados aos 700 pares de teste.

## 8. Resultados individuais

| Algoritmo | Limiar | Acurácia % | Precisão % | Recall % | F1 % | Raw F1 % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Token Set Ratio | 87 | 95.57 | 95.44 | 95.71 | 95.58 | 89.76 |
| Weighted Ratio | 87 | 95.00 | 96.74 | 93.14 | 94.91 | 89.09 |
| Cosine Similarity | 72 | 93.29 | 91.97 | 94.86 | 93.39 | 92.98 |
| Token Sort Ratio | 75 | 91.43 | 89.19 | 94.29 | 91.67 | 85.63 |
| Jaccard | 42 | 87.57 | 82.96 | 94.57 | 88.38 | 82.42 |
| Jaro | 79 | 86.86 | 86.24 | 87.71 | 86.97 | 81.55 |
| Jaro-Winkler | 88 | 86.86 | 88.62 | 84.57 | 86.55 | 80.83 |
| Levenshtein | 66 | 84.43 | 83.38 | 86.00 | 84.67 | 78.70 |
| Damerau-Levenshtein | 66 | 84.43 | 83.38 | 86.00 | 84.67 | 78.70 |
| Soundex | 1 | 74.00 | 100.00 | 48.00 | 64.86 | 64.86 |

![01_algorithm_ranking](charts/01_algorithm_ranking.png)


## 9. Análise por cenário

Token Set Ratio atingiu 100% de acurácia em 12 dos 14 cenários. Múltiplas divergências produziram 15 falsos negativos (20/35 acertos); nomes muito semelhantes produziram 16 falsos positivos (54/70 acertos).
![03_scenario_accuracy](charts/03_scenario_accuracy.png)


## 10. Ensembles determinísticos

Somas ponderadas dos scores normalizados foram calibradas na validação. Uma grade de pesos de 0 a 1 em passos de 0,1, somando 1 entre Token Set, Jaro, WRatio e Cosine, gera 286 combinações e 28.886 configurações de limiar.

| Estratégia | Pesos | Limiar | F1 % |
| --- | ---: | ---: | ---: |
| Baseline | Token Set 100% | 87 | 95.58 |
| E01 | Token Set 40%, Jaro-Winkler 30%, Token Sort 30% | 85 | 95.05 |
| E02 | Token Set 40%, Jaro 30%, WRatio 30% | 85 | 95.18 |
| E03 | Token Set 40%, WRatio 30%, Cosine 30% | 82 | 95.17 |
| E04 | Token Set 10%, Cosine 90% | 72 | 93.43 |
O baseline individual superou todos os ensembles avaliados. O desenho dos ensembles foi influenciado pela análise anterior do teste; portanto, essas comparações são exploratórias.
![04_ensemble_comparison](charts/04_ensemble_comparison.png)


## 11. Estratégias de blocking

Um índice invertido associa tokens normalizados a identificadores de registros, excluindo partículas comuns do português (de, da, do, das, dos, e). OR seleciona candidatos com pelo menos um token compartilhado; AND2 exige pelo menos dois, ou um para consultas de token único. A busca exaustiva é a referência.

## 12. Benchmark de blocking

10.000 registros sintéticos de referência, 350 consultas positivas do teste, Token Set Ratio com limiar 87. Uma comparação por candidato.

| Estratégia | Comparações | Redução % | Recall baseline % | Recall esperado % | Tempo de busca (s) | Speedup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exhaustive | 3500000 | 0 | 100 | 95.7143 | 7.9164 | 1x |
| OR | 163235 | 95.3361 | 100 | 95.7143 | 0.4239 | 18.6731x |
| AND2 | 5203 | 99.8513 | 98.6726 | 95.4286 | 0.0742 | 106.7378x |
Recall baseline mede a retenção dos resultados da busca exaustiva, não a identidade real. Recall esperado mede a recuperação do registro designado (335, 335 e 334 de 350, respectivamente). A construção do índice levou 0,010743 s e não está incluída no speedup da busca. Os tempos são de uma única execução.
![05_blocking_reduction](charts/05_blocking_reduction.png)

![06_blocking_speedup](charts/06_blocking_speedup.png)


## 13. Homônimos

Os dez algoritmos classificaram os 50 pares negativos de nomes idênticos como correspondências. A similaridade de nomes isoladamente não distingue entidades diferentes com nomes idênticos; são necessários atributos independentes adicionais.

## 14. Stack tecnológica

Python 3.13, RapidFuzz, Jellyfish, Pandas, NumPy, Scikit-learn, Faker, Matplotlib, PostgreSQL, Psycopg.

## 15. Estrutura do repositório

```text
EntityMatch-Lab/
├── 01_levenshtein.py ... 11_compare_algorithms.py
├── 12_dataprev_search.py
├── 13_ensemble_matching.py
├── 14_blocking_matching.py
├── 15_generate_dataset.py
├── 16_threshold_benchmark.py
├── 17_ensemble_benchmark.py
├── 18_blocking_benchmark.py
├── 19_generate_charts.py
├── datasets/
├── results/
├── charts/
├── requirements.txt
├── README.md
└── README.pt-BR.md
```

## 16. Instalação e reprodução

Execute na raiz do repositório (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python 15_generate_dataset.py
python 16_threshold_benchmark.py
python 17_ensemble_benchmark.py
python 18_blocking_benchmark.py
python 19_generate_charts.py
```

Os scripts 01–11 incluem experimentos históricos; o CSV original de entrada não é distribuído. Os scripts 12–14 incluem experimentos opcionais com PostgreSQL local; o banco original não é distribuído. O pipeline sintético acima independe dessas entradas privadas.

## 17. Limitações

Dados sintéticos e classes balanceadas não representam todas as distribuições de produção. Os limiares dependem do dataset. As análises de ensemble e blocking reutilizam dados de teste e são exploratórias. Os tempos dependem do hardware, implementação e distribuição dos dados; a construção do índice é reportada separadamente. A comparação apenas por nomes não resolve homônimos.

## 18. Conclusões

Normalização, calibração de limiares e seleção de candidatos são decisões importantes de engenharia. Um algoritmo individual simples pode superar ensembles mais elaborados. O blocking reduziu substancialmente as comparações neste experimento, com uma perda mensurável de recall no AND2.

## 19. Autor

**Iuri Locatelli Vieira**

Engenharia de dados, engenharia de software e inteligência artificial aplicada.
