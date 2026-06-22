# sala.py
"""Representação de uma sala de reunião."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List


@dataclass
class Sala:
    id: int
    numero: int
    localizacao: str
    capacidade: int
    equipamentos: List[str] = field(default_factory=list)

    def __repr__(self) -> str:
        eq = ", ".join(self.equipamentos)
        return (
            f"Sala(id={self.id}, numero={self.numero}, localizacao={self.localizacao!r}, "
            f"capacidade={self.capacidade}, equipamentos=[{eq}])"
        )
