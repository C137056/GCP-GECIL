"""Leitores e validadores para arquivos TXT e CSV."""

import io
import traceback
from typing import Any, Dict

import pandas as pd

from ..models import finalizar_resultado, novo_resultado


def _decodificar_texto(conteudo_bytes: bytes, detalhes: list) -> str:
    """Decodifica bytes tentando UTF-8 e fazendo fallback para Latin-1."""
    try:
        return conteudo_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            texto = conteudo_bytes.decode("latin-1")
            detalhes.append("Decodificado com latin-1.")
            return texto
        except Exception as err:
            detalhes.append(f"Não foi possível decodificar o arquivo (erro: {err}).")
            return ""


def ler_txt_bytes(conteudo_bytes: bytes, nome_arquivo: str = "") -> Dict[str, Any]:
    """Valida e extrai texto de um arquivo TXT a partir de bytes."""
    resultado = novo_resultado(nome_arquivo, "TXT", num_paginas=1)
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        conteudo_str = _decodificar_texto(conteudo_bytes, resultado["detalhes"])
        if conteudo_str.strip():
            resultado["tem_texto"] = True
            resultado["valido"] = True
            resultado["detalhes"].append(f"TXT contém texto ({len(conteudo_str)} caracteres).")
        else:
            resultado["detalhes"].append("TXT está vazio ou contém apenas espaços em branco.")
        resultado["texto_extraido"] = conteudo_str.strip()
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar TXT: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)


def ler_csv_bytes(conteudo_bytes: bytes, nome_arquivo: str = "") -> Dict[str, Any]:
    """Valida e extrai texto tabular de um arquivo CSV a partir de bytes."""
    resultado = novo_resultado(nome_arquivo, "CSV", num_paginas=1)
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        conteudo_str = _decodificar_texto(conteudo_bytes, resultado["detalhes"])
        csv_buffer = io.StringIO(conteudo_str)
        df = pd.read_csv(csv_buffer, sep=None, engine="python", on_bad_lines="warn")

        if not df.empty:
            resultado["valido"] = True
            resultado["tem_texto"] = True
            resultado["detalhes"].append(
                f"CSV válido com {len(df)} linhas e {len(df.columns)} colunas."
            )
            resultado["texto_extraido"] = df.to_string(
                index=False, header=True, na_rep=""
            ).strip()
        else:
            resultado["detalhes"].append("CSV vazio ou sem dados válidos.")
    except pd.errors.EmptyDataError:
        resultado["detalhes"].append("CSV está vazio ou não contém dados.")
        resultado["valido"] = False
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar CSV: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)
