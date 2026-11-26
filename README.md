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
    C[("<b>Dados processados</b><br/>Hugging Face Hub<br/>(dataset privado do grupo)<br/>meta.parquet + reviews.parquet")]
    D["<b>Experimentos</b><br/>notebooks no Google Colab (GPU)<br/>pd.read_parquet('hf://...')"]
    E["<b>Resultados</b><br/>métricas, gráficos,<br/>relatório e apresentação"]

    A --> B -- "publish_to_hub" --> C --> D --> E
```

| Etapa | Onde roda | Entrada | Saída |
|---|---|---|---|
| **Fonte de Dados** | Hugging Face Hub (`McAuley-Lab/Amazon-Reviews-2023`) | — | arquivos brutos `raw_review_<Categoria>` e `raw_meta_<Categoria>` |
| **ETL** | `src/pipeline.py`, rodado uma vez no Colab pelo `notebooks/etl_colab.ipynb` (categorias pequenas também rodam no PC) | categorias escolhidas + período | `meta.parquet` e `reviews.parquet`, publicados no HF Hub |
| **Experimentos** | Google Colab | os Parquet lidos direto do HF Hub | modelos treinados e métricas |
| **Resultados** | — | métricas dos experimentos | tabelas, gráficos, relatório e apresentação |

O ETL roda **uma vez** e publica os dados prontos (Parquet) num **dataset privado no Hugging Face Hub**. Os notebooks de experimento só leem esses arquivos: não fazem clone do repositório, não montam o Google Drive e não refazem o ETL a cada sessão do Colab. Quando o tratamento mudar, basta rodar o pipeline de novo e publicar; o Hub guarda o histórico de versões.

### Usando os dados no Colab

```python
import pandas as pd

REPO = "hf://datasets/AP-UNIRIO-2026/amazon-reviews-processado"
meta = pd.read_parquet(f"{REPO}/meta.parquet")
reviews = pd.read_parquet(f"{REPO}/reviews.parquet")
```

### Configuração (uma vez só)

1. Criar uma conta em [huggingface.co](https://huggingface.co) e pedir para entrar na organização **[AP-UNIRIO-2026](https://huggingface.co/AP-UNIRIO-2026)**, dona do dataset privado `amazon-reviews-processado`.
2. Gerar um token em *Settings → Access Tokens*: tipo **Write** para quem roda o ETL e publica; tipo **Read** basta para o Colab.
3. **Onde o ETL roda:** no Colab, secret `HF_TOKEN` com token **Write**; no PC, `hf auth login` e colar o token.
4. **No Colab:** salvar o token em *Secrets* (ícone de chave) com o nome `HF_TOKEN` e liberar o acesso ao notebook. A biblioteca encontra o token sozinha.

### Persistência no Colab

O Colab perde tudo (memória, pacotes, arquivos em `/content`) ao fim da sessão. Por isso, **tudo o que for caro de recalcular é salvo fora dele**, também no HF Hub:

- **Entrada:** dados processados, num repositório de *dataset*, só leitura nos experimentos.
- **Saída:** checkpoints e pesos dos modelos, embeddings de texto e métricas, num repositório de *modelo*.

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
    S1 --> P["publish_to_hub<br/>(HF Hub, dataset privado)"]
    S2 --> P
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
- **Moda (1)**: a proporção de produtos com preço varia muito dentro do grupo. Em `Amazon_Fashion`, ~94% estão sem preço (775.859 de 826.108); já em `Handmade_Products`, usada no teste do pipeline, **59% têm preço** (ver [Resultados do ETL](#resultados-do-etl-handmade_products)).
- **Mídia (6)**: o preço de livros, e-books e CDs é bastante padronizado e pouco ligado às avaliações.
- Os grupos são grandes demais para processar por inteiro. Dentro do grupo escolhido, usamos 2 ou 3 categorias ou uma amostra.

**Grupo escolhido: 3 - Eletrônicos e Tecnologia**, com as quatro categorias: `Video_Games`, `Software`, `Cell_Phones_and_Accessories` e `Electronics`.

Para caber no Colab gratuito (e nos notebooks de experimento), o pipeline usa dois limites:

- no máximo **100 mil produtos com preço por categoria** (`MAX_PRODUCTS`), sorteados com semente fixa (`SEED = 42`, a mesma amostra a cada execução). Video_Games e Software entram inteiras; Cell_Phones e Electronics entram como amostra;
- no máximo **20 reviews por produto** (`MAX_REVIEWS_PER_PRODUCT`), as mais recentes do período, que são as mais próximas do preço coletado em 2023. Sem esse limite, produtos populares (com milhares de reviews) estouraram a RAM do Colab na primeira execução.

Números de itens e reviews tirados de [amazon-reviews-2023.github.io](https://amazon-reviews-2023.github.io/).

## Como rodar o pipeline

As configurações ficam no topo de `src/pipeline.py`: `CATEGORIES`, `START_DATE`, `END_DATE` e `MAX_PRODUCTS`.

### No Colab (grupo 3)

Cell_Phones e Electronics somam dezenas de GB de dados brutos, então o ETL do grupo 3 roda no Colab:

1. Fazer `git push` do `src/pipeline.py` (o Colab clona o repositório).
2. Abrir `notebooks/etl_colab.ipynb` no Colab, com ambiente **CPU**.
3. Criar o secret `HF_TOKEN` (token **Write**) e, se o repositório for privado, `GITHUB_TOKEN`.
4. Rodar todas as células. O notebook apaga os arquivos brutos depois de cada categoria (`clear_cache=True`), publica no Hub, confere os dados publicados e marca a versão como `grupo3-v1`.
5. Cada categoria é salva em `/content/processed/parts/` assim que termina. Se a sessão cair, basta rodar de novo: as categorias já salvas são puladas.

### No PC (categorias pequenas)

1. Deixar em `CATEGORIES` só categorias pequenas (ex.: Video_Games, Software).
2. Na raiz do repositório, com o ambiente virtual ativo:

```bash
.venv\Scripts\activate      # Windows
python src/pipeline.py
```

3. Saída: `data/processed/meta.parquet` e `data/processed/reviews.parquet`, publicados em seguida no dataset privado [`AP-UNIRIO-2026/amazon-reviews-processado`](https://huggingface.co/datasets/AP-UNIRIO-2026/amazon-reviews-processado) (requer `hf auth login` com token de escrita).

Os dados vêm da biblioteca Hugging Face `datasets`, que precisa estar em versão **anterior à 4.0** (o `requirements.txt` fixa a 3.6; o notebook instala a 3.6 no Colab). Os arquivos brutos ficam no cache da biblioteca (`~/.cache/huggingface`), não no repositório. Também podem ser baixados [pela página do McAuley Lab](https://cseweb.ucsd.edu/~jmcauley/datasets.html#amazon_reviews).

## Tratamento dos dados

Os códigos (M1, R1...) são referenciados nas docstrings de `src/pipeline.py`.

### Transform: metadados (`clean_price` e `clean_meta`)

| # | O que fazer | Como o pipeline trata | Status |
|---|---|---|---|
| M1 | Converter `price` de texto para número | `pd.to_numeric(..., errors="coerce")`: `"None"`, vazio e nulo viram `NaN` | Feito |
| M2 | Checar outros formatos de `price` (faixas, símbolos) | Valores não numéricos que não sejam `"None"`/vazio geram um aviso no log com exemplos | Feito |
| M3 | Remover produtos sem preço | Mantém só `price > 0` | Feito |
| M4 | Descartar `bought_together`, `subtitle` e `author` | Removidas (100% vazias) | Feito |
| M5 | Resumir `images` e `videos` | Viram as contagens `n_images` e `n_videos` | Feito |
| M6 | Tratar `features`, `description` e `categories` | Listas viram texto; `categories` vira `"A > B > C"`. O log mostra a % de vazios | Feito |
| M7 | Extrair informação de `details` (JSON) | Extrai `brand` e `date_first_available`; o texto original é mantido | Feito |
| M8 | Descartar `main_category` se for constante | Removida só se 100% constante | Feito |
| M9 | Remover `parent_asin` duplicados | Mantém a primeira ocorrência | Feito |

Antes do M1, ainda no formato do Hugging Face, a `extract_meta` descarta produtos sem preço informado e, se a categoria passar de `MAX_PRODUCTS` produtos com preço, sorteia a amostra. Assim as categorias grandes não estouram a memória.

### Transform: avaliações (`extract_reviews` e `clean_reviews`)

| # | O que fazer | Como o pipeline trata | Status |
|---|---|---|---|
| R1 | Converter `timestamp` (milissegundos) para data | Nova coluna `date`; `timestamp` é removido | Feito |
| R2 | Filtrar pelo período | Na extração, entre `START_DATE` e `END_DATE` (último dia inteiro incluído) | Feito |
| R3 | Manter só reviews de produtos com preço | Na extração, pelos `parent_asin` que sobraram após M3 | Feito |
| R4 | Usar `parent_asin` como chave | `asin` é removido | Feito |
| R5 | Resumir `images` | Vira a contagem `n_images` | Feito |
| R6 | Remover duplicatas (`user_id` + `parent_asin` + `timestamp`) | `drop_duplicates` nessas três colunas | Feito |
| R7 | Tratar `title` e `text` vazios | Remove reviews sem título **e** sem texto | Feito |

R2 e R3 acontecem ainda no formato do Hugging Face, antes da conversão para pandas: as reviews descartadas nunca ocupam memória como DataFrame.

### Load

| # | O que fazer | Status |
|---|---|---|
| L1 | Salvar `meta` e `reviews` combinados em Parquet em `data/processed/` | Feito |
| L2 | Publicar os Parquet num dataset privado no Hugging Face Hub (`publish_to_hub`) | Implementado; primeira publicação (grupo 3) pelo `notebooks/etl_colab.ipynb` |

## Resultados do ETL: Handmade_Products

Primeira execução completa do pipeline (período 2020-01-01 a 2023-12-31), usada só para validar o ETL antes da escolha do grupo. Os números do grupo 3 entram aqui depois da execução no Colab.

| Métrica | Valor |
|---|---|
| Produtos na categoria | 164.817 |
| Produtos com preço válido | **97.648 (59,2%)** |
| Reviews na categoria | 664.162 |
| Reviews de produtos com preço, no período | 322.238 (48,5%) |
| Reviews após a limpeza | **318.548** (3.690 duplicadas removidas) |
| Produtos com preço que têm ao menos uma review no período | 72,5% |
| Arquivos gerados | `meta.parquet` (56 MB) e `reviews.parquet` (43 MB) |
| Tempo de execução | ~2 min (incluindo o download) |

**Observações para os experimentos:**
- **Preço (alvo) muito assimétrico:** mediana de US$ 19,99 e 99% dos produtos até US$ 240, mas com extremos de US$ 0,01 e US$ 100.000. Prever o **logaritmo do preço** e cortar outliers são decisões que ficam para os experimentos (não para o ETL), para permitir testar cortes diferentes.
- **Notas concentradas:** 77% das reviews são 5 estrelas. A nota sozinha varia pouco, então o **texto** das reviews tende a carregar mais informação.
- **Poucas reviews por produto:** mediana de 1 review por produto no período (90% têm até 8).
- **Texto dos produtos:** `features` vazio em 39,5% e `description` vazio em 15,4% dos produtos; `title` sempre presente.
- **Marca:** quase inexistente em Handmade (35 produtos). O papel da marca é da `store`, preenchida em 99,8% dos produtos (5.204 lojas).
- **Data de lançamento** (`date_first_available`): disponível em 96,6% dos produtos, de 2006 a 2023. Permite calcular a idade do produto.
- **`main_category`:** 99,97% "Handmade" (31 exceções), por isso não foi removida.

## Estrutura do repositório

```
Aprendizagem-Profunda/
├── data/
│   └── processed/    # saída do ETL em Parquet (não versionado; publicada no HF Hub)
├── notebooks/
│   ├── etl_colab.ipynb              # via HF: ETL do grupo 3 no Colab, publica no HF Hub
│   ├── gcp_01_ingestao_bronze.ipynb # via GCP: bruto das 4 categorias → Cloud Storage (bronze)
│   ├── gcp_02_bronze_bigquery.ipynb # via GCP: bronze no BigQuery (amazon_bronze)
│   └── exploração_inicial.ipynb
├── src/
│   └── pipeline.py   # ETL
├── requirements.txt
└── README.md
```
