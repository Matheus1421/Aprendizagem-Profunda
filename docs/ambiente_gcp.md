# Ambiente no Google Cloud

Este documento descreve o ambiente de dados do projeto no Google Cloud: os recursos criados, o caminho dos dados entre eles,
onde cada etapa roda, quem tem acesso e os cuidados com custo. As regras de tratamento, coluna a coluna, estão em
[`sql/dados/README.md`](../sql/dados/README.md).

## Visão geral

```mermaid
flowchart TB
    A["<b>Amazon Reviews 2023</b><br/>McAuley Lab · dado bruto"]

    subgraph GCP["Google Cloud · projeto ap-unirio-2026"]
        subgraph LAKE["Cloud Storage · data lake"]
            B["<b>bronze/</b><br/>Parquet · 17,2 GB"]
        end
        subgraph DW["BigQuery · data warehouse"]
            C["<b>amazon_bronze</b><br/>meta_raw · reviews_raw"]
            D["<b>amazon_silver</b><br/>meta · reviews"]
            E1["<b>features_produto</b>"]
            E2["<b>textos_produto</b>"]
            E3["<b>perfil_categorias</b>"]
        end
    end

    subgraph USO["Experimentos e análise · Colab"]
        F["<b>Redes densas</b><br/>Keras"]
        G["<b>CNN 1D e LSTM</b><br/>Keras"]
        H["<b>Análise exploratória</b><br/>relatório"]
    end
    I["<b>Resultados</b><br/>MAE · RMSE · R²<br/>energia e CO₂ (CodeCarbon)"]

    A -- "gcp_01 · Colab" --> B
    B -- "gcp_02 · load job" --> C
    C -- "sql/dados 01–02" --> D
    D -- "sql/dados 03" --> E1
    D -- "sql/dados 04" --> E2
    E1 -- "sql/dados 05" --> E3
    E1 --> F
    E2 --> G
    E3 --> H
    F --> I
    G --> I

    classDef fonte fill:#FFFFFF,stroke:#9AA4B2,color:#1F2A37
    classDef bronze fill:#F6EBDD,stroke:#A8642A,color:#3B2410
    classDef silver fill:#EEF1F4,stroke:#7B8794,color:#1F2A37
    classDef gold fill:#FFF6D6,stroke:#C99A06,color:#3D2E00
    classDef consumo fill:#E1F5EE,stroke:#0F6E56,color:#04342C
    classDef resultado fill:#EEEDFE,stroke:#534AB7,color:#26215C
    class A fonte
    class B,C bronze
    class D silver
    class E1,E2,E3 gold
    class F,G,H consumo
    class I resultado
    style GCP fill:#F8FAFC,stroke:#9AA4B2,color:#1F2A37
    style LAKE fill:#FFFFFF,stroke:#C9CFD8,color:#1F2A37
    style DW fill:#FFFFFF,stroke:#C9CFD8,color:#1F2A37
    style USO fill:#F8FAFC,stroke:#9AA4B2,color:#1F2A37
```

Os dados seguem uma arquitetura **ELT** (*Extract, Load, Transform*): o dado bruto é carregado sem alterações e o tratamento
acontece depois, em SQL, dentro do data warehouse. As camadas seguem a arquitetura medalhão:

| Camada | Papel |
|---|---|
| **Bronze** | O dado bruto, exatamente como veio da fonte. Nada é filtrado ou corrigido. |
| **Silver** | O dado limpo, com as regras de tratamento aplicadas. |
| **Gold** | Tabelas prontas para consumo: uma para cada uso (redes densas, redes de texto, análise exploratória). |

## Recursos do projeto

Todos os recursos ficam no projeto **`ap-unirio-2026`**, na região **`us-central1`** (o BigQuery exige que o bucket e os
datasets estejam na mesma região para carregar arquivos).

### Cloud Storage (data lake)

Bucket **`ap-unirio-2026-amazon`**, classe Standard, sem acesso público.

```
gs://ap-unirio-2026-amazon/
└── bronze/amazon_reviews_2023/
    ├── meta/category=<Categoria>/part-000.parquet
    └── reviews/category=<Categoria>/part-000.parquet
```

São 8 arquivos Parquet (meta e reviews das 4 categorias), 17,2 GB no total. A convenção `category=<Categoria>` nas pastas
(particionamento Hive) faz o BigQuery criar a coluna `category` na carga.

### BigQuery (data warehouse)

| Dataset | Tabela | Linhas | Criada por |
|---|---|---|---|
| `amazon_bronze` | `meta_raw` | 3.125.022 | `notebooks/dados/gcp_02_bronze_bigquery.ipynb` |
| `amazon_bronze` | `reviews_raw` | 74.204.685 | `notebooks/dados/gcp_02_bronze_bigquery.ipynb` |
| `amazon_silver` | `meta` | 278.147 | `sql/dados/01_silver_meta.sql` |
| `amazon_silver` | `reviews` | 1.483.353 | `sql/dados/02_silver_reviews.sql` |
| `amazon_gold` | `features_produto` | 278.147 | `sql/dados/03_gold_features_produto.sql` |
| `amazon_gold` | `textos_produto` | 278.147 | `sql/dados/04_gold_textos_produto.sql` |
| `amazon_gold` | `perfil_categorias` | 4 | `sql/dados/05_gold_perfil_categorias.sql` |

## O que roda onde

| Etapa | Onde | Arquivo | Tempo |
|---|---|---|---|
| Ingestão: fonte → Cloud Storage | Google Colab (CPU) | `notebooks/dados/gcp_01_ingestao_bronze.ipynb` | ~2 h |
| Carga: Cloud Storage → BigQuery | Google Colab (CPU) | `notebooks/dados/gcp_02_bronze_bigquery.ipynb` | minutos |
| Transformação: silver e gold | BigQuery Studio | `sql/dados/01_` a `05_`, nesta ordem | minutos |
| Conferências | BigQuery Studio | `sql/dados/checks/` | segundos |
| Análise exploratória | BigQuery Studio | `sql/eda/` | segundos |
| Experimentos | Google Colab | `notebooks/experimentos/` | variável |

A ingestão e a carga só precisam rodar de novo se a fonte mudar. Mudou uma regra de tratamento? Basta rodar os SQL de
`sql/dados/` a partir do arquivo alterado: o bronze continua o mesmo. Essa é a principal vantagem do ELT.

## Acesso

O acesso é controlado pelo IAM do Google Cloud, pelo e-mail da conta Google de cada pessoa. Os integrantes do grupo têm o
papel de **Proprietário** do projeto, concedido em *IAM e administrador → IAM*. O faturamento é uma permissão separada, na
conta de faturamento, e fica só com o responsável pelo projeto.

Para ler os dados num notebook do Colab:

```python
from google.colab import auth
auth.authenticate_user()

from google.cloud import bigquery
client = bigquery.Client(project="ap-unirio-2026")

features = client.query(
    "SELECT * FROM `ap-unirio-2026.amazon_gold.features_produto`"
).to_dataframe()
```

**Combinado do grupo:** como todos podem alterar tudo, ninguém roda `CREATE OR REPLACE`, apaga tabelas ou mexe no bucket
sem avisar. Resultados dos experimentos devem ir para um dataset próprio, nunca para `amazon_bronze`, `amazon_silver` ou
`amazon_gold`.

## Custos

O BigQuery cobra as consultas pelo **volume de dados lido**, e o armazenamento pelo volume guardado. O projeto usa a cota
gratuita do Google Cloud e os créditos de avaliação, com um alerta de orçamento configurado.

| Item | Volume | Observação |
|---|---|---|
| Bronze no Cloud Storage | 17,2 GB | Acima da cota gratuita de armazenamento: centavos por mês |
| Tabelas no BigQuery | Dezenas de GB (volume descompactado) | O bronze é a maior parte |
| Consultas | Cota gratuita mensal de 1 TB | Recriar a silver lê o bronze inteiro; o resto é pequeno |

Hábitos que mantêm o custo baixo:

- Selecionar só as colunas necessárias. `SELECT *` lê (e cobra) todas, inclusive o texto das avaliações.
- `LIMIT` e `WHERE category = ...` **não** reduzem o volume lido nessas tabelas; `TABLESAMPLE SYSTEM (1 PERCENT)` reduz.
- Conferir a estimativa de bytes no canto do editor do BigQuery antes de executar.
- Usar a aba *Visualização* das tabelas, que mostra dados sem custo.

## Lições do caminho

Problemas reais encontrados na construção do ambiente, e como foram resolvidos:

| Problema | Causa | Solução |
|---|---|---|
| A sessão do Colab estourou a RAM no ETL em pandas | Milhões de avaliações com texto carregadas de uma vez | Mudança para ELT: o tratamento passou a ser feito no BigQuery |
| `Array cannot have a null element` na carga | O BigQuery não aceita nulos dentro de `ARRAY` (`images.hi_res` tem nulos) | Carga com `enable_list_inference = False`; as listas ficam como `coluna.list[].element` |
| `Row group ordinal 32768 exceeds i16 max value` | Parquet com mais de 32.767 blocos (1.000 linhas por bloco) | Ingestão com blocos de 100 mil linhas (`batch_size=100_000`) |
