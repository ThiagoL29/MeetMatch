# tests/unit/test_excecoes.py
"""Testes das classes de exceção customizadas."""

import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))
from utils.excecoes import (
    MeetMatchError,
    SalaNaoEncontradaError,
    ColaboradorNaoEncontradoError,
    SalaDuplicadaError,
    CapacidadeExcedidaError,
    ValidacaoHorarioError,
    DataInvalidaError,
)


class TestHeranca(unittest.TestCase):
    def test_todas_herdam_de_meetmatch_error(self):
        """Toda exceção customizada deve ser subclasse de MeetMatchError."""
        classes = [
            SalaNaoEncontradaError,
            ColaboradorNaoEncontradoError,
            SalaDuplicadaError,
            CapacidadeExcedidaError,
            ValidacaoHorarioError,
            DataInvalidaError,
        ]
        for classe in classes:
            with self.subTest(exc=classe.__name__):
                self.assertTrue(
                    issubclass(classe, MeetMatchError),
                    f"{classe.__name__} deveria herdar de MeetMatchError",
                )


class TestSalaNaoEncontradaError(unittest.TestCase):
    def test_mensagem_contem_numero_sala(self):
        exc = SalaNaoEncontradaError(101)
        self.assertIn("101", str(exc))

    def test_atributo_numero_preservado(self):
        exc = SalaNaoEncontradaError(42)
        self.assertEqual(exc.numero, 42)


class TestColaboradorNaoEncontradoError(unittest.TestCase):
    def test_mensagem_contem_nome(self):
        exc = ColaboradorNaoEncontradoError("Ana")
        self.assertIn("Ana", str(exc))


class TestSalaDuplicadaError(unittest.TestCase):
    def test_mensagem_contem_numero_sala(self):
        exc = SalaDuplicadaError(101)
        self.assertIn("101", str(exc))


class TestCapacidadeExcedidaError(unittest.TestCase):
    def test_mensagem_contem_capacidade_e_participantes(self):
        exc = CapacidadeExcedidaError(10, 50)
        self.assertIn("10", str(exc))
        self.assertIn("50", str(exc))

    def test_atributos_preservados(self):
        exc = CapacidadeExcedidaError(10, 50)
        self.assertEqual(exc.capacidade, 10)
        self.assertEqual(exc.participantes, 50)


class TestValidacaoHorarioError(unittest.TestCase):
    def test_mensagem_preservada(self):
        exc = ValidacaoHorarioError("Horário inválido")
        self.assertEqual(str(exc), "Horário inválido")


class TestDataInvalidaError(unittest.TestCase):
    def test_mensagem_contem_data_invalida(self):
        exc = DataInvalidaError("ontem")
        self.assertIn("ontem", str(exc))

    def test_atributo_data_preservado(self):
        exc = DataInvalidaError("99/99/9999")
        self.assertEqual(exc.data, "99/99/9999")


if __name__ == "__main__":
    unittest.main()
