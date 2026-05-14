from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DATA = ROOT / "frontend" / "data"

ANOMALIES_FILE = ROOT / "datos" / "modelo" / "anomalias_puestos.csv"
MODEL_FILE = ROOT / "modelos" / "modelo_anomalias_isolation_forest.joblib"
CLEANING_REPORT = ROOT / "datos" / "limpios" / "reporte_calidad_datos.md"
TRAINING_REPORT = ROOT / "datos" / "modelo" / "reporte_entrenamiento_anomalias.md"


BOOL_COLUMNS = [
    "anomalia_detectada",
    "alerta_estadistica",
    "alerta_mad",
    "alerta_local",
    "alerta_iforest",
    "flag_alerta_calidad",
    "flag_censo_cero",
    "flag_votos_superan_censo",
    "flag_abstenciones_negativas",
]


def to_bool(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().isin({"true", "1", "yes"})


def clean_number(value: Any, digits: int = 4) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, bool):
        return bool(value)
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        rounded = round(value, digits)
        return int(rounded) if rounded.is_integer() else rounded
    return value


FEATURE_LABELS = {
    "share_votos_no_marcados": "proporción de votos no marcados",
    "share_votos_en_blanco": "proporción de votos en blanco",
    "share_votos_nulos": "proporción de votos nulos",
    "voto_no_marcado_pct": "porcentaje de votos no marcados",
    "voto_blanco_pct": "porcentaje de votos en blanco",
    "voto_nulo_pct": "porcentaje de votos nulos",
    "votos_candidatos_pct": "porcentaje de votos por candidatos",
    "abstencion_pct": "porcentaje de abstención",
    "participacion_pct": "porcentaje de participación",
    "ratio_censo_mujeres": "proporción de mujeres en el censo",
    "ratio_censo_hombres": "proporción de hombres en el censo",
    "hhi_resultados": "concentración de votos",
    "share_enrique_gomez_martinez": "proporción de votos por Enrique Gómez Martínez",
    "share_federico_gutierrez": "proporción de votos por Federico Gutiérrez",
    "share_gustavo_petro": "proporción de votos por Gustavo Petro",
    "share_ingrid_betancourt": "proporción de votos por Ingrid Betancourt",
    "share_john_milton_rodriguez": "proporción de votos por John Milton Rodríguez",
    "share_luis_perez": "proporción de votos por Luis Pérez",
    "share_rodolfo_hernandez": "proporción de votos por Rodolfo Hernández",
    "share_sergio_fajardo": "proporción de votos por Sergio Fajardo",
}


FLAG_LABELS = {
    "flag_votos_superan_censo": "votos que superan el censo",
    "flag_abstenciones_negativas": "abstenciones negativas",
    "flag_censo_cero": "censo cero",
    "flag_alerta_calidad": "alerta de calidad",
    "flag_inconsistencia_censo": "inconsistencia en el censo",
    "flag_inconsistencia_votos": "inconsistencia en los votos",
    "flag_inconsistencia_participacion": "inconsistencia en participación",
}


def feature_label(value: str) -> str:
    value = str(value)
    if value in FEATURE_LABELS:
        return FEATURE_LABELS[value]
    if value.startswith("share_"):
        return "proporción de votos por " + value.removeprefix("share_").replace("_", " ").title()
    return value.replace("_", " ")


def humanize_reason(reason: Any) -> str:
    text = str(reason)
    if text.startswith("calidad:"):
        before, _, after = text.partition(";")
        flags = [
            FLAG_LABELS.get(flag.strip(), flag.strip().replace("_", " "))
            for flag in before.replace("calidad:", "").split(",")
            if flag.strip()
        ]
        text = "Calidad de datos: " + ", ".join(flags) + (";" + after if after else "")
    text = text.replace("desviacion local", "desviación local")
    for raw, label in FEATURE_LABELS.items():
        text = text.replace(raw, label)
    return text


def read_scored() -> pd.DataFrame:
    df = pd.read_csv(ANOMALIES_FILE, encoding="utf-8-sig")
    for column in BOOL_COLUMNS:
        if column in df.columns:
            df[column] = to_bool(df[column])
    numeric_columns = [
        "score_anomalia_0_100",
        "umbral_score_anomalia",
        "participacion_pct",
        "voto_blanco_pct",
        "voto_nulo_pct",
        "voto_no_marcado_pct",
        "voto_total",
        "total_censo",
        "mad_score",
        "local_deviation_score",
        "iforest_score_raw",
    ]
    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


def pct(value: float) -> str:
    return f"{value * 100:.2f}%".replace(".", ",")


def fmt_int(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")


def fmt_decimal(value: float, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}".replace(".", ",")


def build_top_examples(anomalies: pd.DataFrame, limit: int = 8) -> list[dict[str, Any]]:
    examples = []
    columns = [
        "score_anomalia_0_100",
        "departamento",
        "municipio",
        "codigo_puesto",
        "puesto",
        "participacion_pct",
        "voto_total",
        "total_censo",
        "razones_anomalia",
    ]
    for row in anomalies.sort_values("score_anomalia_0_100", ascending=False).head(limit)[
        columns
    ].to_dict(orient="records"):
        row["score_anomalia_0_100"] = clean_number(row["score_anomalia_0_100"], 2)
        row["participacion_pct"] = clean_number(row["participacion_pct"], 4)
        row["voto_total"] = clean_number(row["voto_total"], 0)
        row["total_censo"] = clean_number(row["total_censo"], 0)
        row["razones_anomalia"] = humanize_reason(row["razones_anomalia"])
        row["human_summary"] = (
            f"{row['municipio']} - {row['puesto']} obtuvo "
            f"{fmt_decimal(row['score_anomalia_0_100'])}/100. Motivo principal: {row['razones_anomalia']}."
        )
        examples.append(row)
    return examples


def build_departments(scored: pd.DataFrame) -> dict[str, list[dict[str, Any]]]:
    grouped = (
        scored.groupby("departamento", dropna=False)
        .agg(
            total=("codigo_puesto", "count"),
            anomalies=("anomalia_detectada", "sum"),
            avg_score=("score_anomalia_0_100", "mean"),
            max_score=("score_anomalia_0_100", "max"),
        )
        .reset_index()
    )
    grouped["rate"] = grouped["anomalies"] / grouped["total"]
    by_count = grouped.sort_values(["anomalies", "rate"], ascending=False).head(8)
    by_rate = grouped[grouped["total"].ge(10)].sort_values(
        ["rate", "anomalies"], ascending=False
    ).head(8)

    def serialize(frame: pd.DataFrame) -> list[dict[str, Any]]:
        return [
            {
                "departamento": str(row.departamento).strip(),
                "total": int(row.total),
                "anomalies": int(row.anomalies),
                "rate": round(float(row.rate), 4),
                "avg_score": round(float(row.avg_score), 2),
                "max_score": round(float(row.max_score), 2),
            }
            for row in frame.itertuples(index=False)
        ]

    return {"by_count": serialize(by_count), "by_rate": serialize(by_rate)}


def build_signal_summary(scored: pd.DataFrame, anomalies: pd.DataFrame) -> dict[str, Any]:
    top_mad = (
        anomalies["mad_feature_principal"].value_counts().head(5).to_dict()
        if "mad_feature_principal" in anomalies.columns
        else {}
    )
    top_local = (
        anomalies["local_feature_principal"].value_counts().head(5).to_dict()
        if "local_feature_principal" in anomalies.columns
        else {}
    )
    return {
        "mad_alerts": int(scored["alerta_mad"].sum()),
        "local_alerts": int(scored["alerta_local"].sum()),
        "iforest_alerts": int(scored["alerta_iforest"].sum()),
        "quality_alerts": int(scored["flag_alerta_calidad"].sum()),
        "top_mad_features": [
            {"feature": feature_label(key), "count": int(value)} for key, value in top_mad.items()
        ],
        "top_local_features": [
            {"feature": feature_label(key), "count": int(value)} for key, value in top_local.items()
        ],
    }


def build_plain_language(payload: dict[str, Any]) -> dict[str, Any]:
    meta = payload["metadata"]
    anomaly_rate = pct(meta["anomalies"] / meta["training_rows"])
    return {
        "main_conclusion": (
            f"El modelo revisó {fmt_int(meta['training_rows'])} puestos de votación y marcó "
            f"{fmt_int(meta['anomalies'])} como inusuales ({anomaly_rate}). Son puestos que "
            "se comportan distinto frente a los patrones esperados; esto no prueba fraude."
        ),
        "how_we_arrived": [
            "Primero se limpiaron los archivos electorales originales: se normalizó la codificación, se repararon filas CSV dañadas, se revisaron duplicados y valores faltantes, y se marcaron registros de participación imposibles.",
            "Luego cada puesto de votación se convirtió en indicadores sencillos: participación, abstención, votos en blanco, votos nulos, votos no marcados, participación por candidato, tamaño del censo electoral, concentración del voto y alertas de calidad.",
            "Después se calcularon tres señales de anomalía: desviación robusta global con MAD, desviación local frente a puestos cercanos e Isolation Forest para detectar casos atípicos en varias variables al tiempo.",
            "Por último, esas señales se combinaron en un puntaje de 0 a 100. Los puestos por encima del umbral aprendido, junto con registros con alertas graves de calidad, quedaron priorizados para revisión humana.",
        ],
        "what_it_means": (
            "Un puntaje alto significa que el puesto merece revisión porque es estadísticamente inusual. "
            "Por sí solo no identifica intención, fraude ni responsabilidad legal."
        ),
        "review_priority": (
            "Conviene empezar por los registros donde coinciden los tres métodos, especialmente cuando la razón menciona "
            "alertas de calidad de la fuente, porcentajes inusuales de votos no marcados, en blanco o nulos, o votos que superan el censo."
        ),
    }


def build_questions(payload: dict[str, Any]) -> list[dict[str, str]]:
    meta = payload["metadata"]
    departments = payload["departments"]["by_count"][:3]
    department_text = ", ".join(
        f"{item['departamento']} ({item['anomalies']} puestos)" for item in departments
    )
    return [
        {
            "question": "¿Qué encontró el modelo?",
            "answer": payload["plain_language"]["main_conclusion"],
        },
        {
            "question": "¿Por qué el modelo marcó un puesto?",
            "answer": (
                "Un puesto fue marcado cuando su puntaje combinado de anomalía fue alto o cuando tenía una alerta grave "
                "de calidad de datos. El puntaje combina MAD, desviación local frente a puestos comparables e Isolation Forest."
            ),
        },
        {
            "question": "¿Esto prueba fraude?",
            "answer": payload["plain_language"]["what_it_means"],
        },
        {
            "question": "¿Por dónde debería empezar la revisión?",
            "answer": (
                f"Empiece por las anomalías con mayor puntaje y por departamentos con más puestos marcados, como {department_text}. "
                "La interfaz muestra en lenguaje sencillo la razón de cada caso priorizado."
            ),
        },
        {
            "question": "¿Qué tan estricto fue el modelo?",
            "answer": (
                f"Isolation Forest usó una configuración de contaminación del {meta['contamination']:.0%}. "
                f"El umbral final del puntaje fue {fmt_decimal(meta['score_threshold'])}/100."
            ),
        },
    ]


def build_llm_context(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "system_prompt": (
            "Eres un explicador cuidadoso de datos electorales para audiencia colombiana. Explica anomalías estadísticas en lenguaje claro. "
            "Nunca afirmes que se probó fraude. Distingue problemas de calidad de la fuente, casos atípicos estadísticos "
            "y conclusiones del modelo. Responde de forma breve usando únicamente los hechos del proyecto."
        ),
        "project_facts": payload["metadata"],
        "plain_language": payload["plain_language"],
        "methods": payload["methods"],
        "signals": payload["signals"],
        "top_examples": payload["top_examples"],
        "suggested_questions": payload["suggested_questions"],
    }


def main() -> None:
    FRONTEND_DATA.mkdir(parents=True, exist_ok=True)
    scored = read_scored()
    model = joblib.load(MODEL_FILE)
    anomalies = scored[scored["anomalia_detectada"]].copy()

    metadata = {
        "training_rows": int(model["training_rows"]),
        "feature_count": len(model["feature_cols"]),
        "score_threshold": round(float(model["score_threshold"]), 4),
        "contamination": float(model["contamination"]),
        "anomalies": int(scored["anomalia_detectada"].sum()),
        "anomaly_rate": round(float(scored["anomalia_detectada"].mean()), 4),
        "quality_alerts": int(scored["flag_alerta_calidad"].sum()),
        "statistical_alerts": int(scored["alerta_estadistica"].sum()),
        "iforest_alerts": int(scored["alerta_iforest"].sum()),
        "max_score": round(float(scored["score_anomalia_0_100"].max()), 2),
        "min_anomaly_score": round(float(anomalies["score_anomalia_0_100"].min()), 2),
    }
    methods = [
        {
            "name": "MAD",
            "plain": "Busca valores alejados de la mediana nacional usando una medida robusta, menos sensible a casos extremos.",
            "why": "Sirve para detectar participación, votos en blanco, votos nulos, votos no marcados o porcentajes por candidato inusualmente altos o bajos.",
        },
        {
            "name": "Desviación local",
            "plain": "Compara cada puesto de votación con puestos cercanos del mismo municipio o departamento.",
            "why": "Es útil porque el comportamiento electoral cambia por región; el contexto local hace más justa la comparación.",
        },
        {
            "name": "Isolation Forest",
            "plain": "Aprende combinaciones de variables que hacen que un puesto sea fácil de separar del resto.",
            "why": "Sirve para encontrar casos que quizá no son extremos en una sola variable, pero sí inusuales al mirar varias variables juntas.",
        },
    ]

    payload: dict[str, Any] = {
        "metadata": metadata,
        "methods": methods,
        "signals": build_signal_summary(scored, anomalies),
        "departments": build_departments(scored),
        "top_examples": build_top_examples(anomalies),
        "reports": {
            "cleaning": "datos/limpios/reporte_calidad_datos.md",
            "training": "datos/modelo/reporte_entrenamiento_anomalias.md",
            "anomalies": "datos/modelo/anomalias_puestos.csv",
        },
    }
    payload["plain_language"] = build_plain_language(payload)
    payload["suggested_questions"] = build_questions(payload)
    payload["llm_context"] = build_llm_context(payload)

    output = FRONTEND_DATA / "explainer_data.json"
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Datos del explicador escritos en: {output}")
    print(payload["plain_language"]["main_conclusion"])


if __name__ == "__main__":
    main()
