# tests/integration/test_criacao.py
"""Testes de integração dos fluxos de criação via GerenciadorReunioes.

Estes testes usam banco SQLite em memória através do GerenciadorReunioes,
cobrindo os caminhos completos de criação de usuários, salas e reuniões,
incluindo comportamentos inesperados como:
- Colaborador ou sala inexistente ao agendar reunião
- Violações de capacidade, datas/horários inválidos
- Sobreposições e casos limite de horário

Para testes unitários das dataclasses, veja tests/unit/test_criacao.py.
"""

import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from gerenciador import GerenciadorReunioes
from utils.horario import horario_float_para_minutos
from utils.excecoes import (
    CapacidadeExcedidaError,
    ColaboradorNaoEncontradoError,
    DataInvalidaError,
    SalaDuplicadaError,
    SalaNaoEncontradaError,
    ValidacaoHorarioError,
)


# =============================================================================
# Criação de Colaborador via Gerenciador
# =============================================================================

class TestCriacaoColaboradorGerenciador(unittest.TestCase):
    """Testes de integração para criação de colaborador via GerenciadorReunioes."""

    def setUp(self):
        self.ger = GerenciadorReunioes(":memory:")

    def tearDown(self):
        self.ger.fechar()

    def test_cria_colaborador_via_gerenciador(self):
        """Gerenciador deve persistir e retornar um Colaborador completo."""
        col = self.ger.adicionar_colaborador("Bruno", "Vendas", "bruno@vendas.com")
        self.assertEqual(col.nome, "Bruno")
        self.assertEqual(col.departamento, "Vendas")
        self.assertEqual(col.email, "bruno@vendas.com")
        self.assertIsInstance(col.id, int)
        self.assertGreater(col.id, 0)

    def test_cria_multiplos_colaboradores_ids_sequenciais(self):
        """Cada novo colaborador deve receber um ID sequencial."""
        c1 = self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        c2 = self.ger.adicionar_colaborador("Bruno", "RH", "bruno@ex.com")
        c3 = self.ger.adicionar_colaborador("Carlos", "Vendas", "carlos@ex.com")
        self.assertEqual(c1.id, 1)
        self.assertEqual(c2.id, 2)
        self.assertEqual(c3.id, 3)

    def test_cria_colaborador_nome_repetido(self):
        """Adicionar dois colaboradores com o mesmo nome sobrescreve silenciosamente
        (comportamento atual — o segundo substitui o primeiro no dicionário)."""
        c1 = self.ger.adicionar_colaborador("Ana", "TI", "ana@ti.com")
        c2 = self.ger.adicionar_colaborador("Ana", "RH", "ana@rh.com")
        self.assertEqual(c1.nome, "Ana")
        self.assertEqual(c2.nome, "Ana")
        encontrado = self.ger.buscar_colaborador_por_nome("Ana")
        self.assertEqual(encontrado.email, "ana@rh.com")

    def test_cria_colaborador_campos_nao_vazios(self):
        """Campos do colaborador devem corresponder exatamente ao que foi passado."""
        col = self.ger.adicionar_colaborador("Zé", "Obras", "ze@obras.com")
        self.assertTrue(col.nome)
        self.assertTrue(col.departamento)
        self.assertTrue(col.email)

    def test_busca_colaborador_recem_criado(self):
        """Colaborador recém-criado deve ser encontrável pelo nome."""
        self.ger.adicionar_colaborador("Diana", "Marketing", "diana@mkt.com")
        encontrado = self.ger.buscar_colaborador_por_nome("Diana")
        self.assertIsNotNone(encontrado)
        self.assertEqual(encontrado.departamento, "Marketing")
        self.assertEqual(encontrado.email, "diana@mkt.com")

    def test_busca_colaborador_inexistente(self):
        """Buscar colaborador desconhecido retorna None."""
        self.assertIsNone(self.ger.buscar_colaborador_por_nome("Fantasma"))

    def test_lista_colaboradores_vazia(self):
        """Listar colaboradores em sistema novo retorna lista vazia."""
        self.assertEqual(self.ger.listar_colaboradores(), [])

    def test_lista_colaboradores_apos_criacoes(self):
        """Lista deve conter todos os colaboradores criados."""
        self.ger.adicionar_colaborador("A", "D1", "a@d1.com")
        self.ger.adicionar_colaborador("B", "D2", "b@d2.com")
        self.ger.adicionar_colaborador("C", "D3", "c@d3.com")
        lista = self.ger.listar_colaboradores()
        self.assertEqual(len(lista), 3)
        nomes = {c.nome for c in lista}
        self.assertSetEqual(nomes, {"A", "B", "C"})


# =============================================================================
# Criação de Sala via Gerenciador
# =============================================================================

class TestCriacaoSalaGerenciador(unittest.TestCase):
    """Testes de integração para criação de sala via GerenciadorReunioes."""

    def setUp(self):
        self.ger = GerenciadorReunioes(":memory:")

    def tearDown(self):
        self.ger.fechar()

    def test_cria_sala_via_gerenciador(self):
        """Gerenciador deve persistir e retornar uma Sala completa."""
        sala = self.ger.adicionar_sala(101, "Hall", 30, ["Projetor", "TV"])
        self.assertEqual(sala.numero, 101)
        self.assertEqual(sala.localizacao, "Hall")
        self.assertEqual(sala.capacidade, 30)
        self.assertIn("Projetor", sala.equipamentos)
        self.assertIn("TV", sala.equipamentos)

    def test_cria_sala_duplicada_lanca_excecao(self):
        """Adicionar sala com número existente deve lançar SalaDuplicadaError."""
        self.ger.adicionar_sala(101, "Hall", 20, [])
        with self.assertRaises(SalaDuplicadaError) as ctx:
            self.ger.adicionar_sala(101, "Outra", 10, [])
        self.assertIn("101", str(ctx.exception))

    def test_cria_multiplas_salas_distintas(self):
        """Criar salas com números diferentes deve funcionar."""
        s1 = self.ger.adicionar_sala(101, "A", 10, [])
        s2 = self.ger.adicionar_sala(102, "B", 20, [])
        s3 = self.ger.adicionar_sala(103, "C", 30, [])
        self.assertNotEqual(s1.id, s2.id)
        self.assertNotEqual(s2.id, s3.id)
        self.assertEqual(len(self.ger.listar_salas()), 3)

    def test_cria_sala_ids_sequenciais(self):
        """IDs das salas devem ser sequenciais."""
        s1 = self.ger.adicionar_sala(101, "A", 10, [])
        s2 = self.ger.adicionar_sala(102, "B", 10, [])
        s3 = self.ger.adicionar_sala(103, "C", 10, [])
        self.assertEqual(s1.id, 1)
        self.assertEqual(s2.id, 2)
        self.assertEqual(s3.id, 3)

    def test_cria_sala_localizacao_com_caracteres_especiais(self):
        """Localização com caracteres especiais/acentuados deve ser preservada."""
        sala = self.ger.adicionar_sala(300, "Prédio 3 — Ala Norte (Térreo)", 40, [])
        self.assertIn("Prédio", sala.localizacao)
        self.assertIn("Térreo", sala.localizacao)

    def test_cria_sala_muitos_equipamentos(self):
        """Sala com muitos equipamentos deve armazenar todos."""
        equipamentos = [f"Equip{i}" for i in range(20)]
        sala = self.ger.adicionar_sala(500, "Lab", 10, equipamentos)
        self.assertEqual(len(sala.equipamentos), 20)

    def test_busca_sala_recem_criada(self):
        """Sala recém-criada deve ser encontrável pelo número."""
        self.ger.adicionar_sala(202, "Sala B", 15, ["Ar-condicionado"])
        encontrada = self.ger.buscar_sala_por_numero(202)
        self.assertIsNotNone(encontrada)
        self.assertEqual(encontrada.localizacao, "Sala B")
        self.assertEqual(encontrada.capacidade, 15)

    def test_busca_sala_inexistente(self):
        """Buscar número de sala desconhecido retorna None."""
        self.assertIsNone(self.ger.buscar_sala_por_numero(9999))

    def test_lista_salas_vazia(self):
        """Listar salas em sistema novo retorna lista vazia."""
        self.assertEqual(self.ger.listar_salas(), [])


# =============================================================================
# Criação de Reunião via Gerenciador (orquestração completa)
# =============================================================================

class TestCriacaoReuniaoGerenciador(unittest.TestCase):
    """Testes de integração para criação de reunião via GerenciadorReunioes."""

    def setUp(self):
        self.ger = GerenciadorReunioes(":memory:")

    def tearDown(self):
        self.ger.fechar()

    def _setup_sala_e_col(self, numero_sala=101, capacidade=20):
        """Auxiliar: adiciona uma sala e um colaborador."""
        sala = self.ger.adicionar_sala(numero_sala, "Hall", capacidade, ["Projetor"])
        col = self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        return sala, col

    # --- Caminhos de criação bem-sucedidos ---

    def test_agendar_reuniao_caminho_feliz(self):
        """Caminho feliz completo: sala e colaborador existem, dados válidos."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="15/06/2026", hora_inicio=9.0, hora_fim=11.0,
            titulo="Planejamento Sprint",
            participantes=["Ana", "Bruno", "Carla"],
        )
        self.assertIsNotNone(r)
        self.assertEqual(r.titulo, "Planejamento Sprint")
        self.assertEqual(r.colaborador_nome, "Ana")
        self.assertEqual(r.numero_sala, 101)
        self.assertEqual(r.hora_inicio, horario_float_para_minutos(9.0))
        self.assertEqual(r.hora_fim, horario_float_para_minutos(11.0))
        self.assertEqual(r.num_participantes, 3)

    def test_agendar_reuniao_sem_participantes(self):
        """Reunião com lista vazia de participantes deve ser criada."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="15/06/2026", hora_inicio=9.0, hora_fim=10.0,
            titulo="Avisos", participantes=[],
        )
        self.assertIsNotNone(r)
        self.assertEqual(r.num_participantes, 0)

    def test_agendar_reuniao_participante_unico(self):
        """Reunião com um único participante."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="20/06/2026", hora_inicio=14.0, hora_fim=15.0,
            titulo="1:1", participantes=["Ana"],
        )
        self.assertIsNotNone(r)
        self.assertEqual(r.num_participantes, 1)

    def test_agendar_reuniao_no_limite_da_capacidade(self):
        """Reunião com capacidade exatamente igual à da sala deve ser aceita."""
        self.ger.adicionar_sala(101, "Hall", 5, [])
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="15/06/2026", hora_inicio=9.0, hora_fim=10.0,
            titulo="Sala Cheia", participantes=["A", "B", "C", "D", "E"],
        )
        self.assertIsNotNone(r)

    def test_agendar_reuniao_horario_limite_inicio_8_fim_18(self):
        """Reunião de 08:00 às 18:00 deve ser rejeitada pela regra de duração máxima."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="15/06/2026", hora_inicio=8.0, hora_fim=18.0,
            titulo="Dia inteiro", participantes=["Ana"],
        )
        self.assertIsNone(r)

    def test_agendar_reuniao_inicio_8_fim_12_exatamente_4h(self):
        """Reunião exatamente no limite de 4 horas deve ser aceita."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="15/06/2026", hora_inicio=8.0, hora_fim=12.0,
            titulo="4 horas exatas", participantes=["Ana"],
        )
        self.assertIsNotNone(r)
        duracao = r.hora_fim - r.hora_inicio
        self.assertEqual(duracao, 240)

    def test_agendar_reuniao_titulo_com_caracteres_especiais(self):
        """Título com caracteres especiais/acentuados deve ser armazenado corretamente."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            numero_sala=101, nome_colaborador="Ana",
            data="15/06/2026", hora_inicio=9.0, hora_fim=10.0,
            titulo="Reunião — 1º Trimestre (2026): Metas & OKRs",
            participantes=["Ana"],
        )
        self.assertIsNotNone(r)
        self.assertIn("1º Trimestre", r.titulo)

    def test_agendar_multiplas_reunioes_mesma_sala_horarios_diferentes(self):
        """Múltiplas reuniões na mesma sala em horários diferentes devem funcionar."""
        self._setup_sala_e_col()
        r1 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 8.0, 9.0, "R1", ["Ana"],
        )
        r2 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 10.0, "R2", ["Ana"],
        )
        r3 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 10.0, 11.0, "R3", ["Ana"],
        )
        self.assertIsNotNone(r1)
        self.assertIsNotNone(r2)
        self.assertIsNotNone(r3)

    def test_agendar_reunioes_salas_diferentes_mesmo_horario(self):
        """Reuniões simultâneas em salas diferentes devem ser permitidas."""
        self.ger.adicionar_sala(101, "Sala A", 20, [])
        self.ger.adicionar_sala(102, "Sala B", 20, [])
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        self.ger.adicionar_colaborador("Bruno", "RH", "bruno@ex.com")

        r1 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 11.0, "Sala A", ["Ana"],
        )
        r2 = self.ger.agendar_reuniao(
            102, "Bruno", "15/06/2026", 9.0, 11.0, "Sala B", ["Bruno"],
        )
        self.assertIsNotNone(r1)
        self.assertIsNotNone(r2)

    # --- Caminhos de erro / comportamentos inesperados ---

    def test_agendar_reuniao_colaborador_inexistente(self):
        """Agendar reunião com colaborador inexistente deve lançar
        ColaboradorNaoEncontradoError."""
        self.ger.adicionar_sala(101, "Hall", 20, [])
        with self.assertRaises(ColaboradorNaoEncontradoError) as ctx:
            self.ger.agendar_reuniao(
                101, "Fantasma", "15/06/2026", 9.0, 11.0,
                "Quem é?", ["Ana"],
            )
        self.assertIn("Fantasma", str(ctx.exception))

    def test_agendar_reuniao_sala_inexistente(self):
        """Agendar reunião em sala inexistente deve lançar
        SalaNaoEncontradaError."""
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        with self.assertRaises(SalaNaoEncontradaError) as ctx:
            self.ger.agendar_reuniao(
                999, "Ana", "15/06/2026", 9.0, 11.0,
                "Onde?", ["Ana"],
            )
        self.assertIn("999", str(ctx.exception))

    def test_agendar_reuniao_sala_e_colaborador_inexistentes(self):
        """Quando ambos não existem, SalaNaoEncontradaError é lançado primeiro
        (sala é validada antes do colaborador)."""
        with self.assertRaises(SalaNaoEncontradaError):
            self.ger.agendar_reuniao(
                999, "Fantasma", "15/06/2026", 9.0, 11.0,
                "Nada existe", ["Ana"],
            )

    def test_agendar_reuniao_capacidade_excedida_um_participante(self):
        """Sala com capacidade=1, 2 participantes → CapacidadeExcedidaError."""
        self.ger.adicionar_sala(101, "Sala Minúscula", 1, [])
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        with self.assertRaises(CapacidadeExcedidaError) as ctx:
            self.ger.agendar_reuniao(
                101, "Ana", "15/06/2026", 9.0, 10.0,
                "Superlotada", ["Ana", "Bruno"],
            )
        self.assertEqual(ctx.exception.capacidade, 1)
        self.assertEqual(ctx.exception.participantes, 2)

    def test_agendar_reuniao_capacidade_excedida_muitos(self):
        """Violação grande de capacidade deve reportar números corretos."""
        self.ger.adicionar_sala(101, "Sala Pequena", 5, [])
        self.ger.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        participantes = [f"P{i}" for i in range(50)]
        with self.assertRaises(CapacidadeExcedidaError) as ctx:
            self.ger.agendar_reuniao(
                101, "Ana", "15/06/2026", 9.0, 10.0,
                "Muito cheia", participantes,
            )
        self.assertEqual(ctx.exception.capacidade, 5)
        self.assertEqual(ctx.exception.participantes, 50)

    def test_agendar_reuniao_data_invalida_texto(self):
        """Texto que não é data deve lançar DataInvalidaError."""
        self._setup_sala_e_col()
        with self.assertRaises(DataInvalidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "amanhã", 9.0, 11.0,
                "Data textual", ["Ana"],
            )

    def test_agendar_reuniao_data_formato_iso(self):
        """Formato ISO AAAA-MM-DD deve lançar DataInvalidaError
        (sistema espera DD/MM/AAAA)."""
        self._setup_sala_e_col()
        with self.assertRaises(DataInvalidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "2026-06-15", 9.0, 11.0,
                "Formato ISO", ["Ana"],
            )

    def test_agendar_reuniao_data_mes_13(self):
        """Mês 13 é inválido → DataInvalidaError."""
        self._setup_sala_e_col()
        with self.assertRaises(DataInvalidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "15/13/2026", 9.0, 11.0,
                "Mês 13", ["Ana"],
            )

    def test_agendar_reuniao_data_dia_32(self):
        """Dia 32 é inválido → DataInvalidaError."""
        self._setup_sala_e_col()
        with self.assertRaises(DataInvalidaError):
            self.ger.agendar_reuniao(
                101, "Ana", "32/01/2026", 9.0, 11.0,
                "Dia 32", ["Ana"],
            )

    def test_agendar_reuniao_horario_minutos_invalidos(self):
        """Minutos >= 60 deve lançar ValidacaoHorarioError."""
        self._setup_sala_e_col()
        with self.assertRaises(ValidacaoHorarioError):
            self.ger.agendar_reuniao(
                101, "Ana", "15/06/2026", 9.75, 11.0,
                "Minutos inválidos", ["Ana"],
            )

    def test_agendar_reuniao_horario_negativo(self):
        """Hora negativa deve lançar ValidacaoHorarioError."""
        self._setup_sala_e_col()
        with self.assertRaises(ValidacaoHorarioError):
            self.ger.agendar_reuniao(
                101, "Ana", "15/06/2026", -1.0, 11.0,
                "Hora negativa", ["Ana"],
            )

    # --- Cenários de sobreposição ---

    def test_agendar_reuniao_sobreposicao_parcial(self):
        """Sobreposição parcial (início durante reunião existente) → rejeitada."""
        self._setup_sala_e_col()
        self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 11.0, "Primeira", ["Ana"],
        )
        r2 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 10.0, 12.0, "Sobreposta", ["Ana"],
        )
        self.assertIsNone(r2)

    def test_agendar_reuniao_sobreposicao_contida(self):
        """Reunião totalmente contida em outra existente → rejeitada."""
        self._setup_sala_e_col()
        self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 12.0, "Grande", ["Ana"],
        )
        r2 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 10.0, 11.0, "Dentro", ["Ana"],
        )
        self.assertIsNone(r2)

    def test_agendar_reuniao_sobreposicao_abrangente(self):
        """Nova reunião que engloba totalmente uma existente → rejeitada."""
        self._setup_sala_e_col()
        self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 10.0, 11.0, "Pequena", ["Ana"],
        )
        r2 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 12.0, "Engloba", ["Ana"],
        )
        self.assertIsNone(r2)

    def test_agendar_reuniao_sobreposicao_mesmo_horario(self):
        """Horário exatamente igual → rejeitada como sobreposição."""
        self._setup_sala_e_col()
        self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 10.0, "Primeira", ["Ana"],
        )
        r2 = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 10.0, "Igual", ["Ana"],
        )
        self.assertIsNone(r2)

    # --- Validação de horário ---

    def test_agendar_reuniao_hora_inicio_posterior_fim(self):
        """Início depois do fim → rejeitado (horários invertidos)."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 14.0, 9.0,
            "Invertido", ["Ana"],
        )
        self.assertIsNone(r)

    def test_agendar_reuniao_hora_inicio_igual_fim(self):
        """Início == fim → rejeitado (duração zero)."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 10.0, 10.0,
            "Zero", ["Ana"],
        )
        self.assertIsNone(r)

    def test_agendar_reuniao_fora_do_expediente_muito_cedo(self):
        """Reunião começando antes das 8:00 → rejeitada."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 6.0, 8.0,
            "Madrugada", ["Ana"],
        )
        self.assertIsNone(r)

    def test_agendar_reuniao_fora_do_expediente_muito_tarde(self):
        """Reunião terminando depois das 18:00 → rejeitada."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 17.0, 19.0,
            "Noite", ["Ana"],
        )
        self.assertIsNone(r)

    def test_agendar_reuniao_duracao_acima_do_maximo(self):
        """Reunião > 4 horas → rejeitada."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 8.0, 13.0,
            "Maratona", ["Ana"],
        )
        self.assertIsNone(r)

    def test_agendar_reuniao_duracao_4h01min_rejeitada(self):
        """Reunião de 4h01 (241 min) > 240 min → rejeitada."""
        self._setup_sala_e_col()
        r = self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 8.0, 12.01,
            "4h01", ["Ana"],
        )
        self.assertIsNone(r)

    # --- Persistência / consistência ---

    def test_cria_reuniao_sem_sala_nem_colaborador(self):
        """Tentar agendar sem sala nem colaborador existentes."""
        with self.assertRaises(SalaNaoEncontradaError):
            self.ger.agendar_reuniao(
                404, "Ninguem", "15/06/2026", 9.0, 10.0,
                "Nada existe", ["Ana"],
            )

    def test_reuniao_persiste_corretamente(self):
        """Após criação, dados da reunião devem sobreviver na Agenda interna."""
        self._setup_sala_e_col()
        self.ger.agendar_reuniao(
            101, "Ana", "15/06/2026", 9.0, 10.0,
            "Persistência", ["Ana", "Bruno"],
        )
        reunioes = self.ger._agenda.reunioes
        self.assertEqual(len(reunioes), 1)
        self.assertEqual(reunioes[0].titulo, "Persistência")
        self.assertEqual(reunioes[0].colaborador_nome, "Ana")


if __name__ == "__main__":
    unittest.main()
