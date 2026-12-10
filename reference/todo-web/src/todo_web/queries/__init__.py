from pathlib import Path

from .loader import load_queries

QUERIES = load_queries(Path(__file__).parent)
