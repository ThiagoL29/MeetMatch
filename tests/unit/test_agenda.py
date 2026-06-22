# tests/unit/test_agenda.py
"""Testes do sistema de agenda.

Os testes cobrem:
- Criação de objetos `Sala` e `Colaborador`.
- Adição de reuniões (`Reuniao`) à `Agenda` com validação.
- Casos limite: sobreposição, horários invertidos, fora do expediente,
  duração excessiva e fronteiras do expediente.
"""

import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))
from agenda import Agenda, Reuniao
from colaboradores import Colaborador
from sala import Sala
from utils.horario import horario_float_para_minutos


class TestSala(unittest.TestCase):
    def test_criacao_sala(self):
        sala = Sala(
            id=1, numero=101, localizacao="hall",
            capacidade=20, equipamentos=["Projetor", "Microfone"],
        )
        self.assertEqual(sala.id, 1)
        self.assertEqual(sala.numero, 101)
        self.assertEqual(sala.localizacao, "hall")
        self.assertEqual(sala.capacidade, 20)
        self.assertListEqual(sala.equipamentos, ["Projetor", "Microfone"])


class TestColaborador(unittest.TestCase):
    def test_criacao_colaborador(self):
        col = Colaborador(id=1, nome="Ana", departamento="TI", email="ana@example.com")
        self.assertEqual(col.id, 1)
        self.assertEqual(col.nome, "Ana")
        self.assertEqual(col.departamento, "TI")
        self.assertEqual(col.email, "ana@example.com")


class TestAgenda(unittest.TestCase):
    def setUp(self):
        self.agenda = Agenda()
        self.sala = Sala(
            id=1, numero=1, localizacao="hall",
            capacidade=10, equipamentos=[],
        )
        self.colaborador = Colaborador(
            id=1, nome="Carlos", departamento="RH", email="carlos@example.com",
        )

    def _criar_reuniao(self, **kwargs):
        """Auxiliar para criar uma Reuniao com valores padrão."""
        defaults = dict(
            sala_id=self.sala.id,
            numero_sala=self.sala.numero,
            colaborador_nome=self.colaborador.nome,
            hora_inicio=horario_float_para_minutos(9.0),
            hora_fim=horario_float_para_minutos(11.0),
            data="01/01/2025",
            titulo="Planejamento",
            participantes=["Ana", "Bruno"],
        )
        defaults.update(kwargs)
        return Reuniao(**defaults)

    # ---- Reuniões válidas ----

    def test_adicionar_reuniao_valida_retorna_true(self):
        """Verifica o valor de retorno explicitamente."""
        reuniao = self._criar_reuniao()
        adicionada = self.agenda.adicionar_reuniao(reuniao)
        self.assertTrue(adicionada)

    def test_adicionar_reuniao_valida_contagem(self):
        reuniao = self._criar_reuniao()
        self.agenda.adicionar_reuniao(reuniao)
        self.assertEqual(len(self.agenda.reunioes), 1)

    # ---- Detecção de sobreposição ----

    def test_sobreposicao_retorna_false(self):
        r1 = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(9.0),
            hora_fim=horario_float_para_minutos(11.0),
            data="02/02/2025",
        )
        self.assertTrue(self.agenda.adicionar_reuniao(r1))

        r2 = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(10.5),
            hora_fim=horario_float_para_minutos(12.0),
            data="02/02/2025",
            titulo="Sobreposta",
            participantes=["Bruno"],
        )
        adicionada = self.agenda.adicionar_reuniao(r2)
        self.assertFalse(adicionada)

    def test_sobreposicao_estado_preservado(self):
        """Verifica que o estado da agenda permanece íntegro após rejeição."""
        r1 = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(9.0),
            hora_fim=horario_float_para_minutos(11.0),
            data="02/02/2025",
        )
        self.agenda.adicionar_reuniao(r1)

        r2 = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(10.5),
            hora_fim=horario_float_para_minutos(12.0),
            data="02/02/2025",
            titulo="Sobreposta",
            participantes=["Bruno"],
        )
        self.agenda.adicionar_reuniao(r2)
        self.assertEqual(len(self.agenda.reunioes), 1,
                         "Agenda deve conter apenas 1 reunião após rejeição")

    def test_sem_sobreposicao_sala_diferente(self):
        r1 = self._criar_reuniao(data="03/03/2025")
        self.agenda.adicionar_reuniao(r1)
        r2 = self._criar_reuniao(
            sala_id=99,  # sala diferente
            data="03/03/2025",
        )
        self.assertTrue(self.agenda.adicionar_reuniao(r2))

    def test_sem_sobreposicao_dia_diferente(self):
        r1 = self._criar_reuniao(data="03/03/2025")
        self.agenda.adicionar_reuniao(r1)
        r2 = self._criar_reuniao(data="04/03/2025")
        self.assertTrue(self.agenda.adicionar_reuniao(r2))

    def test_reunioes_adjacentes_sem_sobreposicao(self):
        """Reuniões consecutivas não devem ser sinalizadas como sobreposição."""
        r1 = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(9.0),
            hora_fim=horario_float_para_minutos(10.0),
        )
        self.agenda.adicionar_reuniao(r1)
        r2 = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(10.0),
            hora_fim=horario_float_para_minutos(11.0),
        )
        self.assertTrue(self.agenda.adicionar_reuniao(r2))

    # ---- Horário de expediente ----

    def test_antes_do_expediente(self):
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(7.0),
            hora_fim=horario_float_para_minutos(9.0),
            data="03/03/2025",
            titulo="Muito cedo",
            participantes=["Ana"],
        )
        self.assertFalse(self.agenda.adicionar_reuniao(r))

    def test_depois_do_expediente(self):
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(17.0),
            hora_fim=horario_float_para_minutos(19.0),
            data="03/03/2025",
            titulo="Muito tarde",
            participantes=["Ana"],
        )
        self.assertFalse(self.agenda.adicionar_reuniao(r))

    def test_inicio_exatamente_18_rejeitado(self):
        """18:00 é o fim do expediente, início deve ser < 18."""
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(18.0),
            hora_fim=horario_float_para_minutos(18.5),
            data="03/03/2025",
        )
        self.assertFalse(self.agenda.adicionar_reuniao(r))

    def test_fim_exatamente_18_aceito(self):
        """18:00 é válido como horário de término."""
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(17.0),
            hora_fim=horario_float_para_minutos(18.0),
        )
        self.assertTrue(self.agenda.adicionar_reuniao(r))

    # ---- Duração ----

    def test_duracao_excessiva(self):
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(9.0),
            hora_fim=horario_float_para_minutos(14.5),
            data="04/04/2025",
            titulo="Longa",
            participantes=["Ana"],
        )
        self.assertFalse(self.agenda.adicionar_reuniao(r))

    # ---- Horários invertidos ----

    def test_horarios_invertidos_rejeitados(self):
        """hora_inicio > hora_fim deve ser rejeitado."""
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(14.0),
            hora_fim=horario_float_para_minutos(9.0),
        )
        self.assertFalse(self.agenda.adicionar_reuniao(r))

    def test_duracao_zero_rejeitada(self):
        """hora_inicio == hora_fim deve ser rejeitado."""
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(10.0),
            hora_fim=horario_float_para_minutos(10.0),
        )
        self.assertFalse(self.agenda.adicionar_reuniao(r))

    # ---- Precisão de horário float ----

    def test_precisao_float_9_30_para_10_15(self):
        """9:30 às 10:15 = 45 minutos — correto com aritmética baseada em minutos."""
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(9.30),
            hora_fim=horario_float_para_minutos(10.15),
        )
        self.assertTrue(self.agenda.adicionar_reuniao(r))

    # ---- Listagem ----

    def test_listagem_sem_reunioes(self):
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()) as capturada:
            self.agenda.listar_reunioes()
        self.assertIn("Nenhuma reunião agendada", capturada.getvalue())

    def test_listagem_com_reuniao(self):
        r = self._criar_reuniao(
            hora_inicio=horario_float_para_minutos(9.0),
            hora_fim=horario_float_para_minutos(10.0),
            data="05/05/2025",
            titulo="Reunião Teste",
            participantes=["Ana"],
        )
        self.agenda.adicionar_reuniao(r)
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()) as capturada:
            self.agenda.listar_reunioes()
        self.assertIn("Reunião Teste", capturada.getvalue())

    # ---- Campos da Reuniao ----

    def test_reuniao_numero_sala_visivel_ao_usuario(self):
        """Reuniao.numero_sala armazena o número visível ao usuário."""
        r = self._criar_reuniao(numero_sala=101)
        self.assertEqual(r.numero_sala, 101)

    def test_reuniao_colaborador_nome_string(self):
        """Reuniao.colaborador_nome armazena o nome de exibição."""
        r = self._criar_reuniao(colaborador_nome="Maria")
        self.assertEqual(r.colaborador_nome, "Maria")

    def test_num_participantes_derivado_dos_participantes(self):
        r = self._criar_reuniao(participantes=["A", "B", "C"])
        self.assertEqual(r.num_participantes, 3)


if __name__ == "__main__":
    unittest.main()
