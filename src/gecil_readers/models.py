"""Estrutura padrão de retorno para todos os leitores de arquivo."""

from typing import Any, Dict


def novo_resultado(arquivo: str, tipo_arquivo: str, num_paginas: int = 0) -> Dict[str, Any]:
    """Cria o dicionário padrão de validação."""
    return {
        "arquivo": arquivo,
        "tipo_arquivo": tipo_arquivo,
        "existe": False,
        "valido": False,
        "tem_texto": False,
        "tem_imagens": False,
        "num_paginas": num_paginas,
        "tamanho_bytes": 0,
        "texto_extraido": "",
        "detalhes": [],
    }


def finalizar_resultado(resultado: Dict[str, Any]) -> Dict[str, Any]:
    """Normaliza o campo `detalhes` como string separada por `; `."""
    if isinstance(resultado.get("detalhes"), list):
        resultado["detalhes"] = "; ".join(resultado["detalhes"])
    return resultado
