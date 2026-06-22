# colaboradores.py
"""Representação de um colaborador."""

from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Colaborador:
    id: int
    nome: str
    departamento: str
    email: str

    def __repr__(self) -> str:
        return f"Colaborador(id={self.id}, nome={self.nome!r}, departamento={self.departamento!r}, email={self.email!r})"
