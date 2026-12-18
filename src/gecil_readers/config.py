"""Configurações de OCR e detecção automática do binário Tesseract."""

from dataclasses import dataclass, field
import os
import shutil
from typing import Optional


def resolve_tesseract_path(explicit_path: Optional[str] = None) -> Optional[str]:
    """Localiza o executável do Tesseract no Windows ou Linux."""
    candidates = [
        explicit_path,
        shutil.which("tesseract"),
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        "/usr/bin/tesseract",
    ]
    return next((p for p in candidates if p and os.path.exists(p)), None)


@dataclass
class OCRConfig:
    """Parâmetros para execução de OCR em PDFs e imagens."""

    enabled: bool = True
    page_mode: bool = True
    image_mode: bool = True
    dpi: int = 300
    lang: str = "por"
    psm: int = 6
    oem: int = 3
    min_chars_native: int = 10
    tesseract_path: Optional[str] = field(default_factory=resolve_tesseract_path)

    def configure_pytesseract(self) -> bool:
        """Configura o pytesseract com o caminho do Tesseract, se disponível."""
        try:
            import pytesseract
        except ImportError:
            return False

        path = resolve_tesseract_path(self.tesseract_path)
        if path:
            pytesseract.pytesseract.tesseract_cmd = path
        return True
