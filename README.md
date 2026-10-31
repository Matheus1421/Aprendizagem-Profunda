# Aprendizagem-Profunda

Repositório do trabalho final da disciplina de **Aprendizagem Profunda** (UNIRIO).

**Alunos:** Alexandre Vidal e Matheus Marques · **Professor:** Pedro Nuno

## Problema

Usar as avaliações de consumidores e os metadados de produtos da Amazon para **prever o preço do produto** (regressão), investigando como as avaliações influenciam o preço.

**Dataset:** [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/) (McAuley Lab, Hou et al., 2024): 571 M de avaliações e 48 M de itens em 33 categorias, de maio/1996 a setembro/2023. São duas tabelas por categoria:

- **reviews**: uma linha por avaliação (`rating`, `title`, `text`, `user_id`, `timestamp`, `helpful_vote`, `verified_purchase`...)
- **meta**: uma linha por produto (`title`, `price`, `average_rating`, `rating_number`, `features`, `description`, `store`, `details`...)

As duas se ligam pelo campo **`parent_asin`**.

## Ciclo do projeto

```mermaid
flowchart LR
    A["<b>Fonte de Dados</b><br/>Hugging Face<br/>McAuley-Lab/Amazon-Reviews-2023<br/>(reviews + meta por categoria)"]
    B["<b>ETL</b><br/>src/pipeline.py<br/>extrair → limpar → combinar"]
    C[("<b>Dados processados</b><br/>data/processed/*.parquet<br/>meta.parquet + reviews.parquet")]
    D["<b>Experimentos</b><br/>notebooks no Google Colab (GPU)"]
    E["<b>Resultados</b><br/>métricas, gráficos,<br/>relatório e apresentação"]

    A --> B --> C --> D --> E
```

| Etapa | Onde roda | Entrada | Saída |
|---|---|---|---|
| **Fonte de Dados** | Hugging Face Hub | — | arquivos brutos `raw_review_<Categoria>` e `raw_meta_<Categoria>` |
| **ETL** | `src/pipeline.py` | categorias escolhidas + período | `data/processed/meta.parquet` e `data/processed/reviews.parquet` |
| **Experimentos** | Google Colab | os Parquet processados | modelos treinados e métricas |
| **Resultados** | — | métricas dos experimentos | tabelas, gráficos, relatório e apresentação |

A ideia é que o ETL rode **uma vez** e entregue os dados prontos e leves (Parquet) para o Colab, de modo que os experimentos não precisem baixar nem limpar o dataset de novo a cada sessão.

### Detalhe do ETL (`src/pipeline.py`)

```mermaid
flowchart TD
    subgraph CAT["Para cada categoria escolhida"]
        M1["extract_meta"] --> M2["clean_price<br/>(M1–M3)"] --> M3["clean_meta<br/>(M4–M9)"]
        M3 -- "parent_asin com preço" --> R1["extract_reviews<br/>(filtra produtos e período)"]
        R1 --> R2["clean_reviews<br/>(R1, R4–R7)"]
    end
    M3 --> C1["combine(meta, key='parent_asin')"]
    R2 --> C2["combine(reviews)"]
    C1 --> S1[("meta.parquet")]
    C2 --> S2[("reviews.parquet")]
```

As duas tabelas ganham uma coluna `category` indicando a categoria de origem de cada linha.

## Escolha dos dados: grupos de categorias

Nos testes, **cerca de 80% (ou mais) dos produtos não têm preço** (`price` nulo ou `"None"`). Por isso uma única categoria pequena pode ficar com poucos exemplos válidos. A solução foi agrupar as 33 categorias em **6 grupos por afinidade de domínio**, juntando categorias em que o preço segue lógica parecida. **Um grupo é escolhido para os experimentos**, e dentro dele selecionamos as categorias que cabem nos recursos disponíveis.

| # | Grupo | Categorias | Itens | Reviews | Itens com preço (estim. ~20%) |
|---|---|---|---|---|---|
| 1 | **Moda e Acessórios** | Amazon_Fashion, Clothing_Shoes_and_Jewelry, Handmade_Products | 8,2 M | 69 M | ~1,6 M |
| 2 | **Beleza, Saúde e Consumo** | All_Beauty, Beauty_and_Personal_Care, Health_and_Personal_Care, Health_and_Household, Baby_Products, Grocery_and_Gourmet_Food | 2,8 M | 71 M | ~0,6 M |
| 3 | **Eletrônicos e Tecnologia** | Electronics, Cell_Phones_and_Accessories, Video_Games, Software | 3,1 M | 74 M | ~0,6 M |
| 4 | **Casa, Ferramentas e Automotivo** | Home_and_Kitchen, Appliances, Tools_and_Home_Improvement, Patio_Lawn_and_Garden, Industrial_and_Scientific, Automotive | 8,6 M | 138 M | ~1,7 M |
| 5 | **Lazer, Hobbies e Escritório** | Toys_and_Games, Sports_and_Outdoors, Arts_Crafts_and_Sewing, Musical_Instruments, Office_Products, Pet_Supplies | 4,7 M | 78 M | ~0,9 M |
| 6 | **Mídia e Entretenimento** | Books, Kindle_Store, CDs_and_Vinyl, Digital_Music, Movies_and_TV, Magazine_Subscriptions | 7,5 M | 77 M | ~1,5 M |

**Fora dos grupos:**
- `Gift_Cards`: o preço é o valor de face, sem relação com as avaliações.
- `Subscription_Boxes`: tem só 641 itens.
- `Unknown`: os itens não têm categoria nem metadados úteis.

**Observações para a escolha:**
- **Eletrônicos (3)** e **Beleza e Saúde (2)** são os candidatos mais promissores. O preço varia bastante e as avaliações costumam falar de qualidade e custo-benefício. Os dois grupos também têm categorias pequenas para prototipar rápido (Video_Games, Software, All_Beauty, Health_and_Personal_Care).
- **Moda (1)**: em `Amazon_Fashion`, ~94% dos produtos estão sem preço (775.859 de 826.108).
- **Mídia (6)**: o preço de livros, e-books e CDs é bastante padronizado e pouco ligado às avaliações.
- Os grupos são grandes demais para processar por inteiro. Dentro do grupo escolhido, usamos 2 ou 3 categorias ou uma amostra.

**Grupo escolhido:** _a definir_ (antes, verificar o % real de produtos com preço nos arquivos `meta` das categorias candidatas).

Números de itens e reviews tirados de [amazon-reviews-2023.github.io](https://amazon-reviews-2023.github.io/).

## Extração dos dados

Os dados podem ser baixados [pela página do McAuley Lab](https://cseweb.ucsd.edu/~jmcauley/datasets.html#amazon_reviews) ou pela biblioteca Hugging Face `datasets`. A biblioteca precisa estar em versão **anterior à 4.0**; o `requirements.txt` já fixa a 3.6.

```python
import datasets
from datasets import load_dataset

datasets.logging.set_verbosity_error()

reviews = load_dataset("McAuley-Lab/Amazon-Reviews-2023", "raw_review_All_Beauty", trust_remote_code=True)
meta = load_dataset("McAuley-Lab/Amazon-Reviews-2023", "raw_meta_All_Beauty", split="full", trust_remote_code=True)
```

## Tratamento dos dados

A primeira análise da saída dos dados mostrou o que precisa ser tratado em cada tabela. Os números de evidência abaixo vêm da categoria **All_Beauty**. Os códigos (M1, R1...) são referenciados nas docstrings de `src/pipeline.py`.

### Transform: metadados (`df_meta`)

| # | O que fazer | Evidência | Status |
|---|---|---|---|
| M1 | Converter `price` de texto para número (`"None"` → `NaN`) | Confirmado: `info()` mostra `price` como `str` com 112.590 preenchidos, mas o `head()` mostra `None` escrito como texto | Pendente |
| M2 | Checar se `price` tem outros formatos (faixas, símbolos) | Verificar: o número de `NaN` após a conversão deve ser exatamente 94.886 | Pendente |
| M3 | Remover produtos sem preço | Confirmado: `value_counts()` mostra 94.886 `"None"` (~84%); sobram ~17,7 mil produtos com preço | Pendente |
| M4 | Descartar `bought_together`, `subtitle` e `author` | Confirmado: `info()` mostra `0 non-null` nas três | Pendente |
| M5 | Descartar ou resumir `images` e `videos` (ex.: nº de imagens, tem vídeo) | Confirmado: `head()` mostra dicionários de URLs | Pendente |
| M6 | Decidir sobre `features`, `description` e `categories` | Confirmado: `head()` mostra `[]` na maioria. Verificar: % de listas vazias | Pendente |
| M7 | Converter `details` de texto JSON para dicionário (se for extrair marca etc.) | Confirmado: `info()` mostra `str`; `head()` mostra `{"Brand": ...}` | Pendente |
| M8 | Descartar `main_category` se for constante | Verificar: `.unique()` | Pendente |
| M9 | Remover `parent_asin` duplicados | Verificar | Pendente |

### Transform: avaliações (`df_reviews`)

| # | O que fazer | Evidência | Status |
|---|---|---|---|
| R1 | Converter `timestamp` para data usando **milissegundos** | Confirmado: valores com 13 dígitos (ex.: `1588687728923`) | Pendente |
| R2 | Filtrar pelo período escolhido | Decisão de projeto: o preço foi coletado em 2023 | Pendente |
| R3 | Manter só avaliações de produtos com preço (após M3) | Depende de M3 | Pendente |
| R4 | Usar `parent_asin` como chave e descartar `asin` | Confirmado: `asin` ≠ `parent_asin` na linha 2 do `head()`; a documentação do dataset manda usar `parent_asin` | Pendente |
| R5 | Descartar ou resumir `images` (ex.: tem foto) | Confirmado: `head()` mostra `[]` | Pendente |
| R6 | Remover avaliações duplicadas (`user_id` + `parent_asin` + `timestamp`) | Verificar | Pendente |
| R7 | Tratar `title` e `text` vazios | Verificar: `""` conta como preenchido no `info()` | Pendente |

### Load

| # | O que fazer | Status |
|---|---|---|
| L1 | Salvar `meta` e `reviews` combinados em Parquet em `data/processed/` | Pendente |

## Estrutura do repositório

```
Aprendizagem-Profunda/
├── data/
│   ├── raw/          # dados brutos (não versionado)
│   └── processed/    # saída do ETL em Parquet (não versionado)
├── notebooks/        # exploração e experimentos (Colab)
├── src/
│   └── pipeline.py   # ETL
├── requirements.txt
└── README.md
```
