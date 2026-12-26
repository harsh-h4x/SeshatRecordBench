"""Exact evaluation of structured responses against synthetic incident gold labels."""
from .core import BenchmarkError, load_jsonl, score, validate

__all__ = ["BenchmarkError", "load_jsonl", "score", "validate"]
__version__ = "0.1.0"
