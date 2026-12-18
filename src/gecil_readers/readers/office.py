"""Leitores e validadores para documentos Office (DOCX, XLSX e PPTX)."""

import io
import traceback
from typing import Any, Dict

from ..models import finalizar_resultado, novo_resultado


def ler_docx_bytes(conteudo_bytes: bytes, nome_arquivo: str = "") -> Dict[str, Any]:
    """Valida e extrai texto de um arquivo DOCX a partir de bytes."""
    resultado = novo_resultado(nome_arquivo, "DOCX")
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        from docx import Document
    except ImportError:
        resultado["detalhes"].append(
            "Erro: python-docx não está instalado. Validação de DOCX impossível."
        )
        return finalizar_resultado(resultado)

    try:
        document = Document(io.BytesIO(conteudo_bytes))
        full_text = "\n".join(
            para.text.strip() for para in document.paragraphs if para.text.strip()
        )

        if full_text:
            resultado["tem_texto"] = True
            resultado["detalhes"].append(
                f"DOCX contém texto ({len(full_text)} caracteres)."
            )
        resultado["texto_extraido"] = full_text

        has_images = any(
            "image" in rel.target_ref for rel in document.part.rels.values()
        )
        if has_images:
            resultado["tem_imagens"] = True
            resultado["detalhes"].append("DOCX contém imagens.")

        if resultado["tem_texto"] or resultado["tem_imagens"]:
            resultado["valido"] = True
        else:
            resultado["detalhes"].append(
                "DOCX não possui texto ou imagens detectáveis."
            )
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar DOCX: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)


def ler_xlsx_bytes(conteudo_bytes: bytes, nome_arquivo: str = "") -> Dict[str, Any]:
    """Valida e extrai texto de planilhas XLSX a partir de bytes."""
    resultado = novo_resultado(nome_arquivo, "XLSX")
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        import openpyxl
    except ImportError:
        resultado["detalhes"].append(
            "Erro: openpyxl não está instalado. Validação de XLSX impossível."
        )
        return finalizar_resultado(resultado)

    try:
        workbook = openpyxl.load_workbook(io.BytesIO(conteudo_bytes), read_only=True)
        resultado["num_paginas"] = len(workbook.sheetnames)
        if resultado["num_paginas"] == 0:
            resultado["detalhes"].append("Excel não possui nenhuma planilha.")
            return finalizar_resultado(resultado)

        full_excel_text = []
        has_data = False
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            for row in sheet.iter_rows():
                row_text = [
                    str(cell.value).strip()
                    for cell in row
                    if cell.value is not None
                ]
                if row_text:
                    has_data = True
                    full_excel_text.append(" ".join(row_text))

        resultado["texto_extraido"] = "\n".join(full_excel_text)
        if has_data:
            resultado["valido"] = True
            resultado["tem_texto"] = True
            resultado["detalhes"].append(
                f"Excel válido com {resultado['num_paginas']} planilhas e dados detectados."
            )
        else:
            resultado["detalhes"].append(
                "Excel possui planilhas, mas nenhum dado foi detectado."
            )
    except openpyxl.utils.exceptions.InvalidFileException:
        resultado["valido"] = False
        resultado["detalhes"].append("O arquivo não é um XLSX válido ou está corrompido.")
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar XLSX: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)


def ler_pptx_bytes(conteudo_bytes: bytes, nome_arquivo: str = "") -> Dict[str, Any]:
    """Valida e extrai texto de apresentações PPTX a partir de bytes."""
    resultado = novo_resultado(nome_arquivo, "PPTX")
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        from pptx import Presentation
    except ImportError:
        resultado["detalhes"].append(
            "Erro: python-pptx não está instalado. Validação de PPTX impossível."
        )
        return finalizar_resultado(resultado)

    try:
        presentation = Presentation(io.BytesIO(conteudo_bytes))
        resultado["num_paginas"] = len(presentation.slides)
        if resultado["num_paginas"] == 0:
            resultado["detalhes"].append("PPTX não possui slides.")
            return finalizar_resultado(resultado)

        has_text = False
        has_images = False
        full_pptx_text = []

        for slide in presentation.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    has_text = True
                    full_pptx_text.append(shape.text.strip())
                if shape.has_chart or shape.has_table or shape.shape_type == 13:
                    has_images = True

        resultado["texto_extraido"] = "\n".join(full_pptx_text)
        resultado["tem_texto"] = has_text
        resultado["tem_imagens"] = has_images

        if has_text or has_images:
            resultado["valido"] = True
            if has_text:
                resultado["detalhes"].append("PPTX contém texto.")
            if has_images:
                resultado["detalhes"].append("PPTX contém imagens/elementos gráficos.")
        else:
            resultado["detalhes"].append(
                "PPTX não possui texto nem imagens detectáveis."
            )
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar PPTX: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)
