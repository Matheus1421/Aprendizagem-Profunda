# Aprendizagem-Profunda
O foco desse repositório é o desenvolvimento de um projeto da disciplina de Aprendizagem Profunda

## ETL — itens a tratar

Levantamento feito a partir da exploração inicial da categoria `All_Beauty` (`notebooks/exploração_inicial.ipynb`).

Legenda da evidência:
- **Confirmado**: aparece nas saídas de `head()`, `info()` ou `value_counts()` do notebook.
- **Verificar**: suspeita que ainda precisa ser checada com código.

### Extract

| # | O que fazer | Evidência | Status |
|---|---|---|---|
| E1 | Carregar avaliações (`raw_review_<Categoria>`) e metadados (`raw_meta_<Categoria>`) com `load_dataset` | Confirmado: funciona no notebook (`datasets<4`) | Feito |
| E2 | Converter `Dataset` → DataFrame com `.to_pandas()` | Confirmado: `df_reviews` com 701.528 linhas e `df_meta` com 112.590 linhas | Feito |
| E3 | Em categorias grandes, reduzir colunas (`.select_columns`) e linhas (`.filter`) **antes** do `.to_pandas()` | Os dados vão inteiros para a RAM no `.to_pandas()` | Pendente |

### Transform — metadados (`df_meta`)

| # | O que fazer | Evidência | Status |
|---|---|---|---|
| M1 | Converter `price` de texto para número (`"None"` → `NaN`) | Confirmado: `info()` mostra `price` como `str` com 112.590 preenchidos, mas o `head()` mostra `None` escrito como texto | Pendente |
| M2 | Checar se `price` tem outros formatos (faixas, símbolos) | Verificar: número de `NaN` após a conversão deve ser exatamente 94.886 | Pendente |
| M3 | Remover produtos sem preço | Confirmado: `value_counts()` mostra 94.886 `"None"` (~84%); sobram ~17,7 mil produtos com preço | Pendente |
| M4 | Descartar `bought_together`, `subtitle` e `author` | Confirmado: `info()` mostra `0 non-null` nas três | Pendente |
| M5 | Descartar ou resumir `images` e `videos` (ex.: nº de imagens, tem vídeo) | Confirmado: `head()` mostra dicionários de URLs | Pendente |
| M6 | Decidir sobre `features`, `description` e `categories` | Confirmado: `head()` mostra `[]` na maioria. Verificar: % de listas vazias | Pendente |
| M7 | Converter `details` de texto JSON para dicionário (se for extrair marca etc.) | Confirmado: `info()` mostra `str`; `head()` mostra `{"Brand": ...}` | Pendente |
| M8 | Descartar `main_category` se for constante | Verificar: `.unique()` | Pendente |
| M9 | Remover `parent_asin` duplicados | Verificar | Pendente |

### Transform — avaliações (`df_reviews`)

| # | O que fazer | Evidência | Status |
|---|---|---|---|
| R1 | Converter `timestamp` para data usando **milissegundos** | Confirmado: valores com 13 dígitos (ex.: `1588687728923`) | Pendente |
| R2 | Filtrar pelo período escolhido | Decisão de projeto: o preço foi coletado em 2023 | Pendente |
| R3 | Manter só avaliações de produtos com preço (após M3) | Depende de M3 | Pendente |
| R4 | Usar `parent_asin` como chave e descartar `asin` | Confirmado: `asin` ≠ `parent_asin` na linha 2 do `head()`; documentação do dataset manda usar `parent_asin` | Pendente |
| R5 | Descartar ou resumir `images` (ex.: tem foto) | Confirmado: `head()` mostra `[]` | Pendente |
| R6 | Remover avaliações duplicadas (`user_id` + `parent_asin` + `timestamp`) | Verificar | Pendente |
| R7 | Tratar `title` e `text` vazios | Verificar: `""` conta como preenchido no `info()` | Pendente |

### Load

| # | O que fazer | Evidência | Status |
|---|---|---|---|
| L1 | Salvar as tabelas limpas em Parquet em `data/processed/` | Evita reprocessar a cada reinício do kernel | Pendente |

### Ordem de execução

1. Limpar metadados, começando por `price` (M1–M3).
2. Filtrar avaliações por período e pelos produtos que sobraram (R2–R3).
3. Salvar em Parquet (L1).

A agregação das avaliações por produto (uma linha por produto) fica fora deste ETL e será definida junto com as variáveis do modelo.
