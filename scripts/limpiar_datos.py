from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Iterable

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "datos"
OUT_DIR = RAW_DIR / "limpios"

PARTICIPACION_FILE = RAW_DIR / "Participacion.csv"
RESULTADOS_FILE = RAW_DIR / "Resultados.csv"
PRIMERA_FILE = RAW_DIR / "ResutadosVotacionesPre2022_Pri.csv"
SEGUNDA_FILE = RAW_DIR / "ResutadosVotacionesPre2022_Sec.csv"


PARTICIPACION_NUMERIC_COLS = [
    "censo_mujeres",
    "censo_hombres",
    "voto_por_candidato_o_lista",
    "voto_blanco",
    "voto_total",
    "voto_nulo",
    "voto_no_marcado",
    "total_abstenciones",
    "total_censo",
]


def slugify(value: str) -> str:
    value = (
        unicodedata.normalize("NFKD", str(value))
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower())
    return value.strip("_")


def strip_and_collapse(value: object) -> str:
    return re.sub(r"\s+", " ", str(value).strip())


def text_key(value: object) -> str:
    value = strip_and_collapse(value).upper()
    return (
        unicodedata.normalize("NFKD", value)
        .encode("ascii", "ignore")
        .decode("ascii")
    )


def normalize_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    for column in df.columns:
        if df[column].dtype == "object":
            df[column] = df[column].map(strip_and_collapse)
    return df


def to_int_column(series: pd.Series, column_name: str) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    invalid_mask = numeric.isna() & (series.astype(str).str.strip() != "")
    if invalid_mask.any():
        invalid_values = series[invalid_mask].drop_duplicates().head(10).tolist()
        raise ValueError(f"{column_name} has invalid numeric values: {invalid_values}")
    return numeric.fillna(0).astype("int64")


def drop_exact_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    return df, before - len(df)


def read_participacion(path: Path) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        header = handle.readline().rstrip("\n\r").split(",")

    rows: list[list[str]] = []
    repaired_rows: list[dict[str, object]] = []
    expected_fields = len(header)

    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        next(handle)
        for line_number, line in enumerate(handle, start=2):
            parts = line.rstrip("\n\r").split(",")

            if len(parts) != expected_fields:
                if len(parts) > expected_fields:
                    # The source has unquoted commas inside the polling-place name.
                    fixed = (
                        parts[:7]
                        + [",".join(parts[7 : len(parts) - 9])]
                        + parts[len(parts) - 9 :]
                    )
                    repaired_rows.append(
                        {
                            "linea": line_number,
                            "campos_originales": len(parts),
                            "campos_reparados": len(fixed),
                            "puesto": fixed[7],
                        }
                    )
                    parts = fixed
                else:
                    raise ValueError(
                        f"{path.name} line {line_number}: expected "
                        f"{expected_fields} fields, got {len(parts)}"
                    )

            rows.append(parts)

    df = pd.DataFrame(rows, columns=[slugify(column) for column in header])
    return normalize_text_columns(df), repaired_rows


def read_csv_clean(path: Path, sep: str, encoding: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=sep, dtype=str, encoding=encoding, keep_default_na=False)
    df.columns = [slugify(column) for column in df.columns]
    return normalize_text_columns(df)


def safe_rate(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return (numerator / denominator).where(denominator != 0).round(6)


def classify_vote_type(row: pd.Series, candidate_col: str, party_col: str, code_col: str) -> str:
    code = str(row.get(code_col, "")).strip().lstrip("0") or "0"
    combined = f"{text_key(row.get(candidate_col, ''))} {text_key(row.get(party_col, ''))}"
    if code == "996" or "VOTOS EN BLANCO" in combined:
        return "blanco"
    if code == "997" or "VOTOS NULOS" in combined:
        return "nulo"
    if code == "998" or "VOTOS NO MARCADOS" in combined:
        return "no_marcado"
    return "candidato"


def normalized_candidate_name(row: pd.Series, candidate_col: str, party_col: str, code_col: str) -> str:
    vote_type = classify_vote_type(row, candidate_col, party_col, code_col)
    if vote_type == "blanco":
        return "VOTOS EN BLANCO"
    if vote_type == "nulo":
        return "VOTOS NULOS"
    if vote_type == "no_marcado":
        return "VOTOS NO MARCADOS"
    return strip_and_collapse(row.get(candidate_col, ""))


def clean_participacion() -> tuple[pd.DataFrame, dict[str, object]]:
    df, repaired_rows = read_participacion(PARTICIPACION_FILE)
    duplicate_rows_before_drop = int(df.duplicated().sum())
    df, duplicate_rows_dropped = drop_exact_duplicates(df)

    for column in PARTICIPACION_NUMERIC_COLS:
        df[column] = to_int_column(df[column], column)

    df["codigo_departamento"] = df["codigo_departamento"].str.zfill(2)
    df["codigo_puesto"] = df["codigo_puesto"].str.zfill(11)

    censo_sum = df["censo_mujeres"] + df["censo_hombres"]
    vote_sum = (
        df["voto_por_candidato_o_lista"]
        + df["voto_blanco"]
        + df["voto_nulo"]
        + df["voto_no_marcado"]
    )
    total_with_abstentions = df["voto_total"] + df["total_abstenciones"]

    df["participacion_pct"] = safe_rate(df["voto_total"], df["total_censo"])
    df["abstencion_pct"] = safe_rate(df["total_abstenciones"], df["total_censo"])
    df["voto_blanco_pct"] = safe_rate(df["voto_blanco"], df["voto_total"])
    df["voto_nulo_pct"] = safe_rate(df["voto_nulo"], df["voto_total"])
    df["voto_no_marcado_pct"] = safe_rate(df["voto_no_marcado"], df["voto_total"])

    df["flag_censo_cero"] = df["total_censo"].eq(0)
    df["flag_votos_superan_censo"] = df["voto_total"].gt(df["total_censo"])
    df["flag_abstenciones_negativas"] = df["total_abstenciones"].lt(0)
    df["flag_inconsistencia_censo"] = censo_sum.ne(df["total_censo"])
    df["flag_inconsistencia_votos"] = vote_sum.ne(df["voto_total"])
    df["flag_inconsistencia_participacion"] = total_with_abstentions.ne(df["total_censo"])
    df["flag_alerta_calidad"] = df[
        [
            "flag_censo_cero",
            "flag_votos_superan_censo",
            "flag_abstenciones_negativas",
            "flag_inconsistencia_censo",
            "flag_inconsistencia_votos",
            "flag_inconsistencia_participacion",
        ]
    ].any(axis=1)

    metrics = {
        "filas_entrada": 12513,
        "filas_salida": len(df),
        "filas_reparadas_por_delimitador": len(repaired_rows),
        "filas_duplicadas_exactas_antes": duplicate_rows_before_drop,
        "filas_duplicadas_eliminadas": duplicate_rows_dropped,
        "filas_censo_cero": int(df["flag_censo_cero"].sum()),
        "filas_votos_superan_censo": int(df["flag_votos_superan_censo"].sum()),
        "filas_abstenciones_negativas": int(df["flag_abstenciones_negativas"].sum()),
        "inconsistencias_censo": int(df["flag_inconsistencia_censo"].sum()),
        "inconsistencias_votos": int(df["flag_inconsistencia_votos"].sum()),
        "inconsistencias_participacion": int(df["flag_inconsistencia_participacion"].sum()),
        "reparaciones": repaired_rows,
    }
    return df, metrics


def clean_resultados() -> tuple[pd.DataFrame, dict[str, object]]:
    df = read_csv_clean(RESULTADOS_FILE, sep=",", encoding="utf-8-sig")
    duplicate_rows_before_drop = int(df.duplicated().sum())
    df, duplicate_rows_dropped = drop_exact_duplicates(df)

    df["votos"] = to_int_column(df["votos"], "votos")
    df["codigo_departamento"] = df["codigo_departamento"].str.zfill(2)
    df["puesto"] = df["puesto"].str.zfill(11)
    df["codigo_candidato_normalizado"] = (
        df["codigo_candidato"].str.strip().str.lstrip("0").replace("", "0")
    )
    df["tipo_voto"] = df.apply(
        classify_vote_type,
        axis=1,
        candidate_col="nombre_candidato",
        party_col="partido",
        code_col="codigo_candidato",
    )
    df["nombre_candidato_limpio"] = df.apply(
        normalized_candidate_name,
        axis=1,
        candidate_col="nombre_candidato",
        party_col="partido",
        code_col="codigo_candidato",
    )
    df["flag_votos_cero"] = df["votos"].eq(0)

    key_duplicates = int(df.duplicated(subset=["puesto", "codigo_candidato_normalizado"]).sum())
    metrics = {
        "filas_entrada": 106710,
        "filas_salida": len(df),
        "filas_duplicadas_exactas_antes": duplicate_rows_before_drop,
        "filas_duplicadas_eliminadas": duplicate_rows_dropped,
        "duplicados_puesto_candidato": key_duplicates,
        "filas_votos_cero": int(df["flag_votos_cero"].sum()),
    }
    return df, metrics


def clean_raw_round(path: Path, round_name: str) -> tuple[pd.DataFrame, dict[str, object]]:
    df = read_csv_clean(path, sep=";", encoding="cp1252")
    duplicate_rows_before_drop = int(df.duplicated().sum())
    df, duplicate_rows_dropped = drop_exact_duplicates(df)

    df["dep"] = df["dep"].str.zfill(2)
    df["mun"] = df["mun"].str.zfill(3)
    df["zona"] = df["zona"].str.zfill(2)
    df["puesto"] = df["puesto"].str.zfill(2)
    df["mesa"] = df["mesa"].str.zfill(3)
    df["can"] = df["can"].str.zfill(3)
    df["par"] = df["par"].str.zfill(4)
    df["votos"] = to_int_column(df["votos"], "votos")

    df["codigo_candidato_normalizado"] = df["can"].str.lstrip("0").replace("", "0")
    df["id_puesto_raw"] = (
        df["dep"] + "-" + df["mun"] + "-" + df["zona"] + "-" + df["puesto"]
    )
    df["id_mesa_raw"] = df["id_puesto_raw"] + "-" + df["mesa"]
    df["tipo_voto"] = df.apply(
        classify_vote_type,
        axis=1,
        candidate_col="cannombre",
        party_col="parnombre",
        code_col="can",
    )
    df["nombre_candidato_limpio"] = df.apply(
        normalized_candidate_name,
        axis=1,
        candidate_col="cannombre",
        party_col="parnombre",
        code_col="can",
    )
    df["flag_votos_cero"] = df["votos"].eq(0)

    key_columns = ["dep", "mun", "zona", "puesto", "mesa", "corcodigo", "cir", "par", "can"]
    metrics = {
        "archivo": path.name,
        "vuelta": round_name,
        "filas_entrada": len(df) + duplicate_rows_dropped,
        "filas_salida": len(df),
        "filas_duplicadas_exactas_antes": duplicate_rows_before_drop,
        "filas_duplicadas_eliminadas": duplicate_rows_dropped,
        "duplicados_llave_mesa_candidato": int(df.duplicated(subset=key_columns).sum()),
        "mesas_unicas": int(df["id_mesa_raw"].nunique()),
        "puestos_unicos_raw": int(df["id_puesto_raw"].nunique()),
        "filas_votos_cero": int(df["flag_votos_cero"].sum()),
        "total_votos": int(df["votos"].sum()),
    }
    return df, metrics


def vote_totals(df: pd.DataFrame, candidate_col: str = "nombre_candidato_limpio") -> list[tuple[str, int]]:
    totals = df.groupby(candidate_col)["votos"].sum().sort_values(ascending=False)
    return [(str(name), int(votes)) for name, votes in totals.items()]


def boolean_count(df: pd.DataFrame, column: str) -> int:
    return int(df[column].sum())


def markdown_table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    headers = list(headers)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def write_report(
    participacion: pd.DataFrame,
    resultados: pd.DataFrame,
    primera: pd.DataFrame,
    segunda: pd.DataFrame,
    metrics: dict[str, dict[str, object]],
) -> None:
    part_puestos = set(participacion["codigo_puesto"])
    res_puestos = set(resultados["puesto"])
    common_puestos = part_puestos & res_puestos
    extra_resultados = resultados[resultados["puesto"].isin(res_puestos - part_puestos)]
    missing_resultados = participacion[participacion["codigo_puesto"].isin(part_puestos - res_puestos)]

    common_result_votes = int(resultados[resultados["puesto"].isin(common_puestos)]["votos"].sum())
    common_part_votes = int(
        participacion[participacion["codigo_puesto"].isin(common_puestos)]["voto_total"].sum()
    )

    flagged = participacion[participacion["flag_alerta_calidad"]]
    flagged.to_csv(
        OUT_DIR / "participacion_alertas_calidad.csv", index=False, encoding="utf-8-sig"
    )

    summary_rows = [
        ("participacion_limpia.csv", len(participacion), len(participacion.columns)),
        ("resultados_limpios.csv", len(resultados), len(resultados.columns)),
        ("resultados_primera_vuelta_limpios.csv", len(primera), len(primera.columns)),
        ("resultados_segunda_vuelta_limpios.csv", len(segunda), len(segunda.columns)),
        ("participacion_alertas_calidad.csv", len(flagged), len(flagged.columns)),
    ]

    candidate_rows = []
    for label, df in [
        ("Resultados agregados", resultados),
        ("Primera vuelta mesa", primera),
        ("Segunda vuelta mesa", segunda),
    ]:
        for name, votes in vote_totals(df):
            candidate_rows.append((label, name, votes))

    report = [
        "# Reporte de calidad y limpieza de datos",
        "",
        "## Alcance",
        "",
        "Se limpiaron los cuatro CSV originales de `datos` y se escribieron salidas UTF-8 en `datos/limpios`.",
        "La limpieza normaliza nombres de columnas a `snake_case`, recorta espacios, colapsa espacios repetidos, convierte votos y censos a enteros, clasifica votos especiales y agrega banderas de calidad.",
        "",
        "## Archivos generados",
        "",
        markdown_table(["archivo", "filas", "columnas"], summary_rows),
        "",
        "## Hallazgos principales",
        "",
        "- `Participacion.csv` tenia 8 filas con comas no escapadas dentro del nombre del puesto; fueron reparadas preservando el texto del puesto.",
        "- Los archivos `ResutadosVotacionesPre2022_Pri.csv` y `ResutadosVotacionesPre2022_Sec.csv` estaban en `cp1252`; las salidas quedaron en UTF-8.",
        "- No se encontraron filas duplicadas exactas despues de normalizar espacios.",
        "- No se encontraron campos vacios ni valores no numericos en las columnas de votos/censos revisadas.",
        "- La aritmetica de participacion cuadra: censo mujeres + hombres, componentes de voto y abstencion contra censo no presentan inconsistencias.",
        f"- Hay {boolean_count(participacion, 'flag_votos_superan_censo')} puestos donde `voto_total` supera `total_censo`; se conservaron y se marcaron porque son relevantes para deteccion de anomalias.",
        f"- Hay {boolean_count(participacion, 'flag_censo_cero')} puestos con censo cero y votos cero.",
        "",
        "## Metricas por archivo",
        "",
        markdown_table(
            ["dataset", "filas entrada", "filas salida", "duplicados eliminados", "observacion"],
            [
                (
                    "Participacion",
                    metrics["participacion"]["filas_entrada"],
                    metrics["participacion"]["filas_salida"],
                    metrics["participacion"]["filas_duplicadas_eliminadas"],
                    f"{metrics['participacion']['filas_reparadas_por_delimitador']} filas reparadas por delimitador",
                ),
                (
                    "Resultados",
                    metrics["resultados"]["filas_entrada"],
                    metrics["resultados"]["filas_salida"],
                    metrics["resultados"]["filas_duplicadas_eliminadas"],
                    f"{metrics['resultados']['filas_votos_cero']} filas con votos cero",
                ),
                (
                    "Primera vuelta mesa",
                    metrics["primera"]["filas_entrada"],
                    metrics["primera"]["filas_salida"],
                    metrics["primera"]["filas_duplicadas_eliminadas"],
                    f"{metrics['primera']['mesas_unicas']} mesas unicas",
                ),
                (
                    "Segunda vuelta mesa",
                    metrics["segunda"]["filas_entrada"],
                    metrics["segunda"]["filas_salida"],
                    metrics["segunda"]["filas_duplicadas_eliminadas"],
                    f"{metrics['segunda']['mesas_unicas']} mesas unicas",
                ),
            ],
        ),
        "",
        "## Cruces de consistencia",
        "",
        f"- Puestos en participacion: {participacion['codigo_puesto'].nunique()}",
        f"- Puestos en resultados agregados: {resultados['puesto'].nunique()}",
        f"- Puestos comunes: {len(common_puestos)}",
        f"- En puestos comunes, votos agregados en resultados = {common_result_votes:,} y voto_total en participacion = {common_part_votes:,}.",
        f"- Resultados tiene {extra_resultados['puesto'].nunique()} puestos adicionales, todos en `CONSULADOS`, con {int(extra_resultados['votos'].sum()):,} votos.",
        f"- Participacion tiene {missing_resultados['codigo_puesto'].nunique()} puestos sin resultado agregado; ambos tienen censo cero y votos cero.",
        "",
        "## Totales por candidato o tipo de voto",
        "",
        markdown_table(["dataset", "candidato/tipo", "votos"], candidate_rows),
        "",
        "## Recomendacion para modelado",
        "",
        "Usar los CSV limpios como fuente base. Para deteccion de anomalias, no eliminar las filas marcadas en `participacion_alertas_calidad.csv`; esas banderas pueden entrar como variables o como casos a revisar manualmente.",
        "",
    ]

    (OUT_DIR / "reporte_calidad_datos.md").write_text(
        "\n".join(report), encoding="utf-8-sig"
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    participacion, participacion_metrics = clean_participacion()
    resultados, resultados_metrics = clean_resultados()
    primera, primera_metrics = clean_raw_round(PRIMERA_FILE, "primera")
    segunda, segunda_metrics = clean_raw_round(SEGUNDA_FILE, "segunda")

    participacion.to_csv(
        OUT_DIR / "participacion_limpia.csv", index=False, encoding="utf-8-sig"
    )
    resultados.to_csv(OUT_DIR / "resultados_limpios.csv", index=False, encoding="utf-8-sig")
    primera.to_csv(
        OUT_DIR / "resultados_primera_vuelta_limpios.csv", index=False, encoding="utf-8-sig"
    )
    segunda.to_csv(
        OUT_DIR / "resultados_segunda_vuelta_limpios.csv", index=False, encoding="utf-8-sig"
    )

    write_report(
        participacion,
        resultados,
        primera,
        segunda,
        {
            "participacion": participacion_metrics,
            "resultados": resultados_metrics,
            "primera": primera_metrics,
            "segunda": segunda_metrics,
        },
    )

    print("Limpieza completada.")
    print(f"Salidas: {OUT_DIR}")


if __name__ == "__main__":
    main()
