from pathlib import Path
import pandas as pd

DATASET_REPO = "McAuley-Lab/Amazon-Reviews-2023"

CATEGORIES: list[str] = [
    # ex.: "All_Beauty", "Sports_and_Outdoors", "Baby_Products"
]

START_DATE = "2020-01-01"  
END_DATE = "2023-12-31"    

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"

def extract_meta(category: str, columns: list[str] | None = None) -> pd.DataFrame:
    raise NotImplementedError


def extract_reviews( category: str, parent_asins: set[str], start_date: str, end_date: str,) -> pd.DataFrame:
    raise NotImplementedError

def clean_price(df_meta: pd.DataFrame) -> pd.DataFrame:
    """Converte `price` para número e remove produtos sem preço. [M1, M2, M3]"""
    raise NotImplementedError


def clean_meta(df_meta: pd.DataFrame) -> pd.DataFrame:
    """Remove/transforma as demais colunas dos metadados. [M4-M9]"""
    raise NotImplementedError

def clean_reviews(df_reviews: pd.DataFrame) -> pd.DataFrame:
    """Converte timestamp, descarta colunas e remove duplicatas/vazios. [R1, R4-R7]"""
    raise NotImplementedError

def process_category( category: str, start_date: str, end_date: str,) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Roda o ETL completo de UMA categoria e devolve (meta, reviews).

    Deve adicionar uma coluna `category` nas duas tabelas, para saber
    de onde cada linha veio depois da combinação.
    """
    raise NotImplementedError


def combine(dfs: list[pd.DataFrame], key: str | None = None) -> pd.DataFrame:
    """Concatena os DataFrames de várias categorias.

    Se `key` for informado (ex.: "parent_asin"), remove duplicatas por essa
    chave - um mesmo produto pode aparecer em mais de uma categoria.
    """
    raise NotImplementedError

def save_parquet(df: pd.DataFrame, path: Path) -> None:
    """Salva o DataFrame em Parquet, criando a pasta se necessário. [L1]"""
    raise NotImplementedError


def run_pipeline(categories: list[str], start_date: str, end_date: str, output_dir: Path, ) -> None:
    """Executa o ETL para todas as categorias e salva meta e reviews combinados."""
    raise NotImplementedError


if __name__ == "__main__":
    run_pipeline(CATEGORIES, START_DATE, END_DATE, PROCESSED_DIR)
