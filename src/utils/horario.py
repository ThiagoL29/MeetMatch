# utils/horario.py
"""Utilitários de conversão de horário.

O sistema usa float HH.MM para entrada/saída do usuário (ex: 9.30 = 9:30)
e inteiros (minutos desde meia-noite) para toda computação interna.
Isso evita o problema de precisão onde 9.30 == 9.3 no IEEE 754,
tornando a aritmética de horários incorreta.
"""


def horario_float_para_minutos(hora: float) -> int:
    """Converte float HH.MM para minutos desde meia-noite.

    Args:
        hora: float como 9.30 (significando 9:30), 14.45 (significando 14:45).

    Returns:
        Minutos desde meia-noite. Exemplo: 9.30 -> 570.

    Raises:
        ValueError: se o componente de minutos for >= 60 ou horas >= 24.
    """
    hora_int = int(hora)
    minutos = round((hora - hora_int) * 100)
    if not (0 <= hora_int < 24):
        raise ValueError(f"Horas fora do intervalo 0-23: {hora_int}")
    if not (0 <= minutos < 60):
        raise ValueError(f"Minutos fora do intervalo 0-59: {minutos}")
    return hora_int * 60 + minutos


def minutos_para_horario_float(minutos: int) -> float:
    """Converte minutos desde meia-noite de volta para float HH.MM.

    Args:
        minutos: minutos desde meia-noite (0-1439).

    Returns:
        Representação float adequada para exibição.
        Exemplo: 570 -> 9.30 (NÃO 9.5).
    """
    horas = minutos // 60
    mins = minutos % 60
    return float(f"{horas}.{mins:02d}")


def minutos_para_string(minutos: int) -> str:
    """Formata minutos desde meia-noite como string HH:MM.

    Args:
        minutos: minutos desde meia-noite (0-1439).

    Returns:
        String formatada como "09:30".
    """
    horas = minutos // 60
    mins = minutos % 60
    return f"{horas:02d}:{mins:02d}"
