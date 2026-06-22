# tests/unit/test_utils.py
"""Testes dos utilitários de conversão de horário."""

import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))
from utils.horario import (
    horario_float_para_minutos,
    minutos_para_horario_float,
    minutos_para_string,
)


class TestHorarioFloatParaMinutos(unittest.TestCase):
    def test_9_30_retorna_570(self):
        self.assertEqual(horario_float_para_minutos(9.30), 570)

    def test_14_45_retorna_885(self):
        self.assertEqual(horario_float_para_minutos(14.45), 885)

    def test_0_00_retorna_0(self):
        self.assertEqual(horario_float_para_minutos(0.0), 0)

    def test_23_59_retorna_1439(self):
        self.assertEqual(horario_float_para_minutos(23.59), 1439)

    def test_8_00_retorna_480(self):
        self.assertEqual(horario_float_para_minutos(8.0), 480)

    def test_18_00_retorna_1080(self):
        self.assertEqual(horario_float_para_minutos(18.0), 1080)

    def test_12_05_retorna_725(self):
        self.assertEqual(horario_float_para_minutos(12.05), 725)

    def test_minutos_60_lanca_valueerror(self):
        with self.assertRaises(ValueError):
            horario_float_para_minutos(9.60)

    def test_minutos_99_lanca_valueerror(self):
        with self.assertRaises(ValueError):
            horario_float_para_minutos(9.99)

    def test_hora_24_lanca_valueerror(self):
        with self.assertRaises(ValueError):
            horario_float_para_minutos(24.00)

    def test_hora_negativa_lanca_valueerror(self):
        with self.assertRaises(ValueError):
            horario_float_para_minutos(-1.0)


class TestMinutosParaHorarioFloat(unittest.TestCase):
    def test_570_retorna_9_30(self):
        self.assertEqual(minutos_para_horario_float(570), 9.30)

    def test_0_retorna_0_00(self):
        self.assertEqual(minutos_para_horario_float(0), 0.0)

    def test_1439_retorna_23_59(self):
        self.assertEqual(minutos_para_horario_float(1439), 23.59)

    def test_480_retorna_8_00(self):
        self.assertEqual(minutos_para_horario_float(480), 8.0)

    def test_1080_retorna_18_00(self):
        self.assertEqual(minutos_para_horario_float(1080), 18.0)

    def test_725_retorna_12_05(self):
        self.assertEqual(minutos_para_horario_float(725), 12.05)


class TestMinutosParaString(unittest.TestCase):
    def test_570_retorna_09_30(self):
        self.assertEqual(minutos_para_string(570), "09:30")

    def test_0_retorna_00_00(self):
        self.assertEqual(minutos_para_string(0), "00:00")

    def test_1439_retorna_23_59(self):
        self.assertEqual(minutos_para_string(1439), "23:59")

    def test_480_retorna_08_00(self):
        self.assertEqual(minutos_para_string(480), "08:00")


class TestIdaEVolta(unittest.TestCase):
    """Propriedade: para qualquer entrada HH.MM válida, float→minutos→float retorna o mesmo valor."""

    def test_ida_e_volta_varios_horarios(self):
        for hora in [8.0, 8.30, 9.0, 9.30, 10.15, 12.0, 14.45, 17.59, 18.0]:
            with self.subTest(hora=hora):
                minutos = horario_float_para_minutos(hora)
                volta = minutos_para_horario_float(minutos)
                self.assertEqual(volta, hora)


if __name__ == "__main__":
    unittest.main()
