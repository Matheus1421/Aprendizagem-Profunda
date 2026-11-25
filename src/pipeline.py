import gc
import json
import logging
import random
import shutil
import datasets
import pandas as pd
from datasets import load_dataset
from pathlib import Path
from huggingface_hub import HfApi
from huggingface_hub.constants import HF_HUB_CACHE

logger = logging.getLogger(__name__)
datasets.logging.set_verbosity_error()
logging.getLogger("httpx").setLevel(logging.WARNING)  # esconde as linhas "HTTP Request" do log

DATASET_REPO = "McAuley-Lab/Amazon-Reviews-2023"
# Grupo 3 - Eletrônicos e Tecnologia (escolhido pelo grupo). As pequenas vêm
# primeiro: se algo falhar, falha cedo. Cell_Phones e Electronics são grandes
# (dezenas de GB): rodar pelo notebook notebooks/etl_colab.ipynb, não no PC.
CATEGORIES: list[str] = [
    "Video_Games",
    "Software",
    "Cell_Phones_and_Accessories",
    "Electronics",
]
START_DATE = "2020-01-01"  
END_DATE = "2023-12-31"    
HF_REPO_ID = "AP-UNIRIO-2026/amazon-reviews-processado"  # dataset privado da organização no HF Hub
# Máximo de produtos COM PREÇO por categoria (sorteados). Mantém o resultado
# dentro da memória do Colab; categorias menores que o limite entram inteiras.
MAX_PRODUCTS: int | None = 100_000
SEED = 42  # semente do sorteio: a mesma amostra a cada execução
PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

def _has_price_text(prices: list) -> list[bool]:
    """Pré-filtro barato de preço, ainda no formato do Hugging Face (a conversão de verdade é na clean_price)."""
    return [p is not None and str(p).strip() not in ("", "None", "nan") for p in prices]


def extract_meta(category: str, columns: list[str] | None = None, max_products: int | None = None, seed: int = SEED,) -> pd.DataFrame:
    """Baixa os metadados de uma categoria do Hugging Face e devolve como DataFrame.

    Só produtos com preço informado chegam ao pandas. Se `max_products` for
    informado e a categoria tiver mais produtos com preço que isso, sorteia
    `max_products` deles (sempre a mesma amostra para a mesma `seed`).
    """
    config_name = f"raw_meta_{category}"
    logger.info("%s: extraindo metadados (%s)...", category, config_name)

    dataset = load_dataset(
        DATASET_REPO,
        config_name,
        split="full",
        trust_remote_code=True,
    )

    total = len(dataset)

    # Descarta quem não tem preço antes do pandas: em categorias grandes,
    # carregar tudo estouraria a memória.
    dataset = dataset.filter(_has_price_text, input_columns=["price"], batched=True)
    with_price = len(dataset)

    if max_products is not None and with_price > max_products:
        indices = sorted(random.Random(seed).sample(range(with_price), max_products))
        dataset = dataset.select(indices)

    if columns is not None:
        dataset = dataset.select_columns(columns)

    df_meta = dataset.to_pandas()

    logger.info(
        "%s: %d produtos na categoria, %d com preço informado (%.1f%%); %d extraídos%s.",
        category, total, with_price, 100 * with_price / total, len(df_meta),
        " (amostra)" if len(df_meta) < with_price else "",
    )
    return df_meta
    

def extract_reviews( category: str, parent_asins: set[str], start_date: str, end_date: str,) -> pd.DataFrame:
    """Baixa as reviews de uma categoria, mantendo só as dos produtos em `parent_asins`
    feitas entre `start_date` e `end_date` (inclusive). [R2, R3]"""
    config_name = f"raw_review_{category}"
    logger.info("%s: extraindo reviews (%s)...", category, config_name)

    dataset = load_dataset(
        DATASET_REPO,
        config_name,
        split="full",
        trust_remote_code=True,
    )
    total = len(dataset)

    # O timestamp das reviews está em milissegundos (R1), então as datas do
    # período também são convertidas para milissegundos antes da comparação.
    # O fim é exclusivo no dia seguinte, para incluir o END_DATE inteiro.
    start_ms = int(pd.Timestamp(start_date).timestamp() * 1000)
    end_ms = int((pd.Timestamp(end_date) + pd.Timedelta(days=1)).timestamp() * 1000)

    def keep(asins: list[str], timestamps: list[int]) -> list[bool]:
        return [
            asin in parent_asins and start_ms <= ts < end_ms
            for asin, ts in zip(asins, timestamps)
        ]

    # Filtra ainda no formato do Hugging Face, antes do pandas: as reviews
    # descartadas nunca chegam à memória como DataFrame.
    dataset = dataset.filter(
        keep,
        input_columns=["parent_asin", "timestamp"],
        batched=True,
    )

    df_reviews = dataset.to_pandas()

    logger.info(
        "%s: %d de %d reviews mantidas (%.1f%%) - produtos com preço e período %s a %s.",
        category, len(df_reviews), total, 100 * len(df_reviews) / total, start_date, end_date,
    )
    return df_reviews

def clean_price(df_meta: pd.DataFrame) -> pd.DataFrame:
    """Converte `price` para número e remove produtos sem preço. [M1, M2, M3]"""
    total = len(df_meta)
    price_text = df_meta["price"].astype("string").str.strip()

    # M1: texto -> número. Tudo o que não for número vira NaN.
    price = pd.to_numeric(price_text, errors="coerce")

    # M2: além de "None" e vazio, apareceu algum outro formato (faixa, símbolo)?
    # Esses também viram NaN; o aviso mostra exemplos para decidirmos se vale tratar.
    missing_markers = {"None", "", "nan"}
    unexpected = price_text[price.isna() & price_text.notna() & ~price_text.isin(missing_markers)]
    if not unexpected.empty:
        logger.warning(
            "%d preços em formato inesperado viraram NaN. Exemplos: %s",
            len(unexpected), unexpected.unique()[:5].tolist(),
        )

    # M3: remove produtos sem preço ou com preço zerado/negativo.
    valid = price.notna() & (price > 0)
    df_clean = df_meta.loc[valid].copy()
    df_clean["price"] = price[valid].astype("float64")

    logger.info(
        "Preço: %d de %d produtos com preço válido (%.1f%%); %d removidos.",
        len(df_clean), total, 100 * len(df_clean) / total, total - len(df_clean),
    )
    return df_clean


def _count_items(value) -> int:
    """Conta itens de uma lista, ou de um dicionário de listas (formato de `images` e `videos`)."""
    if isinstance(value, dict):
        return max((len(v) for v in value.values() if v is not None), default=0)
    if value is None or isinstance(value, float):  # None ou NaN
        return 0
    return len(value)


def _join_text(value, sep: str = " ") -> str:
    """Junta uma lista de textos numa string só (lista vazia ou nula vira "")."""
    if value is None or isinstance(value, float):
        return ""
    return sep.join(str(v).strip() for v in value if v is not None and str(v).strip())


def _parse_details(text) -> dict:
    """Converte o texto JSON de `details` em dicionário (texto inválido vira {})."""
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def clean_meta(df_meta: pd.DataFrame) -> pd.DataFrame:
    """Remove/transforma as demais colunas dos metadados. [M4-M9]"""
    df = df_meta.copy()

    # M4: colunas vazias no dataset (0 non-null).
    df = df.drop(columns=["bought_together", "subtitle", "author"], errors="ignore")

    # M5: images e videos são dicionários de URLs; guardamos só as contagens.
    if "images" in df:
        df["n_images"] = df["images"].map(_count_items)
    if "videos" in df:
        df["n_videos"] = df["videos"].map(_count_items)
    df = df.drop(columns=["images", "videos"], errors="ignore")

    # M6: listas de texto viram uma string cada (prontas para modelos de texto).
    for col, sep in [("features", " "), ("description", " "), ("categories", " > ")]:
        if col in df:
            df[col] = df[col].map(lambda v: _join_text(v, sep))
            empty_pct = 100 * (df[col] == "").mean()
            logger.info("Meta: %s vazio em %.1f%% dos produtos.", col, empty_pct)

    # M7: details é um texto JSON; extraímos campos úteis e mantemos o texto original.
    if "details" in df:
        details = df["details"].map(_parse_details)
        # Marca: quase vazia em Handmade (lá o papel é da `store`), mas útil em outras categorias.
        df["brand"] = details.map(lambda d: d.get("Brand")).astype("string")
        # Data em que o produto entrou na Amazon (ex.: "July 30, 2017") -> idade do produto.
        df["date_first_available"] = pd.to_datetime(
            details.map(lambda d: d.get("Date First Available")),
            format="%B %d, %Y",
            errors="coerce",
        )
        logger.info(
            "Meta: marca em %.1f%% e data de lançamento em %.1f%% dos produtos.",
            100 * df["brand"].notna().mean(),
            100 * df["date_first_available"].notna().mean(),
        )

    # M8: main_category constante não carrega informação.
    if "main_category" in df and df["main_category"].nunique(dropna=False) <= 1:
        logger.info("Meta: main_category é constante (%s) e foi removida.", df["main_category"].iloc[0] if len(df) else "-")
        df = df.drop(columns=["main_category"])

    # M9: um produto por parent_asin.
    before = len(df)
    df = df.drop_duplicates(subset="parent_asin", keep="first").reset_index(drop=True)
    if len(df) < before:
        logger.info("Meta: %d parent_asin duplicados removidos.", before - len(df))

    logger.info("Meta: %d produtos e %d colunas após a limpeza: %s", len(df), df.shape[1], list(df.columns))
    return df

def clean_reviews(df_reviews: pd.DataFrame) -> pd.DataFrame:
    """Converte timestamp, descarta colunas e remove duplicatas/vazios. [R1, R4-R7]"""
    df = df_reviews.copy()
    total = len(df)

    # R6: a mesma pessoa avaliando o mesmo produto no mesmo instante é duplicata.
    df = df.drop_duplicates(subset=["user_id", "parent_asin", "timestamp"])
    n_dup = total - len(df)

    # R1: timestamp em milissegundos -> data.
    df["date"] = pd.to_datetime(df["timestamp"], unit="ms")

    # R5: das fotos, guardamos só a quantidade.
    if "images" in df:
        df["n_images"] = df["images"].map(_count_items)

    # R4: parent_asin é a chave; asin (variação do produto) sai.
    df = df.drop(columns=["asin", "images", "timestamp"], errors="ignore")

    # R7: "" conta como preenchido no info(); removemos reviews sem título e sem texto.
    for col in ["title", "text"]:
        df[col] = df[col].fillna("").astype("string").str.strip()
    no_content = (df["title"] == "") & (df["text"] == "")
    df = df.loc[~no_content].reset_index(drop=True)

    logger.info(
        "Reviews: %d de %d mantidas (%d duplicadas, %d sem título nem texto).",
        len(df), total, n_dup, int(no_content.sum()),
    )
    return df


def process_category( category: str, start_date: str, end_date: str, max_products: int | None = None,) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Roda o ETL completo de UMA categoria e devolve (meta, reviews).

    Adiciona uma coluna `category` nas duas tabelas, para saber
    de onde cada linha veio depois da combinação.
    """
    logger.info("===== %s =====", category)

    df_meta = extract_meta(category, max_products=max_products)
    df_meta = clean_price(df_meta)
    df_meta = clean_meta(df_meta)

    # A ligação entre as tabelas: só reviews de produtos que têm preço (R3).
    parent_asins = set(df_meta["parent_asin"])
    df_reviews = extract_reviews(category, parent_asins, start_date, end_date)
    df_reviews = clean_reviews(df_reviews)

    with_reviews = df_meta["parent_asin"].isin(df_reviews["parent_asin"]).mean()
    logger.info("%s: %.1f%% dos produtos com preço têm reviews no período.", category, 100 * with_reviews)

    df_meta["category"] = category
    df_reviews["category"] = category
    return df_meta, df_reviews


def combine(dfs: list[pd.DataFrame], key: str | None = None) -> pd.DataFrame:
    """Concatena os DataFrames de várias categorias.

    Se `key` for informado (ex.: "parent_asin"), remove duplicatas por essa
    chave - um mesmo produto pode aparecer em mais de uma categoria.
    """
    df = pd.concat(dfs, ignore_index=True)
    if key is not None:
        before = len(df)
        df = df.drop_duplicates(subset=key, keep="first").reset_index(drop=True)
        if len(df) < before:
            logger.info("Combine: %d linhas duplicadas por %s removidas.", before - len(df), key)
    return df


def save_parquet(df: pd.DataFrame, path: Path) -> None:
    """Salva o DataFrame em Parquet, criando a pasta se necessário. [L1]"""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    size_mb = path.stat().st_size / 1024**2
    logger.info("Salvo: %s (%d linhas, %.1f MB)", path, len(df), size_mb)


def publish_to_hub(output_dir: Path, repo_id: str) -> None:
    """Publica os Parquet de `output_dir` num dataset privado do Hugging Face Hub. [L2]"""
    api = HfApi()
    api.create_repo(repo_id, repo_type="dataset", private=True, exist_ok=True)
    api.upload_folder(
        folder_path=output_dir,
        repo_id=repo_id,
        repo_type="dataset",
        allow_patterns="*.parquet",
        commit_message="Atualiza dados processados pelo pipeline",
    )
    logger.info("Publicado em https://huggingface.co/datasets/%s", repo_id)


def clear_hf_cache() -> None:
    """Apaga o cache do Amazon Reviews 2023 (download bruto e Arrow) para liberar disco.

    Pensado para o Colab, entre uma categoria e outra. No PC, só use se não se
    importar em baixar tudo de novo na próxima execução.
    """
    gc.collect()  # fecha arquivos Arrow que ainda estejam abertos
    targets = [Path(HF_HUB_CACHE) / "datasets--McAuley-Lab--Amazon-Reviews-2023"]
    datasets_cache = Path(datasets.config.HF_DATASETS_CACHE)
    if datasets_cache.exists():
        targets += [d for d in datasets_cache.iterdir() if "mcauley" in d.name.lower()]
        targets.append(datasets_cache / "downloads")
    freed = 0
    for target in targets:
        if target.exists():
            freed += sum(f.stat().st_size for f in target.rglob("*") if f.is_file())
            shutil.rmtree(target, ignore_errors=True)
    logger.info("Cache do Hugging Face limpo (%.1f GB liberados).", freed / 1024**3)


def run_pipeline(categories: list[str], start_date: str, end_date: str, output_dir: Path, repo_id: str | None = None, max_products: int | None = None, clear_cache: bool = False,) -> None:
    """Executa o ETL para todas as categorias, salva meta e reviews combinados
    e, se `repo_id` for informado, publica no Hugging Face Hub.

    `max_products` limita os produtos com preço por categoria; `clear_cache`
    apaga o cache bruto depois de cada categoria (use no Colab).
    """
    if not categories:
        raise ValueError("Nenhuma categoria informada em CATEGORIES.")

    metas, reviews = [], []
    for category in categories:
        df_meta, df_reviews = process_category(category, start_date, end_date, max_products)
        metas.append(df_meta)
        reviews.append(df_reviews)
        if clear_cache:
            clear_hf_cache()

    df_meta = combine(metas, key="parent_asin")
    df_reviews = combine(reviews)

    save_parquet(df_meta, output_dir / "meta.parquet")
    save_parquet(df_reviews, output_dir / "reviews.parquet")

    if repo_id:
        publish_to_hub(output_dir, repo_id)
    else:
        logger.info("HF_REPO_ID não definido: dados salvos só localmente em %s", output_dir)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

    # Enquanto o repositório do Hub não existir, o pipeline só salva localmente.
    repo_id = None if HF_REPO_ID.startswith("<") else HF_REPO_ID
    run_pipeline(CATEGORIES, START_DATE, END_DATE, PROCESSED_DIR, repo_id, MAX_PRODUCTS)
