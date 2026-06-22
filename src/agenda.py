# agenda.py
"""Gerenciamento de reuniões e validação de horários.

Fornece:
- `Reuniao` dataclass representando uma reunião.
- `Agenda` para armazenar reuniões e validar horários/sobreposições.

Todos os horários são armazenados internamente como minutos inteiros desde
meia-noite para evitar o problema de precisão com float HH.MM (9.30 == 9.3).
"""

from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Reuniao:
    sala_id: int               # FK interna para Salas.sid
    numero_sala: int           # número da sala visível ao usuário
    colaborador_nome: str      # nome de exibição do colaborador
    hora_inicio: int           # minutos desde meia-noite (ex: 570 = 9:30)
    hora_fim: int              # minutos desde meia-noite
    data: str                  # formato esperado DD/MM/AAAA
    titulo: str
    participantes: list[str]
    num_participantes: int = field(init=False)

    def __post_init__(self) -> None:
        self.num_participantes = len(self.participantes)

    def __repr__(self) -> str:
        from utils.horario import minutos_para_string
        return (
            f"Reuniao(titulo={self.titulo!r}, sala_numero={self.numero_sala}, "
            f"data={self.data}, "
            f"inicio={minutos_para_string(self.hora_inicio)}, "
            f"fim={minutos_para_string(self.hora_fim)}, "
            f"colaborador={self.colaborador_nome!r}, "
            f"participantes={self.participantes})"
        )


class Agenda:
    """Agenda em memória que armazena reuniões.

    A classe não interage diretamente com o banco de dados; apenas mantém
    uma lista de objetos `Reuniao` e fornece validação de horários e
    sobreposições.
    """

    # Horário de expediente em minutos desde meia-noite
    INICIO_EXPEDIENTE = 8 * 60    # 480  (08:00)
    FIM_EXPEDIENTE = 18 * 60      # 1080 (18:00)
    DURACAO_MAXIMA = 4 * 60       # 240  (4 horas)

    def __init__(self) -> None:
        self.reunioes: list[Reuniao] = []

    def adicionar_reuniao(self, reuniao: Reuniao) -> bool:
        """Adiciona uma reunião após validação.

        Retorna ``True`` se a reunião foi adicionada, ``False`` caso contrário.
        Validações:
        * Hora de início deve ser anterior à hora de fim.
        * Horários da reunião devem estar entre 8h e 18h.
        * Duração máxima de 4 horas.
        * Sem sobreposição de reuniões na mesma sala e mesmo dia.
        """
        # Valida início < fim
        if reuniao.hora_inicio >= reuniao.hora_fim:
            print("Hora de início deve ser anterior à hora de fim.")
            return False

        # Valida horário de expediente (usa minutos inteiros)
        if not (
            self.INICIO_EXPEDIENTE <= reuniao.hora_inicio < self.FIM_EXPEDIENTE
            and self.INICIO_EXPEDIENTE < reuniao.hora_fim <= self.FIM_EXPEDIENTE
        ):
            print("Reuniões só podem ser agendadas entre 8h e 18h.")
            return False

        # Valida duração máxima
        if reuniao.hora_fim - reuniao.hora_inicio > self.DURACAO_MAXIMA:
            print("Reuniões não podem durar mais que 4 horas.")
            return False

        # Verificação de sobreposição: dois intervalos se sobrepõem se
        # a_inicio < b_fim E b_inicio < a_fim
        for r in self.reunioes:
            if (
                r.sala_id == reuniao.sala_id
                and r.data == reuniao.data
                and r.hora_inicio < reuniao.hora_fim
                and reuniao.hora_inicio < r.hora_fim
            ):
                from utils.horario import minutos_para_string
                ini = minutos_para_string(r.hora_inicio)
                fim = minutos_para_string(r.hora_fim)
                print(
                    f"A sala {r.numero_sala} já está reservada para o horário "
                    f"das {ini} às {fim} no dia {r.data}."
                )
                return False

        self.reunioes.append(reuniao)
        return True

    def listar_reunioes(self) -> None:
        """Exibe todas as reuniões agendadas em formato legível."""
        if not self.reunioes:
            print("Nenhuma reunião agendada.")
            return
        from utils.horario import minutos_para_string
        for r in self.reunioes:
            print("Título:", r.titulo)
            print("Sala:", r.numero_sala)
            print("Colaborador responsável:", r.colaborador_nome)
            print("Data:", r.data)
            print("Hora de início:", minutos_para_string(r.hora_inicio))
            print("Hora de fim:", minutos_para_string(r.hora_fim))
            print("Número de participantes:", r.num_participantes)
            print("Participantes:", ", ".join(r.participantes))
            print("------------------------")
