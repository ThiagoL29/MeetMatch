# MeetMatch: Sistema de Gestão de Salas e Reuniões - Trabalho Prático de Teste de Software

## 1. Membros do grupo

- Rafael Neubaner de Almeida
- Thiago Lucas de Oliveira
  
## 2. Explicação do Sistema

O *MeetMatch* é um sistema simples de gestão de salas e reuniões, desenvolvido para funcionar via terminal. O objetivo é permitir o cadastro de salas, pessoas e reuniões, verificando automaticamente se uma sala e os participantes estão disponíveis no horário desejado.

O sistema permite cadastrar salas com informações como:

- Nome ou identificação da sala;
- Capacidade máxima;
- Equipamentos disponíveis, como TV, projetor, microfone, computador e quadro.

Também é possível cadastrar pessoas no banco de dados e agendar reuniões associando uma sala, os participantes, a data e o horário. Antes de confirmar o agendamento, o sistema verifica se a sala está livre e se os participantes não possuem outra reunião marcada no mesmo período.

Funcionalidades previstas:

- Cadastro de salas;
- Cadastro de equipamentos por sala;
- Cadastro de pessoas;
- Agendamento de reuniões;
- Verificação de disponibilidade da sala;
- Verificação de disponibilidade dos participantes;
- Consulta de reuniões agendadas;
- Alteração ou remoção de registros;
- Interação com o usuário por meio do terminal.

O projeto tem como objetivo principal demonstrar como os testes de software ajudam na manutenção do sistema. Com testes automatizados, será possível validar regras importantes, como impedir agendamentos em horários conflitantes, respeitar a capacidade das salas e garantir que os dados sejam cadastrados corretamente.

## 3. Tecnologias Utilizadas

O sistema será desenvolvido utilizando tecnologias simples e adequadas para uma aplicação de terminal.

- *Python:* linguagem principal do projeto, utilizada para implementar a lógica do sistema, menus no terminal, validações e regras de negócio.
- *SQLite:* banco de dados leve e local, utilizado para armazenar salas, pessoas, equipamentos e reuniões.
- *unittest:* biblioteca padrão do Python utilizada para criar testes automatizados das principais funcionalidades do sistema.
- *Git e GitHub:* ferramentas utilizadas para versionamento e armazenamento do código-fonte do projeto.
