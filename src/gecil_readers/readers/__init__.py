"""Leitores individuais por formato de arquivo."""

from .email_msg import ler_msg_bytes
from .image import ler_imagem_bytes
from .markitdown_ext import EXTENSOES_MARKITDOWN, ler_com_markitdown_bytes
from .office import ler_docx_bytes, ler_pptx_bytes, ler_xlsx_bytes
from .pdf import ler_pdf_bytes
from .text import ler_csv_bytes, ler_txt_bytes

__all__ = [
    "EXTENSOES_MARKITDOWN",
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
