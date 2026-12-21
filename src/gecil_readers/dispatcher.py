"""Roteador central de leitura e validação de arquivos (GCS, local ou bytes)."""

from pathlib import Path
import traceback
from typing import Any, Callable, Dict, Optional, Union

from .config import OCRConfig
from .gcs import download_blob_as_bytes
from .models import finalizar_resultado, novo_resultado
from .readers import (
    EXTENSOES_MARKITDOWN,
    ler_com_markitdown_bytes,
    ler_csv_bytes,
    ler_docx_bytes,
    ler_imagem_bytes,
    ler_msg_bytes,
    ler_pdf_bytes,
    ler_pptx_bytes,
    ler_txt_bytes,
    ler_xlsx_bytes,
)

EXTENSOES_SUPORTADAS = (
    "pdf",
    "docx",
    "txt",
    "csv",
    "xlsx",
    "pptx",
    "msg",
    "jpeg",
    "jpg",
    "png",
    *EXTENSOES_MARKITDOWN,
)


def _obter_bytes(
    origem: Union[str, Path],
    conteudo_bytes: Optional[bytes] = None,
    project_id: Optional[str] = None,
    gcs_client: Any = None,
    verbose: bool = True,
) -> bytes:
    """Obtém o conteúdo em bytes a partir de memória, GCS (gs://...) ou arquivo local."""
    if conteudo_bytes is not None:
        return conteudo_bytes
    origem_str = str(origem)
    if origem_str.startswith("gs://"):
        return download_blob_as_bytes(
            origem_str, client=gcs_client, project_id=project_id, verbose=verbose
        )
    caminho = Path(origem_str)
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo local não encontrado: {origem_str}")
    return caminho.read_bytes()


def validar_arquivo(
    origem: Union[str, Path],
    *,
    conteudo_bytes: Optional[bytes] = None,
    project_id: Optional[str] = None,
    gcs_client: Any = None,
    ocr_config: Optional[OCRConfig] = None,
    verbose: bool = True,
) -> Dict[str, Any]:
    """Valida e extrai texto de um arquivo no GCS (`gs://...`), local ou em `bytes`."""
    origem_str = str(origem)
    extensao = origem_str.rsplit(".", 1)[-1].lower() if "." in origem_str else ""

    leitores: Dict[str, Callable[[bytes], Dict[str, Any]]] = {
        "pdf": lambda b: ler_pdf_bytes(b, origem_str, ocr_config=ocr_config),
        "docx": lambda b: ler_docx_bytes(b, origem_str),
        "txt": lambda b: ler_txt_bytes(b, origem_str),
        "csv": lambda b: ler_csv_bytes(b, origem_str),
        "xlsx": lambda b: ler_xlsx_bytes(b, origem_str),
        "msg": lambda b: ler_msg_bytes(b, origem_str),
        "pptx": lambda b: ler_pptx_bytes(b, origem_str),
        "jpeg": lambda b: ler_imagem_bytes(b, origem_str, ocr_config=ocr_config),
        "jpg": lambda b: ler_imagem_bytes(b, origem_str, ocr_config=ocr_config),
        "png": lambda b: ler_imagem_bytes(b, origem_str, ocr_config=ocr_config),
    }
    for _ext_md in EXTENSOES_MARKITDOWN:
        leitores[_ext_md] = (
            lambda b, _ext=_ext_md: ler_com_markitdown_bytes(b, _ext, origem_str)
        )

    leitor = leitores.get(extensao)
    if leitor is None:
        res = novo_resultado(origem_str, "DESCONHECIDO")
        res["existe"] = True
        res["detalhes"].append(
            f'Extensão de arquivo "{extensao}" não suportada por esta rotina.'
        )
        return finalizar_resultado(res)

    try:
        dados = _obter_bytes(
            origem_str,
            conteudo_bytes=conteudo_bytes,
            project_id=project_id,
            gcs_client=gcs_client,
            verbose=verbose,
        )
        return leitor(dados)
    except FileNotFoundError as exc:
        res = novo_resultado(origem_str, extensao.upper())
        res["detalhes"].append(str(exc))
        return finalizar_resultado(res)
    except Exception as exc:
        res = novo_resultado(origem_str, extensao.upper())
        res["detalhes"].append(f"Erro inesperado ao ler {origem_str}: {exc}")
        res["detalhes"].append(f"Traceback: {traceback.format_exc()}")
        return finalizar_resultado(res)
