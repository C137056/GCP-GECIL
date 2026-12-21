"""gecil_readers: biblioteca reutilizável de leitura e validação de arquivos."""

from .config import OCRConfig, resolve_tesseract_path
from .dispatcher import EXTENSOES_SUPORTADAS, validar_arquivo
from .gcs import download_blob_as_bytes, get_storage_client, varrer_bucket_gcs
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

__all__ = [
    "OCRConfig",
    "EXTENSOES_SUPORTADAS",
    "EXTENSOES_MARKITDOWN",
    "resolve_tesseract_path",
    "validar_arquivo",
    "download_blob_as_bytes",
    "get_storage_client",
    "varrer_bucket_gcs",
    "ler_pdf_bytes",
    "ler_docx_bytes",
    "ler_xlsx_bytes",
    "ler_pptx_bytes",
    "ler_txt_bytes",
    "ler_csv_bytes",
    "ler_msg_bytes",
    "ler_imagem_bytes",
    "ler_com_markitdown_bytes",
]
