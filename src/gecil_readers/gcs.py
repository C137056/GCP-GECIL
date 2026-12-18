"""Utilitários para download e varredura de buckets no Google Cloud Storage."""

import traceback
from typing import Any, Iterable, Optional

import pandas as pd

from .config import OCRConfig


def get_storage_client(project_id: Optional[str] = None) -> Any:
    """Cria um cliente do Google Cloud Storage."""
    from google.cloud import storage

    return storage.Client(project=project_id) if project_id else storage.Client()


def download_blob_as_bytes(
    gcs_file_path: str,
    *,
    client: Any = None,
    project_id: Optional[str] = None,
    verbose: bool = True,
) -> bytes:
    """Baixa um arquivo `gs://bucket/caminho` do GCS em bytes."""
    gcs_client = client or get_storage_client(project_id)
    path_parts = gcs_file_path.replace("gs://", "", 1).split("/", 1)
    bucket_name = path_parts[0]
    blob_path = path_parts[1] if len(path_parts) > 1 else ""

    bucket = gcs_client.bucket(bucket_name)
    blob = bucket.blob(blob_path)

    if not blob.exists():
        raise FileNotFoundError(f"Arquivo não encontrado no GCS: {gcs_file_path}")

    if verbose:
        print(f"DEBUG: Baixando {gcs_file_path}...")
    conteudo = blob.download_as_bytes()
    if verbose:
        print(
            f"DEBUG: Download de {gcs_file_path} concluído. Tamanho: {len(conteudo)} bytes."
        )
    return conteudo


def varrer_bucket_gcs(
    bucket_name: str,
    *,
    prefix: Optional[str] = None,
    project_id: Optional[str] = None,
    extensoes: Optional[Iterable[str]] = None,
    ocr_config: Optional[OCRConfig] = None,
    client: Any = None,
    dh_carga: Optional[str] = None,
    verbose: bool = True,
) -> pd.DataFrame:
    """Varre um bucket/prefixo no GCS, valida os arquivos e retorna um DataFrame pronto para o BigQuery."""
    from .dispatcher import EXTENSOES_SUPORTADAS, validar_arquivo

    dh_carga_execucao = dh_carga or pd.Timestamp.now("UTC").strftime(
        "%Y-%m-%d %H:%M:%S.%f%z"
    )
    extensoes_permitidas = {
        e.lower().lstrip(".") for e in (extensoes or EXTENSOES_SUPORTADAS)
    }
    gcs_client = client or get_storage_client(project_id)
    bucket = gcs_client.get_bucket(bucket_name)
    blobs_iterator = gcs_client.list_blobs(bucket, prefix=prefix)

    if verbose:
        print(f"Iniciando varredura no bucket '{bucket_name}'...")

    all_validation_results = []
    validation_counter = 0

    for blob in blobs_iterator:
        if blob.name.endswith("/"):
            continue

        gcs_full_path = f"gs://{bucket_name}/{blob.name}"
        extensao = blob.name.rsplit(".", 1)[-1].lower() if "." in blob.name else ""

        if extensao not in extensoes_permitidas:
            if verbose:
                print(f"Ignorando arquivo de extensão não suportada: {blob.name}")
            continue

        validation_counter += 1
        if verbose:
            print(f"Processando arquivo {validation_counter}: {gcs_full_path}")

        agora_utc = pd.Timestamp.now("UTC")
        dh_validacao_str = agora_utc.strftime("%Y-%m-%d %H:%M:%S.%f%z")

        try:
            res = validar_arquivo(
                gcs_full_path,
                project_id=project_id,
                gcs_client=gcs_client,
                ocr_config=ocr_config,
                verbose=verbose,
            )
            detalhes_str = (
                "; ".join(res["detalhes"])
                if isinstance(res.get("detalhes"), list)
                else res.get("detalhes", "")
            )
            all_validation_results.append(
                {
                    "nu_validacao": validation_counter,
                    "no_arquivo": blob.name,
                    "tp_arquivo": res["tipo_arquivo"],
                    "ic_valido": res["valido"],
                    "dh_validacao": dh_validacao_str,
                    "dh_carga": dh_carga_execucao,
                    "ic_existe": res["existe"],
                    "ic_tem_texto": res["tem_texto"],
                    "ic_tem_imagens": res["tem_imagens"],
                    "qt_paginas": res["num_paginas"],
                    "qt_bytes": res["tamanho_bytes"],
                    "ds_detalhes": detalhes_str,
                    "de_texto": res.get("texto_extraido", ""),
                }
            )
        except Exception as exc:
            if verbose:
                print(
                    f"Erro inesperado ao processar o arquivo {gcs_full_path}: {exc}"
                )
            all_validation_results.append(
                {
                    "nu_validacao": validation_counter,
                    "no_arquivo": blob.name,
                    "tp_arquivo": "ERRO_PROCESSAMENTO",
                    "ic_valido": False,
                    "dh_validacao": dh_validacao_str,
                    "dh_carga": dh_carga_execucao,
                    "ic_existe": False,
                    "ic_tem_texto": False,
                    "ic_tem_imagens": False,
                    "qt_paginas": 0,
                    "qt_bytes": 0,
                    "ds_detalhes": f"Erro inesperado na rotina principal: {exc}; Traceback: {traceback.format_exc()}",
                    "de_texto": "",
                }
            )

    if not all_validation_results:
        return pd.DataFrame(
            columns=[
                "nu_validacao",
                "no_arquivo",
                "tp_arquivo",
                "ic_valido",
                "dh_validacao",
                "dh_carga",
                "ic_existe",
                "ic_tem_texto",
                "ic_tem_imagens",
                "qt_paginas",
                "qt_bytes",
                "ds_detalhes",
                "de_texto",
            ]
        )

    df_final = pd.DataFrame(all_validation_results)
    for col in ("ic_valido", "ic_existe", "ic_tem_texto", "ic_tem_imagens"):
        df_final[col] = df_final[col].astype(bool)
    for col in ("qt_paginas", "qt_bytes", "nu_validacao"):
        df_final[col] = pd.to_numeric(df_final[col], errors="coerce").fillna(0).astype(int)

    return df_final
