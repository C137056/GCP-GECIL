"""Testes unitários básicos para a biblioteca gecil_readers."""

import io
import tempfile
import unittest
from pathlib import Path

import openpyxl
from docx import Document
from pptx import Presentation

from gecil_readers import (
    OCRConfig,
    ler_csv_bytes,
    ler_docx_bytes,
    ler_pptx_bytes,
    ler_txt_bytes,
    ler_xlsx_bytes,
    validar_arquivo,
    varrer_bucket_gcs,
)


class TestGecilReaders(unittest.TestCase):
    def test_ler_txt_bytes_valido_e_vazio(self):
        res_ok = ler_txt_bytes("Evidência de controle interno".encode("utf-8"), "a.txt")
        self.assertTrue(res_ok["valido"])
        self.assertTrue(res_ok["tem_texto"])
        self.assertEqual(res_ok["texto_extraido"], "Evidência de controle interno")

        res_vazio = ler_txt_bytes(b"   \n  ", "vazio.txt")
        self.assertFalse(res_vazio["valido"])
        self.assertFalse(res_vazio["tem_texto"])

    def test_ler_csv_bytes(self):
        res = ler_csv_bytes("col1;col2\n10;teste".encode("latin-1"), "dados.csv")
        self.assertTrue(res["valido"])
        self.assertTrue(res["tem_texto"])
        self.assertIn("teste", res["texto_extraido"])

    def test_ler_docx_bytes(self):
        buf = io.BytesIO()
        doc = Document()
        doc.add_paragraph("Relatório de Auditoria")
        doc.save(buf)
        res = ler_docx_bytes(buf.getvalue(), "doc.docx")
        self.assertTrue(res["valido"])
        self.assertIn("Relatório de Auditoria", res["texto_extraido"])

    def test_ler_xlsx_bytes(self):
        buf = io.BytesIO()
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Risco", "Categoria"])
        ws.append(["Falha de acesso", "Risco de TI"])
        wb.save(buf)
        res = ler_xlsx_bytes(buf.getvalue(), "planilha.xlsx")
        self.assertTrue(res["valido"])
        self.assertEqual(res["num_paginas"], 1)
        self.assertIn("Risco de TI", res["texto_extraido"])

    def test_ler_pptx_bytes(self):
        buf = io.BytesIO()
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Apresentação CI"
        prs.save(buf)
        res = ler_pptx_bytes(buf.getvalue(), "slides.pptx")
        self.assertTrue(res["valido"])
        self.assertEqual(res["num_paginas"], 1)
        self.assertIn("Apresentação CI", res["texto_extraido"])

    def test_validar_arquivo_local_e_extensao_nao_suportada(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "teste.txt"
            p.write_text("Conteúdo local", encoding="utf-8")
            res = validar_arquivo(p, ocr_config=OCRConfig(enabled=False))
            self.assertTrue(res["valido"])
            self.assertEqual(res["texto_extraido"], "Conteúdo local")

        res_desc = validar_arquivo("arquivo.xyz", conteudo_bytes=b"123")
        self.assertFalse(res_desc["valido"])
        self.assertEqual(res_desc["tipo_arquivo"], "DESCONHECIDO")

    def test_varrer_bucket_gcs_inclui_dh_carga(self):
        class _FakeBlob:
            def __init__(self, name, data):
                self.name = name
                self._data = data

            def exists(self):
                return True

            def download_as_bytes(self):
                return self._data

        class _FakeBucket:
            def __init__(self, blobs):
                self._blobs = {b.name: b for b in blobs}

            def blob(self, name):
                return self._blobs[name]

        class _FakeClient:
            def __init__(self, blobs):
                self._blobs = blobs
                self._bucket = _FakeBucket(blobs)

            def get_bucket(self, name):
                return self._bucket

            def list_blobs(self, bucket, prefix=None):
                return self._blobs

        fake_client = _FakeClient(
            [
                _FakeBlob("a.txt", b"Texto A"),
                _FakeBlob("b.txt", b"Texto B"),
            ]
        )
        df = varrer_bucket_gcs("meu-bucket", client=fake_client, verbose=False)
        self.assertEqual(len(df), 2)
        self.assertIn("dh_carga", df.columns)
        self.assertEqual(df["dh_carga"].iloc[0], df["dh_carga"].iloc[1])


if __name__ == "__main__":
    unittest.main()
