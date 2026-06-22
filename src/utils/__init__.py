# utils/__init__.py
"""Módulos utilitários do MeetMatch — exceções e conversão de horários."""

from utils.excecoes import (
    CapacidadeExcedidaError,
    ColaboradorNaoEncontradoError,
    DataInvalidaError,
    MeetMatchError,
    SalaDuplicadaError,
    SalaNaoEncontradaError,
    ValidacaoHorarioError,
)
from utils.horario import (
    horario_float_para_minutos,
    minutos_para_horario_float,
    minutos_para_string,
)

__all__ = [
    # Exceções
    "MeetMatchError",
    "SalaNaoEncontradaError",
    "ColaboradorNaoEncontradoError",
    "SalaDuplicadaError",
    "CapacidadeExcedidaError",
    "ValidacaoHorarioError",
    "DataInvalidaError",
    # Utilitários de horário
    "horario_float_para_minutos",
    "minutos_para_horario_float",
    "minutos_para_string",
]
