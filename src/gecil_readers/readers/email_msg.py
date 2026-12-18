"""Leitor e validador para arquivos de e-mail Outlook (.msg)."""

import io
import traceback
from typing import Any, Dict

from ..models import finalizar_resultado, novo_resultado


def ler_msg_bytes(conteudo_bytes: bytes, nome_arquivo: str = "") -> Dict[str, Any]:
    """Valida e extrai texto/metadados de um arquivo .msg a partir de bytes."""
    resultado = novo_resultado(nome_arquivo, "MSG", num_paginas=1)
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        from extract_msg import Message as MsOxMessage
    except ImportError:
        resultado["detalhes"].append(
            "Erro: extract_msg não está instalado. Validação de MSG impossível."
        )
        return finalizar_resultado(resultado)

    try:
        msg = MsOxMessage(io.BytesIO(conteudo_bytes))
        resultado["valido"] = True
        resultado["detalhes"].append("Arquivo MSG processado com sucesso.")

        assunto = msg.subject if msg.subject else "N/A"
        remetente = msg.sender if msg.sender else "N/A"
        resultado["detalhes"].append(f"Assunto: '{assunto}'")
        resultado["detalhes"].append(f"Remetente: '{remetente}'")

        msg_text_content = ""
        if msg.body and msg.body.strip():
            msg_text_content = msg.body
        elif msg.html_body and msg.html_body.strip():
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(msg.html_body, "html.parser")
            msg_text_content = soup.get_text(separator="\n").strip()

        resultado["texto_extraido"] = msg_text_content
        if msg.body or msg.html_body:
            resultado["tem_texto"] = True
            resultado["detalhes"].append("MSG contém corpo de texto/HTML.")
        else:
            resultado["detalhes"].append("MSG não contém corpo de texto/HTML.")

        if msg.attachments:
            resultado["detalhes"].append(f"MSG contém {len(msg.attachments)} anexos.")
        else:
            resultado["detalhes"].append("MSG não contém anexos.")
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Falha ao analisar o arquivo MSG: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)
