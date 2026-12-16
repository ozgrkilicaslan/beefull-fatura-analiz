"""Toplu fatura hesaplama altyapısı."""
from .calculator import FaturaGirdisi, hesapla


def toplu_hesapla(faturalar: list[FaturaGirdisi]) -> list[dict]:
    return [hesapla(fatura) for fatura in faturalar]
