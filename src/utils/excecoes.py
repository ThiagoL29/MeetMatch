# utils/excecoes.py
"""Hierarquia de exceções customizadas do MeetMatch.

Todas as exceções da aplicação herdam de MeetMatchError,
permitindo capturar pelo tipo base para mensagens ao usuário
ou por tipos individuais para tratamento programático.
"""


class MeetMatchError(Exception):
    """Exceção base para todos os erros da aplicação MeetMatch."""


class SalaNaoEncontradaError(MeetMatchError):
    """Lançada quando um número de sala não é encontrado no sistema."""

    def __init__(self, numero: int) -> None:
        self.numero = numero
        super().__init__(f"Sala {numero} não encontrada.")


class ColaboradorNaoEncontradoError(MeetMatchError):
    """Lançada quando um nome de colaborador não é encontrado no sistema."""

    def __init__(self, nome: str) -> None:
        self.nome = nome
        super().__init__(f"Colaborador '{nome}' não encontrado.")


class SalaDuplicadaError(MeetMatchError):
    """Lançada ao tentar adicionar uma sala com número já existente."""

    def __init__(self, numero: int) -> None:
        self.numero = numero
        super().__init__(f"A sala {numero} já existe.")


class CapacidadeExcedidaError(MeetMatchError):
    """Lançada quando o número de participantes excede a capacidade da sala."""

    def __init__(self, capacidade: int, participantes: int) -> None:
        self.capacidade = capacidade
        self.participantes = participantes
        super().__init__(
            f"Capacidade da sala ({capacidade}) excedida "
            f"por {participantes} participantes."
        )


class ValidacaoHorarioError(MeetMatchError):
    """Lançada quando a validação de horário falha (formato, faixa, etc.)."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)


class DataInvalidaError(MeetMatchError):
    """Lançada quando a string de data não corresponde ao formato DD/MM/AAAA."""

    def __init__(self, data: str) -> None:
        self.data = data
        super().__init__(f"Data '{data}' inválida. Use o formato DD/MM/AAAA.")
