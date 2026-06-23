# tests/unit/test_main.py
"""Testes unitários das funções helper do CLI (main.py).

Usa unittest.mock para simular input() e capturar print(),
permitindo testar cada caminho das funções de menu sem interação real.
"""

import unittest
from unittest.mock import MagicMock, patch
from io import StringIO
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from gerenciador import GerenciadorReunioes
from utils.excecoes import (
    CapacidadeExcedidaError,
    ColaboradorNaoEncontradoError,
    DataInvalidaError,
    SalaDuplicadaError,
    SalaNaoEncontradaError,
    ValidacaoHorarioError,
)
from colaboradores import Colaborador
from sala import Sala


# ---------------------------------------------------------------------------
# Auxiliar: mock do GerenciadorReunioes
# ---------------------------------------------------------------------------

def _mock_ger():
    """Retorna um MagicMock com os métodos usados pelas funções do main."""
    ger = MagicMock(spec=GerenciadorReunioes)
    return ger


# ===========================================================================
# _adicionar_sala
# ===========================================================================

class TestAdicionarSala(unittest.TestCase):
    """Testes para a função _adicionar_sala."""

    def setUp(self):
        # Importa dentro do setup para garantir path limpo
        from main import _adicionar_sala
        self.func = _adicionar_sala

    def test_sucesso(self):
        """Caminho feliz: entradas válidas, sala adicionada."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["101", "Hall", "20", "2", "Projetor", "TV"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        ger.adicionar_sala.assert_called_once_with(101, "Hall", 20, ["Projetor", "TV"])
        self.assertIn("Sala adicionada com sucesso", out.getvalue())

    def test_valor_nao_numerico(self):
        """Entrada não numérica no campo numérico → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["abc"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Valor numérico inválido", out.getvalue())
        ger.adicionar_sala.assert_not_called()

    def test_eof_error(self):
        """EOFError no input → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=EOFError):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Valor numérico inválido", out.getvalue())
        ger.adicionar_sala.assert_not_called()

    def test_sala_duplicada(self):
        """SalaDuplicadaError é capturado e exibido."""
        ger = _mock_ger()
        ger.adicionar_sala.side_effect = SalaDuplicadaError(101)
        with patch("builtins.input", side_effect=["101", "Hall", "20", "0"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("101", out.getvalue())

    def test_sem_equipamentos(self):
        """Sala sem equipamentos (num_equip=0)."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["202", "Lab", "10", "0"]):
            self.func(ger)

        ger.adicionar_sala.assert_called_once_with(202, "Lab", 10, [])


# ===========================================================================
# _adicionar_colaborador
# ===========================================================================

class TestAdicionarColaborador(unittest.TestCase):
    """Testes para a função _adicionar_colaborador."""

    def setUp(self):
        from main import _adicionar_colaborador
        self.func = _adicionar_colaborador

    def test_sucesso(self):
        """Caminho feliz: entradas válidas, colaborador adicionado."""
        col_mock = Colaborador(id=1, nome="Ana Costa", departamento="TI",
                               email="ana@ex.com")
        ger = _mock_ger()
        ger.adicionar_colaborador.return_value = col_mock

        with patch("builtins.input", side_effect=["Ana Costa", "TI", "ana@ex.com"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        ger.adicionar_colaborador.assert_called_once_with("Ana Costa", "TI", "ana@ex.com")
        self.assertIn("Colaborador", out.getvalue())
        self.assertIn("Ana Costa", out.getvalue())


# ===========================================================================
# _agendar_reuniao
# ===========================================================================

class TestAgendarReuniao(unittest.TestCase):
    """Testes para a função _agendar_reuniao."""

    def setUp(self):
        from main import _agendar_reuniao
        self.func = _agendar_reuniao
        self.inputs_base = ["101", "Ana", "15/06/2026", "9.0", "11.0",
                            "Planejamento", "2", "Bruno", "Carla"]

    def test_sucesso(self):
        """Caminho feliz: reunião agendada com sucesso."""
        ger = _mock_ger()
        ger.agendar_reuniao.return_value = MagicMock()

        with patch("builtins.input", side_effect=self.inputs_base):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Reunião agendada com sucesso", out.getvalue())

    def test_retorna_none(self):
        """Quando Agenda rejeita (retorna None), não imprime sucesso."""
        ger = _mock_ger()
        ger.agendar_reuniao.return_value = None

        with patch("builtins.input", side_effect=self.inputs_base):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertNotIn("Reunião agendada com sucesso", out.getvalue())

    def test_valor_nao_numerico(self):
        """Entrada não numérica → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["abc"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Valor numérico inválido", out.getvalue())
        ger.agendar_reuniao.assert_not_called()

    def test_eof_error(self):
        """EOFError → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=EOFError):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Valor numérico inválido", out.getvalue())
        ger.agendar_reuniao.assert_not_called()

    def test_sala_nao_encontrada(self):
        """SalaNaoEncontradaError é capturado e exibido."""
        ger = _mock_ger()
        ger.agendar_reuniao.side_effect = SalaNaoEncontradaError(999)

        with patch("builtins.input", side_effect=self.inputs_base):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("999", out.getvalue())

    def test_colaborador_nao_encontrado(self):
        """ColaboradorNaoEncontradoError é capturado e exibido."""
        ger = _mock_ger()
        ger.agendar_reuniao.side_effect = ColaboradorNaoEncontradoError("Zé")

        with patch("builtins.input", side_effect=self.inputs_base):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Zé", out.getvalue())

    def test_data_invalida(self):
        """DataInvalidaError é capturado e exibido."""
        ger = _mock_ger()
        ger.agendar_reuniao.side_effect = DataInvalidaError("ontem")

        with patch("builtins.input", side_effect=self.inputs_base):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("ontem", out.getvalue())

    def test_capacidade_excedida(self):
        """CapacidadeExcedidaError é capturado e exibido."""
        ger = _mock_ger()
        ger.agendar_reuniao.side_effect = CapacidadeExcedidaError(5, 10)

        with patch("builtins.input", side_effect=self.inputs_base):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("10", out.getvalue())

    def test_validacao_horario_error(self):
        """ValidacaoHorarioError é capturado e exibido."""
        ger = _mock_ger()
        ger.agendar_reuniao.side_effect = ValidacaoHorarioError("Horário inválido")

        with patch("builtins.input", side_effect=self.inputs_base):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Horário inválido", out.getvalue())

    def test_sem_participantes(self):
        """Reunião com zero participantes."""
        ger = _mock_ger()
        ger.agendar_reuniao.return_value = MagicMock()
        inputs = ["101", "Ana", "15/06/2026", "9.0", "10.0", "Sozinho", "0"]

        with patch("builtins.input", side_effect=inputs):
            self.func(ger)

        ger.agendar_reuniao.assert_called_once_with(
            101, "Ana", "15/06/2026", 9.0, 10.0, "Sozinho", [],
        )


# ===========================================================================
# _menu_salas
# ===========================================================================

class TestMenuSalas(unittest.TestCase):
    """Testes para a função _menu_salas."""

    def setUp(self):
        from main import _menu_salas
        self.func = _menu_salas

    def test_opcao_1_adicionar_sala(self):
        """Opção 1 → chama fluxo de adicionar sala."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["1", "101", "Hall", "20", "0"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        ger.adicionar_sala.assert_called_once()
        self.assertIn("Sala adicionada com sucesso", out.getvalue())

    def test_opcao_2_listar_salas(self):
        """Opção 2 → chama listar_salas_completo."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["2"]):
            self.func(ger)

        ger.listar_salas_completo.assert_called_once()

    def test_opcao_invalida(self):
        """Opção numérica fora de 1-2 → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["5"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Opção inválida", out.getvalue())

    def test_entrada_nao_numerica(self):
        """Entrada não numérica → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["abc"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Opção inválida", out.getvalue())

    def test_eof_error(self):
        """EOFError → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=EOFError):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Opção inválida", out.getvalue())


# ===========================================================================
# _menu_colaboradores
# ===========================================================================

class TestMenuColaboradores(unittest.TestCase):
    """Testes para a função _menu_colaboradores."""

    def setUp(self):
        from main import _menu_colaboradores
        self.func = _menu_colaboradores

    def test_opcao_1_adicionar_colaborador(self):
        """Opção 1 → chama fluxo de adicionar colaborador."""
        col_mock = Colaborador(id=1, nome="Ana", departamento="TI",
                               email="ana@ex.com")
        ger = _mock_ger()
        ger.adicionar_colaborador.return_value = col_mock

        with patch("builtins.input", side_effect=["1", "Ana", "TI", "ana@ex.com"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        ger.adicionar_colaborador.assert_called_once()
        self.assertIn("Colaborador", out.getvalue())

    def test_opcao_2_listar_colaboradores(self):
        """Opção 2 → chama listar_colaboradores_completo."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["2"]):
            self.func(ger)

        ger.listar_colaboradores_completo.assert_called_once()

    def test_opcao_invalida(self):
        """Opção numérica fora de 1-2 → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["9"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Opção inválida", out.getvalue())

    def test_entrada_nao_numerica(self):
        """Entrada não numérica → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["xyz"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Opção inválida", out.getvalue())


# ===========================================================================
# _menu_reunioes
# ===========================================================================

class TestMenuReunioes(unittest.TestCase):
    """Testes para a função _menu_reunioes."""

    def setUp(self):
        from main import _menu_reunioes
        self.func = _menu_reunioes

    def test_opcao_1_agendar_reuniao(self):
        """Opção 1 → chama fluxo de agendar reunião."""
        ger = _mock_ger()
        ger.agendar_reuniao.return_value = MagicMock()
        inputs = ["1", "101", "Ana", "15/06/2026", "9.0", "10.0",
                  "Quick", "0"]

        with patch("builtins.input", side_effect=inputs):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        ger.agendar_reuniao.assert_called_once()
        self.assertIn("Reunião agendada com sucesso", out.getvalue())

    def test_opcao_2_listar_reunioes(self):
        """Opção 2 → chama listar_reunioes."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["2"]):
            self.func(ger)

        ger.listar_reunioes.assert_called_once()

    def test_opcao_invalida(self):
        """Opção numérica fora de 1-2 → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["0"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Opção inválida", out.getvalue())

    def test_entrada_nao_numerica(self):
        """Entrada não numérica → mensagem de erro."""
        ger = _mock_ger()
        with patch("builtins.input", side_effect=["dois"]):
            with patch("sys.stdout", new_callable=StringIO) as out:
                self.func(ger)

        self.assertIn("Opção inválida", out.getvalue())


# ===========================================================================
# main — loop principal
# ===========================================================================

class TestMain(unittest.TestCase):
    """Testes para a função main (loop principal)."""

    def setUp(self):
        from main import main
        self.func = main

    def test_opcao_1_menu_salas(self):
        """Opção 1 → redireciona para menu de salas, depois opção 4 sai."""
        ger_mock = MagicMock(spec=GerenciadorReunioes)
        ger_mock.__enter__.return_value = ger_mock  # context manager retorna ele mesmo
        with patch("main.GerenciadorReunioes", return_value=ger_mock):
            with patch("builtins.input", side_effect=["1", "2", "4"]):
                with patch("sys.stdout", new_callable=StringIO):
                    self.func()

        ger_mock.listar_salas_completo.assert_called_once()

    def test_opcao_2_menu_colaboradores(self):
        """Opção 2 → redireciona para menu de colaboradores, depois sai."""
        ger_mock = MagicMock(spec=GerenciadorReunioes)
        ger_mock.__enter__.return_value = ger_mock
        with patch("main.GerenciadorReunioes", return_value=ger_mock):
            with patch("builtins.input", side_effect=["2", "2", "4"]):
                with patch("sys.stdout", new_callable=StringIO):
                    self.func()

        ger_mock.listar_colaboradores_completo.assert_called_once()

    def test_opcao_3_menu_reunioes(self):
        """Opção 3 → redireciona para menu de reuniões, depois sai."""
        ger_mock = MagicMock(spec=GerenciadorReunioes)
        ger_mock.__enter__.return_value = ger_mock
        with patch("main.GerenciadorReunioes", return_value=ger_mock):
            with patch("builtins.input", side_effect=["3", "2", "4"]):
                with patch("sys.stdout", new_callable=StringIO):
                    self.func()

        ger_mock.listar_reunioes.assert_called_once()

    def test_opcao_4_sair(self):
        """Opção 4 → imprime mensagem de saída e encerra."""
        ger_mock = MagicMock(spec=GerenciadorReunioes)
        ger_mock.__enter__.return_value = ger_mock
        with patch("main.GerenciadorReunioes", return_value=ger_mock):
            with patch("builtins.input", side_effect=["4"]):
                with patch("sys.stdout", new_callable=StringIO) as out:
                    self.func()

        self.assertIn("Saindo do sistema", out.getvalue())

    def test_opcao_invalida(self):
        """Opção numérica inválida → mensagem de erro, depois sai."""
        ger_mock = MagicMock(spec=GerenciadorReunioes)
        ger_mock.__enter__.return_value = ger_mock
        with patch("main.GerenciadorReunioes", return_value=ger_mock):
            with patch("builtins.input", side_effect=["7", "4"]):
                with patch("sys.stdout", new_callable=StringIO) as out:
                    self.func()

        self.assertIn("Opção inválida", out.getvalue())

    def test_entrada_nao_numerica(self):
        """Entrada não numérica → mensagem de erro, continua loop, depois sai."""
        ger_mock = MagicMock(spec=GerenciadorReunioes)
        ger_mock.__enter__.return_value = ger_mock
        with patch("main.GerenciadorReunioes", return_value=ger_mock):
            with patch("builtins.input", side_effect=["abc", "4"]):
                with patch("sys.stdout", new_callable=StringIO) as out:
                    self.func()

        self.assertIn("Opção inválida", out.getvalue())

    def test_context_manager_encerrado(self):
        """Ao sair, o context manager __exit__ é chamado (fechar conexão)."""
        ger_mock = MagicMock(spec=GerenciadorReunioes)
        ger_mock.__enter__.return_value = ger_mock
        with patch("main.GerenciadorReunioes", return_value=ger_mock):
            with patch("builtins.input", side_effect=["4"]):
                self.func()

        ger_mock.__exit__.assert_called()


if __name__ == "__main__":
    unittest.main()
