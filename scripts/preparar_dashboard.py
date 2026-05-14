from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DATA = ROOT / "frontend" / "data"

ANOMALIES_FILE = ROOT / "datos" / "modelo" / "anomalias_puestos.csv"
FEATURES_FILE = ROOT / "datos" / "modelo" / "features_entrenamiento_puestos.csv"
MODEL_FILE = ROOT / "modelos" / "modelo_anomalias_isolation_forest.joblib"


CODE_COLUMNS = {
    "codigo_departamento",
    "codigo_municipio",
    "codigo_puesto",
}
TEXT_COLUMNS = {
    "departamento",
    "municipio",
    "puesto",
    "mad_feature_principal",
    "local_feature_principal",
    "grupo_local_usado",
    "razones_anomalia",
}
BOOL_COLUMNS = {
    "anomalia_detectada",
    "alerta_estadistica",
    "alerta_mad",
    "alerta_local",
    "alerta_iforest",
    "flag_alerta_calidad",
    "flag_censo_cero",
    "flag_votos_superan_censo",
    "flag_abstenciones_negativas",
}


DISPLAY_COLUMNS = [
    "anomalia_detectada",
    "score_anomalia_0_100",
    "departamento",
    "municipio",
    "codigo_puesto",
    "puesto",
    "participacion_pct",
    "voto_total",
    "total_censo",
    "alerta_mad",
    "alerta_local",
    "alerta_iforest",
    "razones_anomalia",
]


RELATIONSHIP_COLUMNS = [
    "score_anomalia_0_100",
    "participacion_pct",
    "abstencion_pct",
    "voto_blanco_pct",
    "voto_nulo_pct",
    "voto_no_marcado_pct",
    "top_share",
    "margen_top2",
    "hhi_resultados",
    "share_gustavo_petro",
    "share_rodolfo_hernandez",
    "share_federico_gutierrez",
    "share_sergio_fajardo",
    "total_censo_log1p",
    "num_opciones_con_votos",
]


COLUMN_LABELS = {
    "score_anomalia_0_100": "Anomaly score",
    "participacion_pct": "Turnout rate",
    "abstencion_pct": "Abstention rate",
    "voto_blanco_pct": "Blank vote rate",
    "voto_nulo_pct": "Null vote rate",
    "voto_no_marcado_pct": "Unmarked vote rate",
    "top_share": "Top option share",
    "second_share": "Second option share",
    "margen_top2": "Top-two margin",
    "hhi_resultados": "Vote concentration",
    "share_gustavo_petro": "Gustavo Petro share",
    "share_rodolfo_hernandez": "Rodolfo Hernandez share",
    "share_federico_gutierrez": "Federico Gutierrez share",
    "share_sergio_fajardo": "Sergio Fajardo share",
    "share_votos_en_blanco": "Blank vote share",
    "share_votos_nulos": "Null vote share",
    "share_votos_no_marcados": "Unmarked vote share",
    "total_censo_log1p": "Log census",
    "num_opciones_con_votos": "Options with votes",
    "mad_score": "MAD score",
    "local_deviation_score": "Local deviation score",
    "iforest_score_raw": "Isolation Forest score",
}


METHODS = [
    {
        "key": "mad",
        "title": "MAD robust deviation",
        "weight": 0.30,
        "summary": "Compares each polling place against the global median using Median Absolute Deviation.",
        "evidence": "High values mean one or more rates or shares sit far from the national robust center.",
    },
    {
        "key": "local",
        "title": "Local peer deviation",
        "weight": 0.30,
        "summary": "Compares each polling place with peers in the same municipality, then department when the local group is small.",
        "evidence": "High values mean the place is unusual relative to nearby electoral behavior.",
    },
    {
        "key": "iforest",
        "title": "Isolation Forest",
        "weight": 0.40,
        "summary": "Learns multivariate patterns across turnout, census, vote shares, concentration, and quality flags.",
        "evidence": "Rows isolated quickly by many random trees receive higher anomaly scores.",
    },
]


def to_json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        rounded = round(float(value), 6)
        return int(rounded) if rounded.is_integer() else rounded
    return value


def read_scored() -> pd.DataFrame:
    df = pd.read_csv(ANOMALIES_FILE, dtype=str, encoding="utf-8-sig")
    for column in BOOL_COLUMNS:
        if column in df.columns:
            df[column] = df[column].astype(str).str.strip().str.lower().isin({"true", "1", "yes"})
    for column in df.columns:
        if column not in CODE_COLUMNS | TEXT_COLUMNS | BOOL_COLUMNS:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    for column in CODE_COLUMNS:
        if column in df.columns:
            width = 11 if column == "codigo_puesto" else 2 if column == "codigo_departamento" else 0
            df[column] = df[column].astype(str).str.zfill(width) if width else df[column].astype(str)
    return df


def csv_line_count(path: Path, encoding: str = "utf-8-sig") -> int:
    with path.open("r", encoding=encoding, errors="replace") as handle:
        return max(sum(1 for _ in handle) - 1, 0)


def file_info(path: Path, rows: int | None = None, columns: int | None = None) -> dict[str, Any]:
    return {
        "name": path.name,
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "rows": rows,
        "columns": columns,
        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
    }


def build_histogram(df: pd.DataFrame) -> list[dict[str, Any]]:
    bins = np.linspace(0, 100, 21)
    normal = df[~df["anomalia_detectada"]]["score_anomalia_0_100"].to_numpy(dtype=float)
    anomalous = df[df["anomalia_detectada"]]["score_anomalia_0_100"].to_numpy(dtype=float)
    normal_counts, _ = np.histogram(normal, bins=bins)
    anomaly_counts, _ = np.histogram(anomalous, bins=bins)
    return [
        {
            "from": int(bins[i]),
            "to": int(bins[i + 1]),
            "normal": int(normal_counts[i]),
            "anomaly": int(anomaly_counts[i]),
        }
        for i in range(len(bins) - 1)
    ]


def build_department_stats(df: pd.DataFrame) -> list[dict[str, Any]]:
    grouped = (
        df.groupby("departamento", dropna=False)
        .agg(
            total=("codigo_puesto", "count"),
            anomalies=("anomalia_detectada", "sum"),
            avg_score=("score_anomalia_0_100", "mean"),
            max_score=("score_anomalia_0_100", "max"),
        )
        .reset_index()
    )
    grouped["rate"] = grouped["anomalies"] / grouped["total"]
    grouped = grouped.sort_values(["rate", "anomalies"], ascending=False)
    return [
        {
            "departamento": str(row.departamento).strip(),
            "total": int(row.total),
            "anomalies": int(row.anomalies),
            "rate": round(float(row.rate), 6),
            "avg_score": round(float(row.avg_score), 4),
            "max_score": round(float(row.max_score), 4),
        }
        for row in grouped.itertuples(index=False)
    ]


def build_method_counts(df: pd.DataFrame) -> dict[str, Any]:
    fields = ["alerta_mad", "alerta_local", "alerta_iforest", "flag_alerta_calidad"]
    counts = {field: int(df[field].sum()) for field in fields}
    counts["anomalia_detectada"] = int(df["anomalia_detectada"].sum())
    overlaps = (
        df.assign(
            combo=df[fields]
            .replace({True: 1, False: 0})
            .astype(str)
            .agg("".join, axis=1)
        )
        .groupby("combo")
        .size()
        .sort_values(ascending=False)
    )
    return {
        "counts": counts,
        "overlaps": [{"combo": combo, "count": int(count)} for combo, count in overlaps.items()],
    }


def build_correlations(df: pd.DataFrame) -> dict[str, Any]:
    cols = [column for column in RELATIONSHIP_COLUMNS if column in df.columns]
    corr = df[cols].corr(numeric_only=True).replace([np.inf, -np.inf], np.nan).fillna(0)
    return {
        "columns": cols,
        "labels": [COLUMN_LABELS.get(column, column) for column in cols],
        "matrix": [
            [round(float(value), 4) for value in row]
            for row in corr.to_numpy(dtype=float)
        ],
    }


def build_feature_stats(df: pd.DataFrame, feature_cols: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for column in feature_cols:
        if column not in df.columns:
            continue
        values = pd.to_numeric(df[column].astype(int) if df[column].dtype == bool else df[column], errors="coerce").dropna()
        if values.empty:
            continue
        rows.append(
            {
                "feature": column,
                "label": COLUMN_LABELS.get(column, column),
                "min": round(float(values.min()), 6),
                "q25": round(float(values.quantile(0.25)), 6),
                "median": round(float(values.median()), 6),
                "q75": round(float(values.quantile(0.75)), 6),
                "max": round(float(values.max()), 6),
                "mean": round(float(values.mean()), 6),
            }
        )
    return rows


def build_files(scored: pd.DataFrame, feature_cols: list[str]) -> list[dict[str, Any]]:
    known = [
        (ROOT / "datos" / "Participacion.csv", 12513, 17),
        (ROOT / "datos" / "Resultados.csv", 106710, 13),
        (ROOT / "datos" / "ResutadosVotacionesPre2022_Pri.csv", 727510, 16),
        (ROOT / "datos" / "ResutadosVotacionesPre2022_Sec.csv", 398386, 16),
        (ROOT / "datos" / "limpios" / "participacion_limpia.csv", 12513, 29),
        (ROOT / "datos" / "limpios" / "resultados_limpios.csv", 106710, 17),
        (ROOT / "datos" / "limpios" / "resultados_primera_vuelta_limpios.csv", 727510, 22),
        (ROOT / "datos" / "limpios" / "resultados_segunda_vuelta_limpios.csv", 398386, 22),
        (ANOMALIES_FILE, len(scored), len(scored.columns)),
        (FEATURES_FILE, len(scored), len(feature_cols)),
        (MODEL_FILE, None, None),
    ]
    return [file_info(path, rows, columns) for path, rows, columns in known if path.exists()]


def main() -> None:
    FRONTEND_DATA.mkdir(parents=True, exist_ok=True)
    scored = read_scored()
    model = joblib.load(MODEL_FILE)
    feature_cols = list(model["feature_cols"])

    data_columns = list(scored.columns)
    data_rows = [
        [to_json_value(value) for value in row]
        for row in scored[data_columns].itertuples(index=False, name=None)
    ]
    top_anomalies = (
        scored.sort_values("score_anomalia_0_100", ascending=False)
        .head(25)
        .replace({np.nan: None})
        .to_dict(orient="records")
    )

    metadata = {
        "generated_from": "datos/modelo/anomalias_puestos.csv",
        "training_rows": int(model["training_rows"]),
        "feature_count": len(feature_cols),
        "score_threshold": round(float(model["score_threshold"]), 6),
        "contamination": float(model["contamination"]),
        "random_state": int(model["random_state"]),
        "anomalies": int(scored["anomalia_detectada"].sum()),
        "statistical_alerts": int(scored["alerta_estadistica"].sum()),
        "mad_alerts": int(scored["alerta_mad"].sum()),
        "local_alerts": int(scored["alerta_local"].sum()),
        "iforest_alerts": int(scored["alerta_iforest"].sum()),
        "quality_alerts": int(scored["flag_alerta_calidad"].sum()),
        "max_score": round(float(scored["score_anomalia_0_100"].max()), 4),
        "min_anomaly_score": round(
            float(scored.loc[scored["anomalia_detectada"], "score_anomalia_0_100"].min()), 4
        ),
    }

    payload = {
        "metadata": metadata,
        "methods": METHODS,
        "files": build_files(scored, feature_cols),
        "columns": data_columns,
        "displayColumns": DISPLAY_COLUMNS,
        "columnLabels": COLUMN_LABELS,
        "featureColumns": feature_cols,
        "rows": data_rows,
        "topAnomalies": [
            {key: to_json_value(value) for key, value in row.items()}
            for row in top_anomalies
        ],
        "histogram": build_histogram(scored),
        "departmentStats": build_department_stats(scored),
        "methodCounts": build_method_counts(scored),
        "correlations": build_correlations(scored),
        "featureStats": build_feature_stats(scored, feature_cols),
        "downloads": [
            {"label": "Scored anomaly table", "href": "/datos/modelo/anomalias_puestos.csv"},
            {"label": "Training feature table", "href": "/datos/modelo/features_entrenamiento_puestos.csv"},
            {"label": "Training report", "href": "/datos/modelo/reporte_entrenamiento_anomalias.md"},
            {"label": "Cleaning report", "href": "/datos/limpios/reporte_calidad_datos.md"},
            {"label": "Isolation Forest model", "href": "/modelos/modelo_anomalias_isolation_forest.joblib"},
        ],
    }

    output = FRONTEND_DATA / "dashboard_data.json"
    output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Dashboard data written: {output}")
    print(f"Rows: {len(scored)}")
    print(f"Columns: {len(data_columns)}")


if __name__ == "__main__":
    main()
