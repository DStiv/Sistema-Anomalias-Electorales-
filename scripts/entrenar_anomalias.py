from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Iterable

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler


ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "datos" / "limpios"
MODEL_DATA_DIR = ROOT / "datos" / "modelo"
MODEL_DIR = ROOT / "modelos"

PARTICIPACION_FILE = CLEAN_DIR / "participacion_limpia.csv"
RESULTADOS_FILE = CLEAN_DIR / "resultados_limpios.csv"

RANDOM_STATE = 42
CONTAMINATION = 0.02
LOCAL_MIN_GROUP_SIZE = 10


BASE_FEATURES = [
    "participacion_pct",
    "abstencion_pct",
    "voto_blanco_pct",
    "voto_nulo_pct",
    "voto_no_marcado_pct",
    "votos_candidatos_pct",
    "total_censo_log1p",
    "voto_total_log1p",
    "total_abstenciones_log1p",
    "ratio_censo_mujeres",
    "ratio_censo_hombres",
    "diferencia_resultados_participacion_abs",
    "num_opciones_con_votos",
    "top_share",
    "second_share",
    "margen_top2",
    "hhi_resultados",
    "share_votos_en_blanco",
    "share_votos_nulos",
    "share_votos_no_marcados",
]


def slugify(value: object) -> str:
    value = (
        unicodedata.normalize("NFKD", str(value))
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower())
    return value.strip("_")


def safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return (numerator / denominator).replace([np.inf, -np.inf], np.nan).fillna(0)


def top_n_mean(values: np.ndarray, n: int = 5) -> np.ndarray:
    if values.shape[1] == 0:
        return np.zeros(values.shape[0])
    n = min(n, values.shape[1])
    partitioned = np.partition(values, values.shape[1] - n, axis=1)[:, -n:]
    return partitioned.mean(axis=1)


def percentile_rank(values: pd.Series) -> pd.Series:
    return values.rank(method="average", pct=True).fillna(0) * 100


def robust_z_scores(df: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    medians = df[feature_cols].median()
    mad = (df[feature_cols] - medians).abs().median()
    robust_scale = (1.4826 * mad).replace(0, np.nan)
    z = (df[feature_cols] - medians).abs().divide(robust_scale)
    return z.replace([np.inf, -np.inf], np.nan).fillna(0)


def add_global_mad_scores(df: pd.DataFrame, feature_cols: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    z = robust_z_scores(df, feature_cols)
    df["mad_score"] = top_n_mean(z.to_numpy(), n=5)
    df["mad_score_max"] = z.max(axis=1)
    df["mad_feature_principal"] = z.idxmax(axis=1)
    return df, z


def group_robust_z(
    df: pd.DataFrame,
    feature_cols: list[str],
    group_col: str,
    min_group_size: int,
) -> tuple[pd.DataFrame, pd.Series]:
    output = pd.DataFrame(index=df.index, columns=feature_cols, dtype=float)
    group_size = df.groupby(group_col)[group_col].transform("size")
    eligible_mask = group_size.ge(min_group_size)

    for _, indexes in df[eligible_mask].groupby(group_col).groups.items():
        group_values = df.loc[indexes, feature_cols]
        output.loc[indexes, feature_cols] = robust_z_scores(group_values, feature_cols)

    return output, group_size


def add_local_deviation_scores(df: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    municipio_z, municipio_size = group_robust_z(
        df, feature_cols, "codigo_municipio", LOCAL_MIN_GROUP_SIZE
    )
    departamento_z, departamento_size = group_robust_z(
        df, feature_cols, "codigo_departamento", LOCAL_MIN_GROUP_SIZE
    )
    global_z = robust_z_scores(df, feature_cols)

    local_z = municipio_z.copy()
    missing_municipio = local_z.isna().any(axis=1)
    local_z.loc[missing_municipio] = departamento_z.loc[missing_municipio]

    missing_departamento = local_z.isna().any(axis=1)
    local_z.loc[missing_departamento] = global_z.loc[missing_departamento]

    df["grupo_local_usado"] = np.select(
        [
            municipio_size.ge(LOCAL_MIN_GROUP_SIZE),
            departamento_size.ge(LOCAL_MIN_GROUP_SIZE),
        ],
        ["municipio", "departamento"],
        default="global",
    )
    df["tamano_grupo_local"] = np.select(
        [
            municipio_size.ge(LOCAL_MIN_GROUP_SIZE),
            departamento_size.ge(LOCAL_MIN_GROUP_SIZE),
        ],
        [municipio_size, departamento_size],
        default=len(df),
    ).astype(int)
    df["local_deviation_score"] = top_n_mean(local_z.to_numpy(), n=5)
    df["local_deviation_score_max"] = local_z.max(axis=1)
    df["local_feature_principal"] = local_z.idxmax(axis=1)
    return df


def build_feature_table(participacion: pd.DataFrame, resultados: pd.DataFrame) -> pd.DataFrame:
    numeric_cols = [
        "censo_mujeres",
        "censo_hombres",
        "voto_por_candidato_o_lista",
        "voto_blanco",
        "voto_total",
        "voto_nulo",
        "voto_no_marcado",
        "total_abstenciones",
        "total_censo",
        "participacion_pct",
        "abstencion_pct",
        "voto_blanco_pct",
        "voto_nulo_pct",
        "voto_no_marcado_pct",
    ]
    for column in numeric_cols:
        participacion[column] = pd.to_numeric(participacion[column], errors="coerce").fillna(0)

    resultados["votos"] = pd.to_numeric(resultados["votos"], errors="coerce").fillna(0).astype(int)
    resultados["puesto"] = resultados["puesto"].astype(str).str.zfill(11)
    participacion["codigo_puesto"] = participacion["codigo_puesto"].astype(str).str.zfill(11)

    pivot_votes = resultados.pivot_table(
        index="puesto",
        columns="nombre_candidato_limpio",
        values="votos",
        aggfunc="sum",
        fill_value=0,
    )
    pivot_votes.columns = [f"votos_{slugify(column)}" for column in pivot_votes.columns]
    pivot_votes = pivot_votes.reset_index().rename(columns={"puesto": "codigo_puesto"})

    result_total = resultados.groupby("puesto")["votos"].sum().rename("total_votos_resultados")
    opciones_con_votos = (
        resultados[resultados["votos"].gt(0)]
        .groupby("puesto")["nombre_candidato_limpio"]
        .nunique()
        .rename("num_opciones_con_votos")
    )

    df = participacion.merge(pivot_votes, on="codigo_puesto", how="left")
    df = df.merge(result_total, left_on="codigo_puesto", right_index=True, how="left")
    df = df.merge(opciones_con_votos, left_on="codigo_puesto", right_index=True, how="left")
    df["total_votos_resultados"] = df["total_votos_resultados"].fillna(0).astype(int)
    df["num_opciones_con_votos"] = df["num_opciones_con_votos"].fillna(0).astype(int)

    vote_cols = [column for column in df.columns if column.startswith("votos_")]
    df[vote_cols] = df[vote_cols].fillna(0).astype(int)

    share_cols = []
    for vote_col in vote_cols:
        share_col = "share_" + vote_col.removeprefix("votos_")
        df[share_col] = safe_divide(df[vote_col], df["total_votos_resultados"])
        share_cols.append(share_col)

    share_matrix = df[share_cols].to_numpy(dtype=float) if share_cols else np.zeros((len(df), 0))
    if share_matrix.shape[1] > 0:
        sorted_shares = np.sort(share_matrix, axis=1)
        df["top_share"] = sorted_shares[:, -1]
        df["second_share"] = np.where(share_matrix.shape[1] >= 2, sorted_shares[:, -2], 0)
        df["hhi_resultados"] = (share_matrix**2).sum(axis=1)
    else:
        df["top_share"] = 0
        df["second_share"] = 0
        df["hhi_resultados"] = 0

    df["margen_top2"] = df["top_share"] - df["second_share"]
    df["votos_candidatos_pct"] = safe_divide(df["voto_por_candidato_o_lista"], df["voto_total"])
    df["total_censo_log1p"] = np.log1p(df["total_censo"].clip(lower=0))
    df["voto_total_log1p"] = np.log1p(df["voto_total"].clip(lower=0))
    df["total_abstenciones_log1p"] = np.log1p(df["total_abstenciones"].clip(lower=0))
    df["ratio_censo_mujeres"] = safe_divide(df["censo_mujeres"], df["total_censo"])
    df["ratio_censo_hombres"] = safe_divide(df["censo_hombres"], df["total_censo"])
    df["diferencia_resultados_participacion"] = df["total_votos_resultados"] - df["voto_total"]
    df["diferencia_resultados_participacion_abs"] = df[
        "diferencia_resultados_participacion"
    ].abs()

    for column in df.columns:
        if column.startswith("flag_"):
            df[column] = df[column].astype(str).str.lower().eq("true").astype(int)

    return df


def train_isolation_forest(df: pd.DataFrame, feature_cols: list[str]) -> tuple[Pipeline, np.ndarray, np.ndarray]:
    pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", RobustScaler()),
            (
                "isolation_forest",
                IsolationForest(
                    n_estimators=500,
                    contamination=CONTAMINATION,
                    random_state=RANDOM_STATE,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    x = df[feature_cols]
    pipeline.fit(x)
    predictions = pipeline.predict(x)
    anomaly_score = -pipeline.decision_function(x)
    return pipeline, predictions, anomaly_score


def build_reason(row: pd.Series) -> str:
    reasons: list[str] = []
    if int(row.get("flag_alerta_calidad", 0)) == 1:
        quality_flags = [
            flag
            for flag in [
                "flag_censo_cero",
                "flag_votos_superan_censo",
                "flag_abstenciones_negativas",
                "flag_inconsistencia_censo",
                "flag_inconsistencia_votos",
                "flag_inconsistencia_participacion",
            ]
            if int(row.get(flag, 0)) == 1
        ]
        reasons.append("calidad: " + ", ".join(quality_flags))
    if float(row.get("mad_score_max", 0)) >= 3.5:
        reasons.append(f"MAD alto en {row.get('mad_feature_principal')}")
    if float(row.get("local_deviation_score_max", 0)) >= 3.5:
        reasons.append(f"desviacion local alta en {row.get('local_feature_principal')}")
    if int(row.get("iforest_prediccion", 1)) == -1:
        reasons.append("Isolation Forest")
    return "; ".join(reasons) if reasons else "score combinado alto"


def markdown_table(headers: Iterable[str], rows: Iterable[Iterable[object]]) -> str:
    headers = list(headers)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def write_report(scored: pd.DataFrame, feature_cols: list[str]) -> None:
    anomalies = scored[scored["anomalia_detectada"]].copy()
    top_rows = (
        scored.sort_values("score_anomalia_0_100", ascending=False)
        .head(25)[
            [
                "score_anomalia_0_100",
                "codigo_departamento",
                "departamento",
                "codigo_municipio",
                "municipio",
                "codigo_puesto",
                "puesto",
                "participacion_pct",
                "voto_total",
                "total_censo",
                "razones_anomalia",
            ]
        ]
        .copy()
    )
    top_rows["score_anomalia_0_100"] = top_rows["score_anomalia_0_100"].round(2)
    top_rows["participacion_pct"] = top_rows["participacion_pct"].round(4)

    feature_rows = []
    for column in ["mad_feature_principal", "local_feature_principal"]:
        counts = scored[column].value_counts().head(10)
        for feature, count in counts.items():
            feature_rows.append((column, feature, int(count)))

    report = [
        "# Reporte de entrenamiento de deteccion de anomalias",
        "",
        "## Alcance",
        "",
        "Se entreno un modelo no supervisado a nivel de puesto de votacion usando participacion y resultados agregados de primera vuelta.",
        "El score final combina tres enfoques: desviacion robusta global con MAD, desviacion local frente a pares del mismo municipio/departamento e Isolation Forest.",
        "",
        "## Configuracion",
        "",
        markdown_table(
            ["parametro", "valor"],
            [
                ("filas entrenadas y puntuadas", len(scored)),
                ("features del modelo", len(feature_cols)),
                ("contamination Isolation Forest", CONTAMINATION),
                ("random_state", RANDOM_STATE),
                ("grupo local minimo", LOCAL_MIN_GROUP_SIZE),
                ("anomalias detectadas", len(anomalies)),
            ],
        ),
        "",
        "## Resultados",
        "",
        f"- Puestos marcados como anomalia: {len(anomalies)} de {len(scored)} ({len(anomalies) / len(scored):.2%}).",
        f"- Score minimo en anomalias: {anomalies['score_anomalia_0_100'].min():.2f}.",
        f"- Score maximo total: {scored['score_anomalia_0_100'].max():.2f}.",
        f"- Alertas de calidad heredadas de limpieza: {int(scored['flag_alerta_calidad'].sum())}.",
        f"- Alertas estadisticas MAD/local en percentil superior {CONTAMINATION:.0%}: {int(scored['alerta_estadistica'].sum())}.",
        f"- Anomalias directas Isolation Forest: {int(scored['alerta_iforest'].sum())}.",
        "",
        "## Top 25 puestos por score combinado",
        "",
        markdown_table(top_rows.columns, top_rows.to_numpy()),
        "",
        "## Features mas frecuentes como desviacion principal",
        "",
        markdown_table(["metodo", "feature", "conteo"], feature_rows),
        "",
        "## Interpretacion",
        "",
        "El archivo `anomalias_puestos.csv` contiene el score 0-100, las banderas por metodo y una columna `razones_anomalia` para priorizar revision humana.",
        "Como no hay etiquetas de fraude confirmadas, este entrenamiento debe leerse como deteccion de casos atipicos, no como prueba concluyente de irregularidad.",
        "",
    ]

    (MODEL_DATA_DIR / "reporte_entrenamiento_anomalias.md").write_text(
        "\n".join(report), encoding="utf-8-sig"
    )


def main() -> None:
    MODEL_DATA_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    participacion = pd.read_csv(PARTICIPACION_FILE, dtype=str, encoding="utf-8-sig")
    resultados = pd.read_csv(RESULTADOS_FILE, dtype=str, encoding="utf-8-sig")

    df = build_feature_table(participacion, resultados)
    share_features = [column for column in df.columns if column.startswith("share_")]
    feature_cols = BASE_FEATURES + sorted(
        column for column in share_features if column not in BASE_FEATURES
    )
    feature_cols += [
        "flag_censo_cero",
        "flag_votos_superan_censo",
        "flag_abstenciones_negativas",
        "flag_alerta_calidad",
    ]
    feature_cols = [column for column in dict.fromkeys(feature_cols) if column in df.columns]

    for column in feature_cols:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0)

    df, _ = add_global_mad_scores(df, feature_cols)
    df = add_local_deviation_scores(df, feature_cols)

    pipeline, iforest_predictions, iforest_score = train_isolation_forest(df, feature_cols)
    df["iforest_prediccion"] = iforest_predictions
    df["iforest_score_raw"] = iforest_score
    df["iforest_score_pct"] = percentile_rank(df["iforest_score_raw"])
    df["mad_score_pct"] = percentile_rank(df["mad_score"])
    df["local_deviation_score_pct"] = percentile_rank(df["local_deviation_score"])

    df["score_anomalia_0_100"] = (
        0.30 * df["mad_score_pct"]
        + 0.30 * df["local_deviation_score_pct"]
        + 0.40 * df["iforest_score_pct"]
    ).round(4)
    threshold = float(df["score_anomalia_0_100"].quantile(1 - CONTAMINATION))
    statistical_threshold = 100 * (1 - CONTAMINATION)
    df["alerta_mad"] = df["mad_score_pct"].ge(statistical_threshold)
    df["alerta_local"] = df["local_deviation_score_pct"].ge(statistical_threshold)
    df["alerta_estadistica"] = df["alerta_mad"] | df["alerta_local"]
    df["alerta_iforest"] = df["iforest_prediccion"].eq(-1)
    df["anomalia_detectada"] = (
        df["score_anomalia_0_100"].ge(threshold) | df["flag_alerta_calidad"].eq(1)
    )
    df["umbral_score_anomalia"] = threshold
    df["razones_anomalia"] = df.apply(build_reason, axis=1)

    output_cols = [
        "anomalia_detectada",
        "score_anomalia_0_100",
        "umbral_score_anomalia",
        "alerta_estadistica",
        "alerta_mad",
        "alerta_local",
        "alerta_iforest",
        "iforest_prediccion",
        "mad_score",
        "mad_score_max",
        "local_deviation_score",
        "local_deviation_score_max",
        "iforest_score_raw",
        "mad_feature_principal",
        "local_feature_principal",
        "grupo_local_usado",
        "tamano_grupo_local",
        "razones_anomalia",
        "codigo_departamento",
        "departamento",
        "codigo_municipio",
        "municipio",
        "codigo_puesto",
        "puesto",
        "total_censo",
        "voto_total",
        "participacion_pct",
        "voto_blanco_pct",
        "voto_nulo_pct",
        "voto_no_marcado_pct",
        "top_share",
        "second_share",
        "margen_top2",
        "hhi_resultados",
        "total_votos_resultados",
        "diferencia_resultados_participacion",
        "flag_alerta_calidad",
        "flag_censo_cero",
        "flag_votos_superan_censo",
        "flag_abstenciones_negativas",
    ]
    output_cols += [column for column in feature_cols if column not in output_cols]
    df[output_cols].sort_values("score_anomalia_0_100", ascending=False).to_csv(
        MODEL_DATA_DIR / "anomalias_puestos.csv", index=False, encoding="utf-8-sig"
    )
    df[feature_cols].to_csv(
        MODEL_DATA_DIR / "features_entrenamiento_puestos.csv", index=False, encoding="utf-8-sig"
    )

    model_payload = {
        "pipeline": pipeline,
        "feature_cols": feature_cols,
        "score_threshold": threshold,
        "contamination": CONTAMINATION,
        "random_state": RANDOM_STATE,
        "training_rows": len(df),
    }
    joblib.dump(model_payload, MODEL_DIR / "modelo_anomalias_isolation_forest.joblib")

    write_report(df, feature_cols)

    print("Entrenamiento completado.")
    print(f"Modelo: {MODEL_DIR / 'modelo_anomalias_isolation_forest.joblib'}")
    print(f"Resultados: {MODEL_DATA_DIR / 'anomalias_puestos.csv'}")
    print(f"Umbral score: {threshold:.4f}")
    print(f"Anomalias detectadas: {int(df['anomalia_detectada'].sum())} / {len(df)}")


if __name__ == "__main__":
    main()
