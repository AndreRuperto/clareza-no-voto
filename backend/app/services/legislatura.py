"""Datas das legislaturas da Câmara e do Senado, num lugar só (ADR 011).

A legislatura muda em 1º de fevereiro, a cada quatro anos: a 57ª vai de 01/02/2023 a 31/01/2027,
a 58ª de 01/02/2027 a 31/01/2031.
"""
from dataclasses import dataclass
from datetime import date

NUMERO_BASE = 57
ANO_BASE = 2023
DURACAO_ANOS = 4


@dataclass(frozen=True)
class Legislatura:
    numero: int
    inicio: date
    fim: date


def legislatura(numero: int) -> Legislatura:
    ano = ANO_BASE + (numero - NUMERO_BASE) * DURACAO_ANOS
    return Legislatura(numero, date(ano, 2, 1), date(ano + DURACAO_ANOS, 1, 31))


def legislatura_em(dia: date) -> Legislatura:
    """Legislatura em curso no dia. Janeiro ainda é da anterior."""
    ano = dia.year - (dia.month == 1)
    return legislatura(NUMERO_BASE + (ano - ANO_BASE) // DURACAO_ANOS)
