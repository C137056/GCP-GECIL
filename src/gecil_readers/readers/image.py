"""Leitor e validador com OCR para imagens (JPEG, JPG, PNG)."""

import io
import traceback
from typing import Any, Dict, Optional

from ..config import OCRConfig
from ..models import finalizar_resultado, novo_resultado


def ler_imagem_bytes(
    conteudo_bytes: bytes,
    nome_arquivo: str = "",
    ocr_config: Optional[OCRConfig] = None,
) -> Dict[str, Any]:
    """Valida e executa OCR em uma imagem a partir de bytes."""
    cfg = ocr_config or OCRConfig()
    resultado = novo_resultado(nome_arquivo, "IMAGEM", num_paginas=1)
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        from PIL import Image
        import pytesseract
    except ImportError:
        resultado["detalhes"].append(
            "Erro: pytesseract ou Pillow não está instalado. Validação de imagens impossível."
        )
        return finalizar_resultado(resultado)

    cfg.configure_pytesseract()
    lang_ocr = cfg.resolve_lang()

    try:
        image = Image.open(io.BytesIO(conteudo_bytes)).convert("L")
        resultado["tem_imagens"] = True
        resultado["valido"] = True

        text_extraido = pytesseract.image_to_string(image, lang=lang_ocr)
        if lang_ocr != cfg.lang:
            resultado["detalhes"].append(
                f"Aviso: idioma '{cfg.lang}' indisponível no Tesseract; usado '{lang_ocr}'."
            )
        resultado["texto_extraido"] = text_extraido.strip()

        if text_extraido and text_extraido.strip():
            resultado["tem_texto"] = True
            resultado["detalhes"].append(
                f"Texto detectado na imagem (total {len(text_extraido)} caracteres)."
            )
            preview_texto = text_extraido[:500].replace("\n", " ")
            resultado["detalhes"].append(
                f'Conteúdo do texto: "{preview_texto}..." (truncado para 500 caracteres, quebras de linha removidas)'
            )
        else:
            resultado["detalhes"].append("Nenhum texto detectado na imagem.")
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar imagem: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)
