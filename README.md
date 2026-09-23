# Aprendizagem-Profunda
Esse repositório será utilizado para desenvolvimento do trabalho final da disciplina de Aprendizagem Profunda

## Extração dos dados
Podem ser ou baixados acessando a página https://cseweb.ucsd.edu/~jmcauley/datasets.html?fbclid=IwAR0AAvqd2YGYyOsFc9NyQiH59nGsyBoqyDf8QhMJPP5J8cOdbIuLjDuMLYg#amazon_reviews ou utilizando a biblioteca Hugginface datasets (Precisa ser versão menos que a 4.0, o requeriments do pojeto já está na 3.6 que é suficiente), usando o seguinte código: 

```python
import datasets
datasets.logging.set_verbosity_error()
dataset = load_dataset("McAuley-Lab/Amazon-Reviews-2023", "raw_review_All_Beauty", trust_remote_code=True)
```

## Tratamento dos dados
Analisando a saída dos dados em um primeiro momento, identifiquei a necessidade de tratamento dos dados para por explorar eles melhor, as tabelas abaixo por tabela mostram o que cada uma precisa que seja adequado.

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
