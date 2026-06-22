# main.py
"""Sistema de gerenciamento de agenda via console.

Camada fina de CLI — toda a lógica de negócio e persistência é delegada
ao `GerenciadorReunioes`. Este módulo apenas gerencia E/S do usuário:
menus, entradas e exibição de resultados.
"""

from gerenciador import GerenciadorReunioes
from utils.excecoes import (
    CapacidadeExcedidaError,
    ColaboradorNaoEncontradoError,
    DataInvalidaError,
    MeetMatchError,
    SalaDuplicadaError,
    SalaNaoEncontradaError,
    ValidacaoHorarioError,
)


# ------------------------------------------------------------------
# Strings dos menus
# ------------------------------------------------------------------

MENU_PRINCIPAL = (
    "\nMenu:\n"
    "1. Gerenciar Salas\n"
    "2. Gerenciar Colaboradores\n"
    "3. Gerenciar Reuniões\n"
    "4. Sair do Sistema\n"
    "Escolha uma opção: "
)

MENU_SALAS = (
    "\nMenu de Salas:\n"
    "1. Adicionar Sala\n"
    "2. Listar Salas\n"
    "Escolha uma opção: "
)

MENU_COLABORADORES = (
    "\nMenu de Colaboradores:\n"
    "1. Adicionar Colaborador\n"
    "2. Listar Colaboradores\n"
    "Escolha uma opção: "
)

MENU_REUNIOES = (
    "\nMenu de Reuniões:\n"
    "1. Agendar Reunião\n"
    "2. Listar Reuniões\n"
    "Escolha uma opção: "
)


# ------------------------------------------------------------------
# Manipuladores dos sub-menus
# ------------------------------------------------------------------

def _menu_salas(ger: GerenciadorReunioes) -> None:
    """Gerencia o sub-menu de salas."""
    print(MENU_SALAS)
    try:
        sub = int(input())
    except (ValueError, EOFError):
        print("Opção inválida.")
        return

    if sub == 1:
        _adicionar_sala(ger)
    elif sub == 2:
        ger.listar_salas_completo()
    else:
        print("Opção inválida.")


def _adicionar_sala(ger: GerenciadorReunioes) -> None:
    """Coleta dados da sala e delega ao gerenciador."""
    try:
        num = int(input("Número da sala: "))
        loc = input("Localização: ")
        capacidade = int(input("Capacidade máxima: "))
        num_equip = int(input("Número de equipamentos: "))
    except (ValueError, EOFError):
        print("Valor numérico inválido.")
        return

    equipamentos = []
    for i in range(num_equip):
        equip = input(f"Equipamento {i+1}: ")
        equipamentos.append(equip)

    try:
        ger.adicionar_sala(num, loc, capacidade, equipamentos)
        print("Sala adicionada com sucesso.")
    except SalaDuplicadaError as e:
        print(e)


def _menu_colaboradores(ger: GerenciadorReunioes) -> None:
    """Gerencia o sub-menu de colaboradores."""
    print(MENU_COLABORADORES)
    try:
        sub = int(input())
    except (ValueError, EOFError):
        print("Opção inválida.")
        return

    if sub == 1:
        _adicionar_colaborador(ger)
    elif sub == 2:
        ger.listar_colaboradores_completo()
    else:
        print("Opção inválida.")


def _adicionar_colaborador(ger: GerenciadorReunioes) -> None:
    """Coleta dados do colaborador e delega ao gerenciador."""
    nome = input("Nome: ")
    dept = input("Departamento: ")
    email = input("Email: ")

    col = ger.adicionar_colaborador(nome, dept, email)
    print(f"Colaborador '{col.nome}' adicionado com sucesso.")


def _menu_reunioes(ger: GerenciadorReunioes) -> None:
    """Gerencia o sub-menu de reuniões."""
    print(MENU_REUNIOES)
    try:
        sub = int(input())
    except (ValueError, EOFError):
        print("Opção inválida.")
        return

    if sub == 1:
        _agendar_reuniao(ger)
    elif sub == 2:
        ger.listar_reunioes()
    else:
        print("Opção inválida.")


def _agendar_reuniao(ger: GerenciadorReunioes) -> None:
    """Coleta dados da reunião e delega ao gerenciador."""
    try:
        nsala = int(input("Número da sala: "))
        nome_col = input("Colaborador responsável: ")
        data = input("Data (DD/MM/AAAA): ")
        hora_inicio = float(input("Hora de início (HH.MM, exemplo 9.30): "))
        hora_fim = float(input("Hora de fim (HH.MM): "))
        titulo = input("Título da reunião: ")
        num_part = int(input("Número de participantes: "))
    except (ValueError, EOFError):
        print("Valor numérico inválido.")
        return

    participantes = []
    for i in range(num_part):
        p = input(f"Participante {i+1}: ")
        participantes.append(p)

    try:
        reuniao = ger.agendar_reuniao(
            nsala, nome_col, data, hora_inicio, hora_fim,
            titulo, participantes,
        )
        if reuniao is not None:
            print("Reunião agendada com sucesso.")
        # Se None, a Agenda já imprimiu o motivo (validação de horário/sobreposição)
    except SalaNaoEncontradaError as e:
        print(e)
    except ColaboradorNaoEncontradoError as e:
        print(e)
    except DataInvalidaError as e:
        print(e)
    except CapacidadeExcedidaError as e:
        print(e)
    except ValidacaoHorarioError as e:
        print(e)


# ------------------------------------------------------------------
# Loop principal (context manager garante fechamento do banco)
# ------------------------------------------------------------------

def main() -> None:
    """Ponto de entrada: inicializa o sistema e executa o loop de menus."""
    with GerenciadorReunioes() as ger:
        while True:
            print(MENU_PRINCIPAL)
            try:
                opcao = int(input())
            except (ValueError, EOFError):
                print("Opção inválida.")
                continue

            if opcao == 1:
                _menu_salas(ger)
            elif opcao == 2:
                _menu_colaboradores(ger)
            elif opcao == 3:
                _menu_reunioes(ger)
            elif opcao == 4:
                print("Saindo do sistema. Até logo!")
                break
            else:
                print("Opção inválida.")


if __name__ == "__main__":
    main()
