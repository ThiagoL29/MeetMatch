# tests/integration/test_gerenciador.py
"""Testes de integração do GerenciadorReunioes usando banco de dados em memória."""

import unittest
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
from utils.horario import horario_float_para_minutos


class TestGerenciadorReunioes(unittest.TestCase):
    """Testes usando banco em memória — cada teste recebe uma instância nova."""

    def setUp(self):
        self.ger = GerenciadorReunioes(":memory:")

    def tearDown(self):
        self.ger.fechar()

    # ---- Testes de Sala ----

    def test_adicionar_sala_sucesso(self):
        sala = self.ger.adicionar_sala(101, "Hall", 20, ["Projetor"])
        self.assertEqual(sala.numero, 101)
        self.assertEqual(sala.capacidade, 20)
        self.assertEqual(sala.id, 1)

    def test_adicionar_sala_duplicada_lanca_excecao(self):
        self.ger.adicionar_sala(101, "Hall", 20, [])
        with self.assertRaises(SalaDuplicadaError):
            self.ger.adicionar_sala(101, "Outra", 10, [])

    def test_buscar_sala_por_numero(self):
        self.ger.adicionar_sala(101, "Hall", 20, [])
        sala = self.ger.buscar_sala_por_numero(101)
        self.assertIsNotNone(sala)
        self.assertEqual(sala.localizacao, "Hall")

    def test_buscar_sala_inexistente_retorna_none(self):
        self.assertIsNone(self.ger.buscar_sala_por_numero(999))

    def test_listar_salas(self):
        self.ger.adicionar_sala(101, "A", 10, [])
        self.ger.adicionar_sala(102, "B", 20, [])
        salas = self.ger.listar_salas()
        self.assertEqual(len(salas), 2)
        numeros = {s.numero for s in salas}
        self.assertIn(101, numeros)
        self.assertIn(102, numeros)

    def test_continuidade_pk_apos_multiplas_adicoes(self):
        """Contador de PK não deve resetar entre adições."""
        s1 = self.ger.adicionar_sala(101, "A", 10, [])
        s2 = self.ger.adicionar_sala(102, "B", 20, [])
        s3 = self.ger.adicionar_sala(103, "C", 30, [])
        self.assertEqual(s1.id, 1)
        self.assertEqual(s2.id, 2)
        self.assertEqual(s3.id, 3)

    # ---- Testes de Colaborador ----

    def test_adicionar_colaborador_sucesso(self):
        col = self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        self.assertEqual(col.nome, "Ana")
        self.assertEqual(col.id, 1)

    def test_buscar_colaborador_por_nome(self):
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        col = self.ger.buscar_colaborador_por_nome("Ana")
        self.assertIsNotNone(col)
        self.assertEqual(col.email, "ana@ex.com")

    def test_buscar_colaborador_inexistente_retorna_none(self):
        self.assertIsNone(self.ger.buscar_colaborador_por_nome("Ninguem"))

    # ---- Testes de Agendamento ----

    def _setup_sala_e_col(self):
        """Auxiliar: adiciona uma sala e um colaborador, retorna ambos."""
        sala = self.ger.adicionar_sala(101, "Hall", 20, ["Projetor"])
        col = self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        return sala, col

    def test_agendar_reuniao_sucesso(self):
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="15/06/2026", hora_inicio=9.0, hora_fim=11.0,
            titulo="Planejamento", participantes=["Ana", "Bruno"],
        )
        self.assertIsNotNone(r)
        self.assertEqual(r.numero_sala, 101)
        self.assertEqual(r.colaborador_nome, "Ana")
        self.assertEqual(r.hora_inicio, horario_float_para_minutos(9.0))

    def test_agendar_reuniao_sala_nao_encontrada(self):
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        with self.assertRaises(SalaNaoEncontradaError):
            self.ger.agendar_reuniao(
                999, "Ana", "15/06/2026", 9.0, 11.0,
                "Teste", ["Ana"],
            )

    def test_agendar_reuniao_colaborador_nao_encontrado(self):
        self.ger.adicionar_sala(101, "Hall", 20, [])
        with self.assertRaises(ColaboradorNaoEncontradoError):
            self.ger.agendar_reuniao(
                101, "Ninguem", "15/06/2026", 9.0, 11.0,
                "Teste", ["Ana"],
            )

    def test_agendar_reuniao_data_invalida(self):
        self._setup_sala_e_col()
        with self.assertRaises(DataInvalidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "ontem", 9.0, 11.0,
                "Teste", ["Ana"],
            )

    def test_agendar_reuniao_data_formato_errado(self):
        self._setup_sala_e_col()
        with self.assertRaises(DataInvalidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "2026-06-15", 9.0, 11.0,
                "Teste", ["Ana"],
            )

    def test_agendar_reuniao_capacidade_excedida(self):
        self.ger.adicionar_sala(101, "Hall", 2, [])
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        with self.assertRaises(CapacidadeExcedidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "15/06/2026", 9.0, 11.0,
                "Teste", ["A", "B", "C", "D", "E"],  # 5 > 2
            )

    def test_agendar_reuniao_horario_inicio_igual_fim(self):
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 10.0, 10.0,
            "Zero duração", ["Ana"],
        )
        self.assertIsNone(r)

    def test_agendar_reuniao_horario_fora_expediente(self):
        """Reunião antes das 8:00 deve ser rejeitada pela validação da Agenda."""
        self._setup_sala_e_col()
        # Verifica que Sala e Colaborador existem (rejeição vem da validação de horário)
        self.assertIsNotNone(self.ger.buscar_sala_por_numero(101))
        self.assertIsNotNone(self.ger.buscar_colaborador_por_nome("Ana"))
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 7.0, 9.0,
            "Muito cedo", ["Ana"],
        )
        self.assertIsNone(r, "Reunião antes das 8h deve ser rejeitada pela Agenda")

    def test_agendar_reuniao_duracao_excessiva(self):
        """Reunião com mais de 4 horas deve ser rejeitada."""
        self._setup_sala_e_col()
        self.assertIsNotNone(self.ger.buscar_sala_por_numero(101))
        self.assertIsNotNone(self.ger.buscar_colaborador_por_nome("Ana"))
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 8.0, 13.0,  # 5 horas > 4
            "Muito longa", ["Ana"],
        )
        self.assertIsNone(r, "Reuniões com mais de 4h devem ser rejeitadas")

    def test_agendar_reuniao_horario_invalido_minutos(self):
        self._setup_sala_e_col()
        with self.assertRaises(ValidacaoHorarioError):
            self.ger.agendar_reuniao(
                101, "Ana", "15/06/2026", 9.60, 11.0,  # 9.60 inválido
                "Minutos inválidos", ["Ana"],
            )

    def test_rejeicao_sobreposicao(self):
        self._setup_sala_e_col()
        # Primeira reunião: 9:00 - 11:00
        r1 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 11.0,
            "Primeira", ["Ana"],
        )
        self.assertIsNotNone(r1)
        # Segunda reunião: 10:00 - 12:00 → sobrepõe
        r2 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 10.0, 12.0,
            "Sobreposta", ["Ana"],
        )
        self.assertIsNone(r2)

    def test_capacidade_no_limite(self):
        """Capacidade exatamente igual ao número de participantes deve ser aceita."""
        self.ger.adicionar_sala(101, "Hall", 3, [])
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 10.0,
            "Cheia", ["A", "B", "C"],  # 3 = 3
        )
        self.assertIsNotNone(r)

    # ---- Testes de context manager ----

    def test_context_manager_operacoes_funcionam_dentro_do_bloco(self):
        """Operações funcionam enquanto o context manager está ativo."""
        with GerenciadorReunioes(":memory:") as ger:
            sala = ger.adicionar_sala(1, "Test", 10, [])
            self.assertIsNotNone(sala)
            self.assertEqual(sala.numero, 1)

    def test_context_manager_fecha_conexao(self):
        """Após sair do bloco 'with', operações lançam erro."""
        ger = GerenciadorReunioes(":memory:")
        with ger:
            ger.adicionar_sala(1, "Test", 10, [])
        # Após __exit__, a conexão deve estar fechada
        with self.assertRaises(Exception):
            ger.adicionar_sala(2, "Deve falhar", 5, [])

    # ---- Persistência entre sessões ----

    def test_persistencia_entre_sessoes(self):
        """Dados escritos em uma sessão devem ser visíveis na próxima.

        Também verifica que contadores de PK continuam de onde pararam
        em vez de resetar para 1.
        """
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            # Sessão 1: popular dados
            with GerenciadorReunioes(db_path) as g1:
                g1.adicionar_sala(101, "Hall", 20, ["Projetor"])
                g1.adicionar_sala(102, "Lab", 10, [])
                g1.adicionar_colaborador("Ana", "TI", "ana@ex.com")
                g1.adicionar_colaborador("Bruno", "RH", "bruno@ex.com")
                g1.agendar_reuniao(
                    101, "Ana", "15/06/2026", 9.0, 11.0,
                    "Planejamento", ["Ana", "Bruno"],
                )

            # Sessão 2: verificar que tudo foi carregado e PKs continuam
            with GerenciadorReunioes(db_path) as g2:
                # Dados carregados do banco
                self.assertEqual(len(g2.listar_salas()), 2)
                self.assertEqual(len(g2.listar_colaboradores()), 2)
                self.assertEqual(len(g2._agenda.reunioes), 1)

                # Verificar sala carregada com atributos corretos
                sala = g2.buscar_sala_por_numero(101)
                self.assertIsNotNone(sala)
                self.assertEqual(sala.localizacao, "Hall")
                self.assertEqual(sala.capacidade, 20)

                # Verificar colaborador carregado
                col = g2.buscar_colaborador_por_nome("Ana")
                self.assertIsNotNone(col)
                self.assertEqual(col.email, "ana@ex.com")

                # Nova sala recebe PK=3, não 1
                s3 = g2.adicionar_sala(103, "Auditorio", 50, [])
                self.assertEqual(s3.id, 3,
                                 "PK deve continuar de MAX(sid)+1, não resetar para 1")

                # Novo colaborador recebe PK=3, não 1
                c3 = g2.adicionar_colaborador("Carlos", "Vendas", "c@v.com")
                self.assertEqual(c3.id, 3)

                # Detecção de sobreposição funciona entre sessões
                # Sala 101 está reservada 9:00-11:00 da sessão 1
                r = g2.agendar_reuniao(
                    101, "Bruno", "15/06/2026", 10.0, 12.0,
                    "Sobreposta", ["Bruno"],
                )
                self.assertIsNone(r, "Sobreposição entre sessões deve ser rejeitada")
        finally:
            os.unlink(db_path)

    def test_formatos_data_validos(self):
        self._setup_sala_e_col()
        datas_validas = [
            "01/01/2026",
            "31/12/2026",
            "29/02/2028",   # ano bissexto
            "15/06/2026",
            "28/02/2026",   # fronteira de ano não-bissexto
        ]
        for data in datas_validas:
            with self.subTest(data=data):
                r = self.ger.agendar_reuniao(
                    101, "Ana", data, 9.0, 10.0, "Teste data", ["A"],
                )
                self.assertIsNotNone(r, f"Data {data} deveria ser válida")

    def test_data_invalida_30_fevereiro(self):
        self._setup_sala_e_col()
        with self.assertRaises(DataInvalidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "30/02/2026", 9.0, 10.0,
                "Data inválida", ["A"],
            )

    # ---- Correção dos campos da Reuniao ----

    def test_reuniao_numero_sala_visivel_ao_usuario(self):
        """Reuniao.numero_sala armazena o número que o usuário vê."""
        self.ger.adicionar_sala(505, "Sala 505", 30, [])
        self.ger.adicionar_colaborador("Joao", "Eng", "j@e.com")
        r = self.ger.agendar_reuniao(
            505, "Joao", "15/06/2026", 9.0, 10.0,
            "Teste numero", ["A"],
        )
        self.assertEqual(r.numero_sala, 505)
        # sala_id é a PK interna, diferente de numero
        self.assertEqual(r.sala_id, 1)

    def test_reuniao_colaborador_nome_preservado(self):
        """Reuniao armazena o nome de exibição do colaborador."""
        self.ger.adicionar_sala(101, "Hall", 20, [])
        self.ger.adicionar_colaborador("Maria Silva", "RH", "m@rh.com")
        r = self.ger.agendar_reuniao(
            101, "Maria Silva", "15/06/2026", 9.0, 10.0,
            "Teste nome", ["A"],
        )
        self.assertEqual(r.colaborador_nome, "Maria Silva")


if __name__ == "__main__":
    unittest.main()
