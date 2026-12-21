"""Leitor opcional baseado em `microsoft/markitdown` para formatos extras (XLS, ZIP, HTML, etc.)."""

import io
import traceback
from typing import Any, Dict

from ..models import finalizar_resultado, novo_resultado

EXTENSOES_MARKITDOWN = ("xls", "zip", "html", "htm", "xml", "json", "epub")


def ler_com_markitdown_bytes(
    conteudo_bytes: bytes,
    extensao: str,
    nome_arquivo: str = "",
) -> Dict[str, Any]:
    """Extrai conteúdo em Markdown usando `markitdown` quando instalado no ambiente."""
    ext = extensao.lower().lstrip(".")
    resultado = novo_resultado(nome_arquivo, ext.upper() or "MARKITDOWN", num_paginas=1)
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        from markitdown import MarkItDown
    except ImportError:
        resultado["detalhes"].append(
            f"Formato '.{ext}' requer a biblioteca opcional 'markitdown' "
            "(instale com: pip install markitdown[all])."
        )
        return finalizar_resultado(resultado)

    try:
        md = MarkItDown()
        conv = md.convert_stream(io.BytesIO(conteudo_bytes), file_extension=f".{ext}")
        texto = (getattr(conv, "text_content", "") or "").strip()
        resultado["texto_extraido"] = texto

        if texto:
            resultado["tem_texto"] = True
            resultado["valido"] = True
            resultado["detalhes"].append(
                f"Arquivo .{ext} convertido via MarkItDown ({len(texto)} caracteres)."
            )
        else:
            resultado["detalhes"].append(
                f"Arquivo .{ext} processado via MarkItDown, porém sem texto extraível."
            )
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar .{ext} via MarkItDown: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)
