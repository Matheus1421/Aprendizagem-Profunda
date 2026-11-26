# Regras de tratamento dos dados

Este documento descreve, regra a regra, como o dado bruto (**bronze**) vira o dado limpo (**silver**) e as tabelas de
consumo (**gold**). Todas as transformações estão nos arquivos SQL desta pasta e rodam no BigQuery, no projeto
`ap-unirio-2026`.

## Ordem de execução

Cada tabela depende das anteriores, por isso os arquivos são numerados:

| Arquivo | Cria | Lê de |
|---|---|---|
| `01_silver_meta.sql` | `amazon_silver.meta` | `amazon_bronze.meta_raw` |
| `02_silver_reviews.sql` | `amazon_silver.reviews` | `amazon_bronze.reviews_raw`, `amazon_silver.meta` |
| `03_gold_features_produto.sql` | `amazon_gold.features_produto` | `amazon_silver.meta`, `amazon_silver.reviews` |
| `04_gold_textos_produto.sql` | `amazon_gold.textos_produto` | `amazon_silver.meta`, `amazon_silver.reviews` |
| `05_gold_perfil_categorias.sql` | `amazon_gold.perfil_categorias` | `amazon_gold.features_produto`, `amazon_silver.reviews` |

Todos usam `CREATE OR REPLACE TABLE`: rodar de novo recria a tabela a partir do zero, sem duplicar nada. Depois de cada
camada, rode as conferências de `checks/`, que trazem os números esperados.

## Bronze: o ponto de partida

O bronze é o bruto das quatro categorias, exatamente como veio da fonte, convertido para Parquet. Ele é carregado pelos
notebooks de `notebooks/dados/`. Duas características do bronze afetam o SQL:

- **As listas ficam no formato `coluna.list[].element`.** O BigQuery não aceita elementos nulos dentro de um `ARRAY`, e
  algumas listas têm nulos (por exemplo, `images.hi_res`). Por isso a carga é feita sem inferência de listas, e cada lista é
  um array de registros: `features.list` é o array, e o texto de cada item fica em `.element`.
- **Os tipos são os originais:** `price` é texto (com valores como `"None"`), `details` é um texto JSON e `timestamp` é um
  inteiro em milissegundos.

## Silver: produtos (`01_silver_meta.sql`)

| Regra | O que faz | Como (SQL) |
|---|---|---|
| M1 | Converte o preço para número | `SAFE_CAST(TRIM(price) AS FLOAT64)`: textos como `"None"` ou `"from 5.95"` viram nulo, sem erro |
| M3 | Mantém só produtos com preço válido | `WHERE price > 0` |
| M4 | Descarta colunas vazias | `bought_together`, `subtitle` e `author` não são selecionadas |
| M5 | Resume imagens e vídeos em contagens | `ARRAY_LENGTH(images.large.list)`, `ARRAY_LENGTH(videos.url.list)` |
| M6 | Transforma listas de texto em uma string | `UNNEST` + `STRING_AGG ... ORDER BY` (preserva a ordem); `categories` usa `" > "` como separador |
| M7 | Extrai campos do JSON `details` | `JSON_VALUE` para a marca (`brand`) e a data de lançamento (`date_first_available`) |
| M9 | Mantém um produto por `parent_asin` | `QUALIFY ROW_NUMBER() OVER (PARTITION BY parent_asin ...) = 1` |
| Amostra | Até 100 mil produtos com preço por categoria | `ROW_NUMBER() OVER (PARTITION BY category ORDER BY FARM_FINGERPRINT(parent_asin)) <= 100000` |

**Sobre a amostra:** o `FARM_FINGERPRINT` transforma cada `parent_asin` num número "embaralhado", mas sempre o mesmo para o
mesmo produto. Ordenar por ele e pegar os primeiros é um sorteio **reproduzível**: rodar de novo devolve a mesma amostra.
Video_Games e Software têm menos de 100 mil produtos com preço e entram inteiras.

## Silver: avaliações (`02_silver_reviews.sql`)

| Regra | O que faz | Como (SQL) |
|---|---|---|
| R1 | Converte o timestamp em data | `TIMESTAMP_MILLIS(timestamp)` |
| R2 | Mantém só avaliações de 2020 a 2023 | `>= TIMESTAMP '2020-01-01'` e `< TIMESTAMP '2024-01-01'` (inclui o dia 31/12/2023 inteiro) |
| R3 | Mantém só avaliações de produtos da silver | `JOIN amazon_silver.meta USING (parent_asin)` |
| R4 | Usa `parent_asin` como chave | `asin` (a variação do produto) não é selecionado |
| R5 | Resume as fotos da avaliação em contagem | `ARRAY_LENGTH(images.list)` |
| R6 | Remove avaliações duplicadas | Uma linha por `user_id` + `parent_asin` + `timestamp` |
| R7 | Trata título e texto vazios | `TRIM(COALESCE(...))`; remove avaliações sem título **e** sem texto |
| Limite | Até 20 avaliações por produto | As mais recentes: `ROW_NUMBER() OVER (PARTITION BY parent_asin ORDER BY timestamp DESC) <= 20` |

**Por que 2020 a 2023:** o preço do dataset foi coletado em 2023. Avaliações antigas podem se referir a outro preço ou a
outra versão do produto.

**Por que o limite de 20:** produtos populares têm milhares de avaliações. Sem limite, eles dominariam os dados e a tabela
não caberia na memória do Colab nos experimentos.

## Gold: tabelas de consumo

### `features_produto` (redes densas)

Uma linha por produto, só com números e **sem valores nulos**. Quando uma informação não existe, o valor vira 0 e uma
coluna de sinalização (`tem_*`) indica a ausência.

| Grupo | Colunas |
|---|---|
| Identificação e alvo | `parent_asin`, `category`, `split_hash`, `price`, `log_price` |
| Produto | `average_rating`, `rating_number`, `n_images`, `n_videos`, `tem_idade`, `idade_dias`, `tem_marca`, `palavras_titulo`, `palavras_features`, `palavras_descricao`, `loja_n_produtos` |
| Avaliações | `tem_review`, `n_reviews`, `nota_media`, `nota_desvio`, `frac_nota_5`, `frac_nota_1`, `nota_ponderada_util`, `frac_verificadas`, `frac_com_foto`, `palavras_por_review`, `votos_uteis`, `dias_desde_ultima_review` |

- `idade_dias` e `dias_desde_ultima_review` são contados até 30/09/2023, o fim da coleta do dataset.
- `nota_ponderada_util` dá mais peso às avaliações com votos de "útil"; sem votos, usa a nota média.
- `loja_n_produtos` é quantos produtos a loja tem na silver.

### `textos_produto` (CNN 1D e LSTM)

Uma linha por produto, com o texto pronto para tokenizar:

- `texto_produto`: título e características do produto;
- `texto_reviews`: até 7 avaliações mais recentes (a média por produto na silver é 7,1), no formato `título. texto`,
  separadas por `" || "`;
- `log_price`, `split_hash`, `n_reviews_texto` e `tem_review`.

### `perfil_categorias` (análise exploratória)

Uma linha por categoria: contagens, percentis do preço (mínimo, p01, mediana, p99, máximo), média e desvio do `log_price`,
distribuição das notas e tamanho dos textos (`palavras_p95` orienta o tamanho máximo das sequências na tokenização).

### A divisão entre treino e teste: `split_hash`

As tabelas `features_produto` e `textos_produto` têm a coluna `split_hash`, um número de 0 a 99 calculado a partir do
`parent_asin` com a mesma fórmula nas duas. Assim, todos os experimentos usam exatamente a mesma divisão:

| Divisão | Treino | Teste |
|---|---|---|
| 80/20 | `split_hash < 80` | `split_hash >= 80` |
| 65/35 | `split_hash < 65` | `split_hash >= 65` |
| Validação cruzada, 10 folds | fold = `split_hash % 10` | |

O cálculo usa um "sal" (`'-split'`) diferente do sorteio da amostra, para que a divisão não dependa de quais produtos foram
sorteados.
