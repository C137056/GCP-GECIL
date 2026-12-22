"""Leitores e validadores para documentos Office (DOCX, XLSX e PPTX)."""

import io
import traceback
from typing import Any, Dict, List

from ..models import finalizar_resultado, novo_resultado


def _limpar_celula_md(valor: Any) -> str:
    """Normaliza o texto de uma célula para não quebrar a tabela Markdown."""
    if valor is None:
        return ""
    return " ".join(str(valor).replace("|", "\\|").splitlines()).strip()


def _formatar_tabela_markdown(linhas: List[List[Any]]) -> str:
    """Converte uma matriz de linhas/células em tabela Markdown."""
    linhas_limpas = [[_limpar_celula_md(c) for c in row] for row in linhas]
    linhas_limpas = [row for row in linhas_limpas if any(cell for cell in row)]
    if not linhas_limpas:
        return ""

    num_cols = max(len(row) for row in linhas_limpas)
    linhas_norm = [row + [""] * (num_cols - len(row)) for row in linhas_limpas]

    cabecalho = "| " + " | ".join(linhas_norm[0]) + " |"
    separador = "| " + " | ".join(["---"] * num_cols) + " |"
    corpo = ["| " + " | ".join(row) + " |" for row in linhas_norm[1:]]
    return "\n".join([cabecalho, separador, *corpo])


def _extrair_blocos_xml_docx(
    elemento: Any,
    document: Any,
    blocos: List[str],
    contagem: Dict[str, int],
) -> None:
    """Percorre recursivamente o XML do DOCX (incluindo Content Controls <w:sdt>) na ordem real."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    for child in elemento.iterchildren():
        tag = getattr(child, "tag", "")
        if tag.endswith("}p"):
            texto = Paragraph(child, document).text.strip()
            if texto:
                blocos.append(texto)
        elif tag.endswith("}tbl"):
            tabela = Table(child, document)
            matriz = [[cell.text for cell in row.cells] for row in tabela.rows]
            md_tabela = _formatar_tabela_markdown(matriz)
            if md_tabela:
                contagem["tabelas"] += 1
                blocos.append(md_tabela)
        else:
            _extrair_blocos_xml_docx(child, document, blocos, contagem)


def ler_docx_bytes(conteudo_bytes: bytes, nome_arquivo: str = "") -> Dict[str, Any]:
    """Valida e extrai texto de DOCX, mantendo parágrafos normais e tabelas em Markdown."""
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
        blocos: List[str] = []
        contagem = {"tabelas": 0}
        _extrair_blocos_xml_docx(document.element.body, document, blocos, contagem)
        qtd_tabelas = contagem["tabelas"]

        full_text = "\n\n".join(blocos)

        if full_text:
            resultado["tem_texto"] = True
            resultado["detalhes"].append(
                f"DOCX contém texto ({len(full_text)} caracteres)."
            )
        if qtd_tabelas > 0:
            resultado["detalhes"].append(
                f"DOCX contém {qtd_tabelas} tabela(s) convertida(s) para Markdown."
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
    """Valida e extrai planilhas XLSX preservando a estrutura como tabelas Markdown."""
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

        blocos_planilhas: List[str] = []
        has_data = False
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            linhas_sheet = [list(row) for row in sheet.iter_rows(values_only=True)]
            md_sheet = _formatar_tabela_markdown(linhas_sheet)
            if md_sheet:
                has_data = True
                blocos_planilhas.append(f"### Planilha: {sheet_name}\n{md_sheet}")

        resultado["texto_extraido"] = "\n\n".join(blocos_planilhas)
        if has_data:
            resultado["valido"] = True
            resultado["tem_texto"] = True
            resultado["detalhes"].append(
                f"Excel válido com {resultado['num_paginas']} planilhas e dados detectados (Markdown)."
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
