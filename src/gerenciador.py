# gerenciador.py
"""Orquestrador da aplicação — centraliza toda a lógica de negócio e persistência.

`GerenciadorReunioes` é o ponto de entrada único para todas as operações:
gerencia a conexão com o banco, estado em memória (salas, colaboradores,
reuniões), geração de IDs e delega validação de horários/sobreposições à `Agenda`.

Uso:
    with GerenciadorReunioes() as gerenciador:
        sala = gerenciador.adicionar_sala(101, "Hall", 20, ["Projetor"])
        col = gerenciador.adicionar_colaborador("Ana", "TI", "ana@ex.com")
        gerenciador.agendar_reuniao(101, "Ana", "01/01/2026", 9.0, 11.0,
                                     "Planejamento", ["Ana", "Bruno"])
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Optional

from agenda import Agenda, Reuniao
from colaboradores import Colaborador
from utils.excecoes import (
    CapacidadeExcedidaError,
    ColaboradorNaoEncontradoError,
    DataInvalidaError,
    SalaDuplicadaError,
    SalaNaoEncontradaError,
    ValidacaoHorarioError,
)
from sala import Sala
from utils.horario import horario_float_para_minutos, minutos_para_horario_float


class GerenciadorReunioes:
    """Orquestra toda a lógica de negócio e persistência do sistema de reuniões.

    Gerencia a conexão com o banco, dicionários de entidades em memória,
    contadores de ID e delega validação de horários/sobreposições à Agenda.
    """

    def __init__(self, db_path: str = "agenda.db") -> None:
        self._conn = sqlite3.connect(db_path)
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._agenda = Agenda()

        # Estado em memória: dicionários para busca O(1)
        self._salas: dict[int, Sala] = {}                  # numero -> Sala
        self._colaboradores: dict[str, Colaborador] = {}   # nome -> Colaborador
        self._colaboradores_by_id: dict[int, Colaborador] = {}  # cid -> Colaborador

        # Contadores de ID (inicializados do banco em _carregar_estado)
        self._prox_id_sala: int = 1
        self._prox_id_colaborador: int = 1

        self._init_db()
        self._migrar_schema()
        self._carregar_estado()

    # ------------------------------------------------------------------
    # Protocolo de context manager (garante fechamento da conexão)
    # ------------------------------------------------------------------

    def __enter__(self) -> GerenciadorReunioes:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.fechar()
        return False  # não suprime exceções

    def fechar(self) -> None:
        """Fecha a conexão com o banco de dados. Seguro chamar múltiplas vezes."""
        if self._conn:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]

    # ------------------------------------------------------------------
    # Inicialização e migração do banco de dados
    # ------------------------------------------------------------------

    def _init_db(self) -> None:
        """Cria as tabelas com o esquema corrigido se não existirem."""
        cur = self._conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Salas (
                sid INTEGER PRIMARY KEY,
                numero INTEGER NOT NULL UNIQUE,
                localizacao TEXT NOT NULL,
                capacidade INTEGER NOT NULL,
                recursos TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Colaboradores (
                cid INTEGER PRIMARY KEY,
                nome TEXT NOT NULL,
                departamento TEXT NOT NULL,
                email TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Agendamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sala_id INTEGER NOT NULL,
                colaborador_id INTEGER NOT NULL,
                titulo TEXT NOT NULL,
                data TEXT NOT NULL,
                hora_inicio INTEGER NOT NULL,
                hora_fim INTEGER NOT NULL,
                FOREIGN KEY(sala_id) REFERENCES Salas(sid),
                FOREIGN KEY(colaborador_id) REFERENCES Colaboradores(cid)
            )
        """)
        # Índices de performance nas colunas FK
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_agendamentos_sala "
            "ON Agendamentos(sala_id)"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_agendamentos_colaborador "
            "ON Agendamentos(colaborador_id)"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_agendamentos_data "
            "ON Agendamentos(data)"
        )
        self._conn.commit()

    def _migrar_schema(self) -> None:
        """Migra esquema legado: Salas.numero TEXT -> INTEGER UNIQUE.

        Detecta se a coluna numero é TEXT inspecionando PRAGMA table_info.
        Se for, recria a tabela Salas com o tipo corrigido, convertendo
        os valores existentes para INTEGER.
        """
        cur = self._conn.cursor()
        info = cur.execute("PRAGMA table_info(Salas)").fetchall()
        for col in info:
            # col: (cid, name, type, notnull, dflt_value, pk)
            if col[1] == "numero" and "TEXT" in col[2].upper():
                self._conn.executescript("""
                    CREATE TABLE IF NOT EXISTS Salas_nova (
                        sid INTEGER PRIMARY KEY,
                        numero INTEGER NOT NULL UNIQUE,
                        localizacao TEXT NOT NULL,
                        capacidade INTEGER NOT NULL,
                        recursos TEXT NOT NULL
                    );
                    INSERT INTO Salas_nova (sid, numero, localizacao, capacidade, recursos)
                    SELECT sid, CAST(numero AS INTEGER), localizacao, capacidade, recursos
                    FROM Salas;
                    DROP TABLE Salas;
                    ALTER TABLE Salas_nova RENAME TO Salas;
                """)
                self._conn.commit()
                return  # migração concluída

    # ------------------------------------------------------------------
    # Carregamento de estado do banco de dados
    # ------------------------------------------------------------------

    def _carregar_estado(self) -> None:
        """Carrega dados persistidos do banco para as estruturas em memória.

        Inicializa os contadores de ID a partir de MAX(sid)/MAX(cid) para
        evitar colisões de PK ao reiniciar. Converte horários float legados
        para minutos inteiros.
        """
        cur = self._conn.cursor()

        # --- Carregar Salas ---
        cur.execute("SELECT sid, numero, localizacao, capacidade, recursos FROM Salas")
        for row in cur.fetchall():
            sid, numero, loc, cap, rec = row
            # numero vem como int do banco migrado, mas trata legado str
            numero = int(numero)
            equip = [e.strip() for e in rec.split(",") if e.strip()]
            sala = Sala(id=sid, numero=numero, localizacao=loc,
                        capacidade=cap, equipamentos=equip)
            self._salas[numero] = sala

        cur.execute("SELECT COALESCE(MAX(sid), 0) FROM Salas")
        self._prox_id_sala = cur.fetchone()[0] + 1

        # --- Carregar Colaboradores ---
        cur.execute("SELECT cid, nome, departamento, email FROM Colaboradores")
        for row in cur.fetchall():
            cid, nome, dept, email = row
            col = Colaborador(id=cid, nome=nome, departamento=dept, email=email)
            self._colaboradores[nome] = col
            self._colaboradores_by_id[cid] = col

        cur.execute("SELECT COALESCE(MAX(cid), 0) FROM Colaboradores")
        self._prox_id_colaborador = cur.fetchone()[0] + 1

        # --- Carregar Agendamentos ---
        cur.execute("""
            SELECT a.id, a.sala_id, a.colaborador_id, a.titulo, a.data,
                   a.hora_inicio, a.hora_fim, s.numero
            FROM Agendamentos a
            JOIN Salas s ON a.sala_id = s.sid
            ORDER BY a.data, a.hora_inicio
        """)
        for row in cur.fetchall():
            (ag_id, sala_id, col_id, titulo, data,
             hora_ini_raw, hora_fim_raw, num_sala) = row

            # Converte horários float legados se necessário
            if isinstance(hora_ini_raw, float):
                try:
                    hora_ini = horario_float_para_minutos(hora_ini_raw)
                except ValueError:
                    hora_ini = int(hora_ini_raw)
            else:
                hora_ini = int(hora_ini_raw)

            if isinstance(hora_fim_raw, float):
                try:
                    hora_fim = horario_float_para_minutos(hora_fim_raw)
                except ValueError:
                    hora_fim = int(hora_fim_raw)
            else:
                hora_fim = int(hora_fim_raw)

            # Resolve nome do colaborador a partir do ID
            col_nome = ""
            if col_id in self._colaboradores_by_id:
                col_nome = self._colaboradores_by_id[col_id].nome

            reuniao = Reuniao(
                sala_id=sala_id,
                numero_sala=int(num_sala) if num_sala is not None else sala_id,
                colaborador_nome=col_nome,
                hora_inicio=hora_ini,
                hora_fim=hora_fim,
                data=data,
                titulo=titulo,
                participantes=[],  # participantes não persistem no esquema atual
            )
            self._agenda.reunioes.append(reuniao)

    # ------------------------------------------------------------------
    # Operações de Sala
    # ------------------------------------------------------------------

    def adicionar_sala(
        self, numero: int, localizacao: str, capacidade: int,
        equipamentos: list[str],
    ) -> Sala:
        """Adiciona uma nova sala.

        Raises:
            SalaDuplicadaError: se já existe uma sala com este número.
        """
        if numero in self._salas:
            raise SalaDuplicadaError(numero)

        sid = self._prox_id_sala
        self._prox_id_sala += 1

        sala = Sala(id=sid, numero=numero, localizacao=localizacao,
                     capacidade=capacidade, equipamentos=equipamentos)

        recursos = ", ".join(equipamentos)
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO Salas (sid, numero, localizacao, capacidade, recursos) "
            "VALUES (?, ?, ?, ?, ?)",
            (sid, numero, localizacao, capacidade, recursos),
        )
        self._conn.commit()
        self._salas[numero] = sala
        return sala

    def buscar_sala_por_numero(self, numero: int) -> Sala | None:
        """Busca uma sala pelo seu número visível ao usuário."""
        return self._salas.get(numero)

    def listar_salas(self) -> list[Sala]:
        """Retorna todas as salas cadastradas."""
        return list(self._salas.values())

    def listar_salas_completo(self) -> None:
        """Exibe todas as salas do banco de dados."""
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM Salas ORDER BY numero")
        rows = cur.fetchall()
        if not rows:
            print("Nenhuma sala cadastrada.")
            return
        for row in rows:
            print(row)

    # ------------------------------------------------------------------
    # Operações de Colaborador
    # ------------------------------------------------------------------

    def adicionar_colaborador(
        self, nome: str, departamento: str, email: str,
    ) -> Colaborador:
        """Adiciona um novo colaborador."""
        cid = self._prox_id_colaborador
        self._prox_id_colaborador += 1

        col = Colaborador(id=cid, nome=nome, departamento=departamento, email=email)
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO Colaboradores (cid, nome, departamento, email) "
            "VALUES (?, ?, ?, ?)",
            (cid, nome, departamento, email),
        )
        self._conn.commit()
        self._colaboradores[nome] = col
        self._colaboradores_by_id[cid] = col
        return col

    def buscar_colaborador_por_nome(self, nome: str) -> Colaborador | None:
        """Busca um colaborador pelo nome."""
        return self._colaboradores.get(nome)

    def listar_colaboradores(self) -> list[Colaborador]:
        """Retorna todos os colaboradores cadastrados."""
        return list(self._colaboradores.values())

    def listar_colaboradores_completo(self) -> None:
        """Exibe todos os colaboradores do banco de dados."""
        cur = self._conn.cursor()
        cur.execute("SELECT * FROM Colaboradores ORDER BY nome")
        rows = cur.fetchall()
        if not rows:
            print("Nenhum colaborador cadastrado.")
            return
        for row in rows:
            print(row)

    # ------------------------------------------------------------------
    # Operações de Reunião (orquestração principal)
    # ------------------------------------------------------------------

    def agendar_reuniao(
        self,
        numero_sala: int,
        nome_colaborador: str,
        data: str,
        hora_inicio: float,
        hora_fim: float,
        titulo: str,
        participantes: list[str],
    ) -> Reuniao | None:
        """Agenda uma reunião com validação completa e persistência.

        Etapas da orquestração:
        1. Buscar Sala pelo número           → SalaNaoEncontradaError
        2. Buscar Colaborador pelo nome      → ColaboradorNaoEncontradoError
        3. Validar formato da data DD/MM/AAAA → DataInvalidaError
        4. Converter horários float para int  → ValidacaoHorarioError
        5. Validar capacidade da sala         → CapacidadeExcedidaError
        6. Delegar validação de horário/sobreposição à Agenda → None se rejeitar
        7. Persistir na tabela Agendamentos

        Returns:
            A Reuniao criada em caso de sucesso, None se a Agenda rejeitar.
        """
        # 1. Validar existência da sala
        sala = self._salas.get(numero_sala)
        if sala is None:
            raise SalaNaoEncontradaError(numero_sala)

        # 2. Validar existência do colaborador
        col = self._colaboradores.get(nome_colaborador)
        print("colaborador: ", col)
        if col is None:
            raise ColaboradorNaoEncontradoError(nome_colaborador)

        # 3. Validar formato da data
        try:
            datetime.strptime(data, "%d/%m/%Y")
        except ValueError:
            raise DataInvalidaError(data)

        # 4. Converter horários para minutos inteiros
        try:
            inicio_min = horario_float_para_minutos(hora_inicio)
            fim_min = horario_float_para_minutos(hora_fim)
        except ValueError as e:
            raise ValidacaoHorarioError(str(e))

        # 5. Validar capacidade da sala
        if len(participantes) > sala.capacidade:
            raise CapacidadeExcedidaError(sala.capacidade, len(participantes))

        # 6. Criar Reuniao e delegar à Agenda (validação de horário/sobreposição)
        reuniao = Reuniao(
            sala_id=sala.id,
            numero_sala=numero_sala,
            colaborador_nome=nome_colaborador,
            hora_inicio=inicio_min,
            hora_fim=fim_min,
            data=data,
            titulo=titulo,
            participantes=participantes,
        )

        if not self._agenda.adicionar_reuniao(reuniao):
            return None  # Agenda já imprimiu o motivo

        # 7. Persistir no banco de dados
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO Agendamentos "
            "(sala_id, colaborador_id, titulo, data, hora_inicio, hora_fim) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (sala.id, col.id, titulo, data, inicio_min, fim_min),
        )
        self._conn.commit()
        return reuniao

    def listar_reunioes(self) -> None:
        """Exibe todas as reuniões agendadas (delega à Agenda)."""
        self._agenda.listar_reunioes()
