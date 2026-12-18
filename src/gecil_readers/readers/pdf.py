"""Leitor e validador de arquivos PDF com suporte a texto nativo e OCR."""

import io
import traceback
from typing import Any, Dict, List, Optional, Tuple

from ..config import OCRConfig
from ..models import finalizar_resultado, novo_resultado


def _executar_ocr_pdf(
    conteudo_bytes: bytes,
    num_paginas: int,
    texto_nativo_por_pagina: List[str],
    cfg: OCRConfig,
    detalhes: List[str],
) -> Tuple[List[str], List[str], bool, bool, int, int]:
    """Executa OCR por página e por imagem embutida usando PyMuPDF + Tesseract."""
    texto_ocr_pagina = [""] * num_paginas
    texto_ocr_imagens = [""] * num_paginas
    tentou_ocr_pagina = False
    tentou_ocr_imagem = False
    chars_ocr_pagina = 0
    chars_ocr_imagem = 0

    try:
        import fitz
        from PIL import Image, ImageOps
        import pytesseract
    except ImportError as exc:
        detalhes.append(f"OCR indisponível: dependência ausente ({exc}).")
        return (
            texto_ocr_pagina,
            texto_ocr_imagens,
            tentou_ocr_pagina,
            tentou_ocr_imagem,
            chars_ocr_pagina,
            chars_ocr_imagem,
        )

    cfg.configure_pytesseract()
    lang_ocr = cfg.resolve_lang()
    if lang_ocr != cfg.lang:
        detalhes.append(
            f"Aviso: idioma '{cfg.lang}' indisponível no Tesseract; usado '{lang_ocr}'."
        )

    try:
        doc = fitz.open(stream=conteudo_bytes, filetype="pdf")
        zoom = max(int(cfg.dpi), 72) / 72.0
        mat = fitz.Matrix(zoom, zoom)
        tesseract_cfg = f"--oem {cfg.oem} --psm {cfg.psm}"

        if cfg.page_mode:
            for page_index in range(num_paginas):
                nativo_len = len((texto_nativo_por_pagina[page_index] or "").strip())
                if nativo_len < cfg.min_chars_native:
                    tentou_ocr_pagina = True
                    page = doc.load_page(page_index)
                    pix = page.get_pixmap(matrix=mat, alpha=False)
                    try:
                        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
                        img = ImageOps.autocontrast(img)
                        text_ocr = pytesseract.image_to_string(
                            img, lang=lang_ocr, config=tesseract_cfg
                        )
                        if text_ocr and text_ocr.strip():
                            texto_ocr_pagina[page_index] = text_ocr
                            chars_ocr_pagina += len(text_ocr)
                    except Exception as e_ocr:
                        detalhes.append(
                            f"Erro de OCR (página) na página {page_index + 1}: {e_ocr}"
                        )

        if cfg.image_mode:
            for page_index in range(num_paginas):
                page = doc.load_page(page_index)
                images = page.get_images(full=True)
                if not images:
                    continue
                tentou_ocr_imagem = True
                for img_info in images:
                    try:
                        base_image = doc.extract_image(img_info[0])
                        img_bytes = base_image.get("image")
                        if not img_bytes:
                            continue
                        img = Image.open(io.BytesIO(img_bytes))
                        if img.mode not in ("L", "RGB"):
                            img = img.convert("RGB")
                        img = ImageOps.autocontrast(img.convert("L"))
                        text_ocr = pytesseract.image_to_string(
                            img, lang=lang_ocr, config=tesseract_cfg
                        )
                        if text_ocr and text_ocr.strip():
                            if texto_ocr_imagens[page_index]:
                                texto_ocr_imagens[page_index] += "\n" + text_ocr
                            else:
                                texto_ocr_imagens[page_index] = text_ocr
                            chars_ocr_imagem += len(text_ocr)
                    except Exception as e_img:
                        detalhes.append(
                            f"Erro de OCR (imagem) na página {page_index + 1}: {e_img}"
                        )
        doc.close()
    except Exception as exc:
        detalhes.append(f"Erro ao processar OCR com PyMuPDF/Tesseract: {exc}")

    return (
        texto_ocr_pagina,
        texto_ocr_imagens,
        tentou_ocr_pagina,
        tentou_ocr_imagem,
        chars_ocr_pagina,
        chars_ocr_imagem,
    )


def ler_pdf_bytes(
    conteudo_bytes: bytes,
    nome_arquivo: str = "",
    ocr_config: Optional[OCRConfig] = None,
) -> Dict[str, Any]:
    """Valida e extrai texto (nativo + OCR) de um arquivo PDF a partir de bytes."""
    cfg = ocr_config or OCRConfig()
    resultado = novo_resultado(nome_arquivo, "PDF")
    resultado["tamanho_bytes"] = len(conteudo_bytes)
    resultado["existe"] = True

    try:
        import PyPDF2
    except ImportError:
        resultado["detalhes"].append(
            "Erro: PyPDF2 não está instalado. Validação de PDF impossível."
        )
        return finalizar_resultado(resultado)

    try:
        leitor_pdf = PyPDF2.PdfReader(io.BytesIO(conteudo_bytes))
        num_paginas = len(leitor_pdf.pages)
        resultado["num_paginas"] = num_paginas

        if num_paginas == 0:
            resultado["detalhes"].append("PDF não possui páginas")
            return finalizar_resultado(resultado)

        texto_nativo_por_pagina = []
        for i, pagina in enumerate(leitor_pdf.pages):
            texto_pagina = ""
            try:
                texto_pagina = pagina.extract_text() or ""
            except Exception as exc:
                resultado["detalhes"].append(
                    f"Erro ao extrair texto nativo da página {i + 1}: {exc}"
                )
            texto_nativo_por_pagina.append(texto_pagina)

        if any((t or "").strip() for t in texto_nativo_por_pagina):
            resultado["tem_texto"] = True

        # Detecção de imagens via XObject
        for i, pagina in enumerate(leitor_pdf.pages):
            try:
                resources = pagina.get("/Resources")
                if hasattr(resources, "get_object"):
                    resources = resources.get_object()
                if isinstance(resources, dict) and "/XObject" in resources:
                    xobj = resources["/XObject"]
                    if hasattr(xobj, "get_object"):
                        xobj = xobj.get_object()
                    for obj in xobj:
                        obj_val = xobj[obj]
                        if hasattr(obj_val, "get_object"):
                            obj_val = obj_val.get_object()
                        if obj_val.get("/Subtype") == "/Image":
                            resultado["tem_imagens"] = True
                            break
                if resultado["tem_imagens"]:
                    break
            except Exception as exc:
                resultado["detalhes"].append(
                    f"Erro ao verificar imagens da página {i + 1}: {exc}"
                )

        if cfg.enabled:
            (
                texto_ocr_pagina,
                texto_ocr_imagens,
                tentou_ocr_pagina,
                tentou_ocr_imagem,
                chars_ocr_pagina,
                chars_ocr_imagem,
            ) = _executar_ocr_pdf(
                conteudo_bytes,
                num_paginas,
                texto_nativo_por_pagina,
                cfg,
                resultado["detalhes"],
            )
        else:
            texto_ocr_pagina = [""] * num_paginas
            texto_ocr_imagens = [""] * num_paginas
            tentou_ocr_pagina = False
            tentou_ocr_imagem = False
            chars_ocr_pagina = 0
            chars_ocr_imagem = 0

        texto_final_linhas = []
        for i in range(num_paginas):
            fragmentos = [
                bloco.strip()
                for bloco in (
                    texto_nativo_por_pagina[i] or "",
                    texto_ocr_pagina[i] or "",
                    texto_ocr_imagens[i] or "",
                )
                if bloco.strip()
            ]
            if fragmentos:
                vistos = set()
                linhas = []
                for frag in fragmentos:
                    for ln in frag.splitlines():
                        ln_n = ln.strip()
                        if ln_n and ln_n not in vistos:
                            vistos.add(ln_n)
                            linhas.append(ln_n)
                if linhas:
                    texto_final_linhas.append("\n".join(linhas))

        texto_final = "\n".join(texto_final_linhas).strip()
        resultado["texto_extraido"] = texto_final
        resultado["tem_texto"] = bool(texto_final)

        if chars_ocr_imagem > 0 and not resultado["tem_imagens"]:
            resultado["tem_imagens"] = True
        if resultado["tem_texto"] or resultado["tem_imagens"]:
            resultado["valido"] = True

        total_nativo = sum(len(t or "") for t in texto_nativo_por_pagina)
        if total_nativo > 0:
            resultado["detalhes"].append(
                f"Texto nativo extraído ({total_nativo} caracteres)."
            )
        if tentou_ocr_pagina and chars_ocr_pagina > 0:
            resultado["detalhes"].append(
                f"OCR por página extraído ({chars_ocr_pagina} caracteres) em {cfg.dpi} DPI (psm={cfg.psm}, oem={cfg.oem}, lang={cfg.lang})."
            )
        if tentou_ocr_imagem and chars_ocr_imagem > 0:
            resultado["detalhes"].append(
                f"OCR por imagem embutida extraído ({chars_ocr_imagem} caracteres) (psm={cfg.psm}, oem={cfg.oem}, lang={cfg.lang})."
            )
        if (tentou_ocr_pagina or tentou_ocr_imagem) and (
            chars_ocr_pagina + chars_ocr_imagem == 0
        ):
            resultado["detalhes"].append(
                "OCR executado, porém nenhum texto foi identificado nas imagens."
            )
        if not resultado["tem_texto"]:
            resultado["detalhes"].append("Nenhum texto detectado (nativo ou via OCR).")

    except PyPDF2.errors.PdfReadError:
        resultado["valido"] = False
        resultado["detalhes"].append("O arquivo não é um PDF válido ou está corrompido.")
    except Exception as exc:
        resultado["valido"] = False
        resultado["detalhes"].append(f"Erro ao processar PDF: {exc}")
        resultado["detalhes"].append(f"Traceback: {traceback.format_exc()}")

    return finalizar_resultado(resultado)
