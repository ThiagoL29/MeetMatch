# tests/unit/test_criacao.py
"""Testes unitários de criação de entidades: Colaborador, Sala e Reuniao.

Estes testes verificam comportamento puro de dataclasses — sem banco de dados,
sem I/O, sem Gerenciador. Para testes de integração (com SQLite e
GerenciadorReunioes), veja tests/integration/test_criacao.py.
"""

import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from colaboradores import Colaborador
from sala import Sala
from agenda import Reuniao


# =============================================================================
# Testes da dataclass Colaborador
# =============================================================================

class TestCriacaoColaborador(unittest.TestCase):
    """Testes unitários para criação da dataclass Colaborador."""

    def test_cria_colaborador_dataclass_valido(self):
        """A dataclass Colaborador deve armazenar todos os campos corretamente."""
        col = Colaborador(id=1, nome="Ana Costa", departamento="TI",
                          email="ana.costa@empresa.com")
        self.assertEqual(col.id, 1)
        self.assertEqual(col.nome, "Ana Costa")
        self.assertEqual(col.departamento, "TI")
        self.assertEqual(col.email, "ana.costa@empresa.com")

    def test_cria_colaborador_nome_com_acentos(self):
        """Nomes com caracteres acentuados devem ser preservados."""
        col = Colaborador(id=1, nome="João Étore", departamento="RH",
                          email="joao@ex.com")
        self.assertEqual(col.nome, "João Étore")

    def test_cria_colaborador_nome_composto(self):
        """Nomes compostos (múltiplas palavras) devem ser tratados corretamente."""
        col = Colaborador(id=2, nome="Maria das Graças Silva",
                          departamento="Financeiro", email="maria@ex.com")
        self.assertIn("Graças", col.nome)

    def test_colaborador_repr_contem_campos(self):
        """__repr__ deve incluir os valores dos campos principais."""
        col = Colaborador(id=5, nome="Teste", departamento="TI",
                          email="t@t.com")
        rep = repr(col)
        self.assertIsInstance(rep, str)
        self.assertIn("Teste", rep)
        self.assertIn("TI", rep)

    def test_colaborador_eq_compara_por_valor(self):
        """Igualdade de dataclass é estrutural (baseada em valor)."""
        a = Colaborador(id=1, nome="X", departamento="D", email="e")
        b = Colaborador(id=1, nome="X", departamento="D", email="e")
        c = Colaborador(id=2, nome="X", departamento="D", email="e")
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)


# =============================================================================
# Testes da dataclass Sala
# =============================================================================

class TestCriacaoSala(unittest.TestCase):
    """Testes unitários para criação da dataclass Sala."""

    def test_cria_sala_dataclass_valida(self):
        """A dataclass Sala deve armazenar todos os campos corretamente."""
        sala = Sala(id=1, numero=101, localizacao="Hall Principal",
                    capacidade=20, equipamentos=["Projetor", "Microfone"])
        self.assertEqual(sala.id, 1)
        self.assertEqual(sala.numero, 101)
        self.assertEqual(sala.localizacao, "Hall Principal")
        self.assertEqual(sala.capacidade, 20)
        self.assertListEqual(sala.equipamentos, ["Projetor", "Microfone"])

    def test_cria_sala_sem_equipamentos(self):
        """Sala sem equipamentos (lista vazia) deve funcionar."""
        sala = Sala(id=1, numero=200, localizacao="Sala Vazia",
                    capacidade=5)
        self.assertEqual(sala.equipamentos, [])

    def test_cria_sala_equipamentos_padrao_vazio(self):
        """Lista de equipamentos padrão é vazia."""
        sala = Sala(id=1, numero=300, localizacao="Sala Nua", capacidade=10)
        self.assertEqual(sala.equipamentos, [])

    def test_sala_repr_contem_campos(self):
        """__repr__ deve incluir os valores dos campos principais."""
        sala = Sala(id=3, numero=303, localizacao="Prédio A",
                    capacidade=25, equipamentos=["TV", "Projetor"])
        rep = repr(sala)
        self.assertIsInstance(rep, str)
        self.assertIn("303", rep)
        self.assertIn("Prédio A", rep)
        self.assertIn("TV", rep)

    def test_sala_eq_compara_por_valor(self):
        """Igualdade de dataclass é estrutural (baseada em valor)."""
        a = Sala(id=1, numero=101, localizacao="Hall", capacidade=20)
        b = Sala(id=1, numero=101, localizacao="Hall", capacidade=20)
        c = Sala(id=2, numero=101, localizacao="Hall", capacidade=20)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)


# =============================================================================
# Testes da dataclass Reuniao
# =============================================================================

class TestCriacaoReuniaoDataclass(unittest.TestCase):
    """Testes unitários para criação da dataclass Reuniao e campos computados."""

    def test_cria_reuniao_dataclass_valida(self):
        """A dataclass Reuniao deve armazenar todos os campos e computar num_participantes."""
        r = Reuniao(
            sala_id=1, numero_sala=101, colaborador_nome="Ana",
            hora_inicio=540, hora_fim=600, data="15/06/2026",
            titulo="Reunião de Planejamento",
            participantes=["Ana", "Bruno", "Carla"],
        )
        self.assertEqual(r.sala_id, 1)
        self.assertEqual(r.numero_sala, 101)
        self.assertEqual(r.colaborador_nome, "Ana")
        self.assertEqual(r.hora_inicio, 540)
        self.assertEqual(r.hora_fim, 600)
        self.assertEqual(r.data, "15/06/2026")
        self.assertEqual(r.titulo, "Reunião de Planejamento")
        self.assertEqual(r.num_participantes, 3)

    def test_cria_reuniao_participantes_vazios(self):
        """Reunião sem participantes deve ter num_participantes=0."""
        r = Reuniao(
            sala_id=1, numero_sala=101, colaborador_nome="Ana",
            hora_inicio=540, hora_fim=600, data="15/06/2026",
            titulo="Sozinho", participantes=[],
        )
        self.assertEqual(r.num_participantes, 0)

    def test_cria_reuniao_um_participante(self):
        """Reunião com um único participante."""
        r = Reuniao(
            sala_id=1, numero_sala=101, colaborador_nome="Ana",
            hora_inicio=540, hora_fim=600, data="15/06/2026",
            titulo="Individual", participantes=["Ana"],
        )
        self.assertEqual(r.num_participantes, 1)

    def test_cria_reuniao_muitos_participantes(self):
        """Reunião com lista grande de participantes deve ter contagem correta."""
        participantes = [f"Pessoa{i}" for i in range(100)]
        r = Reuniao(
            sala_id=1, numero_sala=101, colaborador_nome="Ana",
            hora_inicio=540, hora_fim=600, data="15/06/2026",
            titulo="Grande", participantes=participantes,
        )
        self.assertEqual(r.num_participantes, 100)

    def test_repr_nao_dispara_excecao(self):
        """__repr__ não deve lançar exceção mesmo com valores incomuns."""
        r = Reuniao(
            sala_id=1, numero_sala=101, colaborador_nome="Ana",
            hora_inicio=0, hora_fim=1439, data="01/01/2026",
            titulo="Título com 'aspas' e \"aspas duplas\"",
            participantes=["Ana", "Bruno"],
        )
        rep = repr(r)
        self.assertIsInstance(rep, str)
        self.assertIn("Reuniao", rep)

    def test_num_participantes_derivado_dos_participantes(self):
        """num_participantes é um campo computado (__post_init__), não armazenado."""
        r = Reuniao(
            sala_id=1, numero_sala=101, colaborador_nome="Ana",
            hora_inicio=540, hora_fim=600, data="15/06/2026",
            titulo="Contagem", participantes=["A", "B", "C", "D"],
        )
        self.assertEqual(r.num_participantes, 4)
        # Adicionar à lista após construção NÃO deve atualizar a contagem
        r.participantes.append("E")
        self.assertEqual(r.num_participantes, 4)


if __name__ == "__main__":
    unittest.main()
