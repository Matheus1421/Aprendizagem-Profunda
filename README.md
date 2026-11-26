# Previsão de preço de produtos da Amazon a partir de avaliações

Trabalho final da disciplina de **Aprendizagem Profunda** · UNIRIO · 2026

**Alunos:** Alexandre Vidal, Gabriel Matos e Matheus Marques · **Professor:** Pedro Nuno

## 1. Introdução

Este projeto usa redes neurais para **prever o preço de produtos vendidos na Amazon** a partir dos dados do produto e das
avaliações (reviews) deixadas pelos consumidores. É um problema de **regressão**: o alvo é o preço, modelado em escala
logarítmica (`log_price = ln(1 + preço)`), que reduz o efeito dos preços extremos e das diferenças de escala entre categorias.

A pergunta central é **como as avaliações influenciam o preço**. Para respondê-la, os experimentos comparam modelos treinados
só com informações do produto contra modelos que também recebem as avaliações. São usadas as arquiteturas definidas no
enunciado da disciplina (redes densas, convolucionais e recorrentes, em Keras), com medição do consumo de energia dos treinos.

Os dados vêm de um dataset público com centenas de milhões de avaliações. Para lidar com esse volume, o tratamento é feito
inteiramente na nuvem (Google Cloud), e os experimentos leem tabelas já prontas para uso.

## 2. Contextualização

### 2.1 O dataset

O [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/), do McAuley Lab (UCSD), reúne **571 milhões de avaliações** e
**48 milhões de produtos** em 33 categorias, de 1996 a 2023. Cada categoria tem duas tabelas, ligadas pela coluna `parent_asin`:

- **reviews:** uma linha por avaliação (nota, título, texto, data, votos de "útil", compra verificada...);
- **meta:** uma linha por produto (título, preço, nota média, características, descrição, loja, detalhes...).

> Hou, Y., Li, J., He, Z., Yan, A., Chen, X., & McAuley, J. (2024). *Bridging Language and Items for Retrieval and Recommendation*. arXiv:2403.03952.

### 2.2 O recorte: Eletrônicos e Tecnologia

Na maioria das categorias, cerca de 80% dos produtos não têm preço informado. Por isso, as 33 categorias foram agrupadas por
afinidade de domínio, e o grupo escolhido foi **Eletrônicos e Tecnologia**, com quatro categorias:

| Categoria | Produtos | Avaliações |
|---|---|---|
| Electronics | 1.610.012 | 43.886.944 |
| Cell_Phones_and_Accessories | 1.288.490 | 20.812.945 |
| Video_Games | 137.269 | 4.624.615 |
| Software | 89.251 | 4.880.181 |
| **Total** | **3.125.022** | **74.204.685** |

### 2.3 Da fonte para a nuvem

Os dados seguem uma arquitetura **ELT** (*Extract, Load, Transform*) no Google Cloud, organizada em três camadas
(arquitetura medalhão): primeiro o dado bruto é carregado sem alterações; o tratamento acontece depois, em SQL, dentro do
data warehouse.

| Camada | Onde | Conteúdo |
|---|---|---|
| **Bronze** | Cloud Storage (data lake) e BigQuery `amazon_bronze` | O bruto das 4 categorias inteiras, em Parquet (17,2 GB), sem nenhum filtro |
| **Silver** | BigQuery `amazon_silver` | O dado limpo: 278.147 produtos e 1.483.353 avaliações |
| **Gold** | BigQuery `amazon_gold` | Tabelas prontas para os experimentos e para a análise exploratória |

As principais decisões do tratamento:

- **Período:** só avaliações de 2020 a 2023, porque o preço é um retrato de 2023.
- **Amostra:** até 100 mil produtos com preço por categoria, sorteados de forma reproduzível (Video_Games e Software entram inteiras).
- **Avaliações por produto:** até as 20 mais recentes.

As regras completas, coluna a coluna, estão em [`sql/dados/README.md`](sql/dados/README.md).

A camada gold tem três tabelas:

| Tabela | Uma linha por | Uso |
|---|---|---|
| `features_produto` | produto | Redes densas: alvo, features numéricas do produto e agregados das avaliações, sem valores nulos |
| `textos_produto` | produto | Redes de texto (CNN 1D e LSTM): texto do produto e das avaliações, pronto para tokenizar |
| `perfil_categorias` | categoria | Análise exploratória: contagens, distribuição de preços e de notas, tamanho dos textos |

As duas tabelas de modelagem têm a coluna `split_hash` (0 a 99), que garante a **mesma divisão entre treino e teste em todos
os experimentos**.

## 3. Estrutura do repositório

```
Aprendizagem-Profunda/
├── notebooks/
│   ├── dados/                           # extração e carga (rodam no Google Colab)
│   │   ├── gcp_01_ingestao_bronze.ipynb # fonte → Cloud Storage (bronze)
│   │   ├── gcp_02_bronze_bigquery.ipynb # Cloud Storage → BigQuery (amazon_bronze)
│   │   └── exploração_inicial.ipynb     # primeira exploração do dataset
│   └── experimentos/                    # notebooks dos modelos
├── sql/
│   ├── dados/                           # transformação (rodam no BigQuery, em ordem)
│   │   ├── 01_silver_meta.sql
│   │   ├── 02_silver_reviews.sql
│   │   ├── 03_gold_features_produto.sql
│   │   ├── 04_gold_textos_produto.sql
│   │   ├── 05_gold_perfil_categorias.sql
│   │   ├── checks/                      # conferências de cada camada
│   │   └── README.md                    # regras de tratamento
│   └── eda/                             # consultas de análise exploratória
├── docs/
│   └── ambiente_gcp.md                 # ambiente no Google Cloud em detalhe
├── requirements.txt
└── README.md
```

O repositório tem dois eixos, cada um dividido entre **dados** e **uso**:

- **`notebooks/`**: código Python, executado no Google Colab. Em `dados/`, a extração e a carga; em `experimentos/`, os modelos.
- **`sql/`**: consultas executadas no BigQuery. Em `dados/`, a transformação das camadas silver e gold, numerada na ordem
  de execução (cada tabela depende das anteriores); em `eda/`, consultas exploratórias que não criam tabelas.

## 4. Arquitetura do projeto

```mermaid
flowchart LR
    A["<b>Amazon Reviews 2023</b><br/>dado bruto · 4 categorias"]
    B["<b>Google Cloud</b><br/>data lake + data warehouse<br/>bronze → silver → gold"]
    C["<b>Experimentos</b><br/>Colab · Keras"]
    D["<b>Análise exploratória</b><br/>BigQuery"]
    E["<b>Resultados</b><br/>métricas · energia (CodeCarbon)<br/>relatório"]

    A -- "ingestão" --> B
    B -- "tabelas gold" --> C
    B -- "tabelas gold" --> D
    C --> E
    D --> E

    classDef fonte fill:#FFFFFF,stroke:#9AA4B2,color:#1F2A37
    classDef nuvem fill:#E6F1FB,stroke:#185FA5,color:#042C53
    classDef consumo fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    classDef resultado fill:#EEEDFE,stroke:#534AB7,color:#26215C
    class A fonte
    class B nuvem
    class C,D consumo
    class E resultado
```

Os dados brutos são levados para o Google Cloud, onde passam pelas camadas bronze, silver e gold. As tabelas da camada gold alimentam os experimentos (notebooks no Colab, com Keras) e a análise exploratória (consultas no BigQuery), e os dois geram os resultados do relatório.

O detalhamento do ambiente no Google Cloud (recursos, tabelas, o que roda onde, permissões e custos) está em [`docs/ambiente_gcp.md`](docs/ambiente_gcp.md).

## 5. Acesso aos dados

### Colaboradores do projeto

Os dados ficam no projeto `ap-unirio-2026` do Google Cloud. Para acessá-los:

1. Envie ao responsável pelo projeto o e-mail da sua conta Google, para receber as permissões de leitura das camadas
   silver e gold e de execução de consultas.
2. No Google Colab, leia as tabelas com:

```python
from google.colab import auth
auth.authenticate_user()                      # login com a conta Google liberada

from google.cloud import bigquery
client = bigquery.Client(project="ap-unirio-2026")

features = client.query(
    "SELECT * FROM `ap-unirio-2026.amazon_gold.features_produto`"
).to_dataframe()
```

### Público em geral

As tabelas do projeto não são públicas. Para reproduzir os dados no seu próprio projeto do Google Cloud:

1. Crie um projeto, um bucket no Cloud Storage e os datasets `amazon_bronze`, `amazon_silver` e `amazon_gold` no BigQuery,
   todos na mesma região.
2. Rode no Colab, em ordem, os notebooks de `notebooks/dados/`, trocando o ID do projeto e o nome do bucket na célula de configuração.
3. Rode no BigQuery, em ordem, os arquivos de `sql/dados/`, trocando o ID do projeto (`ap-unirio-2026`) pelo seu.

A ingestão leva cerca de 2 horas e ocupa 17,2 GB no Cloud Storage, o que pode gerar custos fora da cota gratuita do Google Cloud.
