# Análisis de anomalías electorales - Presidenciales Colombia 2022

Este proyecto analiza datos de las elecciones presidenciales de Colombia 2022 para identificar puestos de votación con comportamientos estadísticamente inusuales.

El objetivo no es afirmar fraude. El objetivo es priorizar casos que merecen revisión humana usando limpieza de datos, métodos estadísticos robustos y un modelo de detección de anomalías.

## Qué hace el proyecto

- Limpia y normaliza los archivos electorales originales.
- Repara problemas de estructura en CSV, codificación y nombres de columnas.
- Genera variables interpretables por puesto de votación.
- Entrena un modelo no supervisado con:
  - MAD, desviación absoluta mediana.
  - Desviación local frente a puestos comparables.
  - Isolation Forest.
- Produce una lista priorizada de puestos inusuales.
- Construye una interfaz web sencilla en español para explicar los hallazgos en lenguaje claro.

## Hallazgo principal

El modelo revisó `12.513` puestos de votación y marcó `258` como inusuales, aproximadamente `2,06%` del total.

Estos puestos se comportan distinto frente a patrones esperados, pero el resultado no prueba fraude por sí solo.

## Estructura del proyecto

```text
.
├── datos/
│   ├── README.md
│   ├── limpios/                  # Salidas regeneradas localmente
│   └── modelo/                   # Tablas de anomalías regeneradas localmente
├── frontend/
│   ├── index.html                # Interfaz web en español
│   ├── styles.css
│   ├── app.js
│   └── data/
│       └── explainer_data.json   # Contexto compacto para el explicador
├── modelos/
│   └── modelo_anomalias_isolation_forest.joblib
├── scripts/
│   ├── limpiar_datos.py
│   ├── entrenar_anomalias.py
│   ├── preparar_explicador.py
│   └── preparar_dashboard.py     # Versión previa más técnica
├── requirements.txt
└── README.md
```

## Datos

Los CSV originales no se suben al repositorio porque algunos archivos son grandes y uno supera los 100 MB. Para reproducir el análisis, coloque estos archivos en `datos/`:

- `Participacion.csv`
- `Resultados.csv`
- `ResutadosVotacionesPre2022_Pri.csv`
- `ResutadosVotacionesPre2022_Sec.csv`

Consulte [datos/README.md](datos/README.md) para más detalles.

## Instalación

Requiere Python 3.12 o compatible.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Reproducir el pipeline

Desde la raíz del proyecto:

```powershell
python scripts\limpiar_datos.py
python scripts\entrenar_anomalias.py
python scripts\preparar_explicador.py
```

Esto genera:

- Datos limpios en `datos/limpios/`.
- Resultados del modelo en `datos/modelo/`.
- Modelo entrenado en `modelos/`.
- Contexto del explicador en `frontend/data/explainer_data.json`.

## Ejecutar la interfaz

La interfaz es estática. Puede servirse con Python:

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

Abra:

```text
http://127.0.0.1:8765/frontend/index.html
```

## Metodología

### 1. Limpieza de datos

El script `scripts/limpiar_datos.py`:

- Normaliza codificación a UTF-8.
- Repara filas con delimitadores dañados.
- Convierte votos y censos a columnas numéricas.
- Normaliza nombres de columnas a `snake_case`.
- Agrega indicadores como participación, abstención, votos en blanco, votos nulos y votos no marcados.
- Marca alertas de calidad como votos que superan el censo o censo cero.

### 2. Entrenamiento

El script `scripts/entrenar_anomalias.py` entrena y puntúa los puestos de votación usando tres señales:

- `MAD`: detecta valores lejos de la mediana nacional usando una medida robusta.
- `Desviación local`: compara cada puesto con puestos del mismo municipio o departamento.
- `Isolation Forest`: detecta casos atípicos multivariables.

El puntaje final combina:

- 30% MAD.
- 30% desviación local.
- 40% Isolation Forest.

### 3. Explicación en lenguaje claro

El script `scripts/preparar_explicador.py` genera un contexto compacto para la interfaz:

- Conclusión principal.
- Pasos del análisis.
- Métodos explicados en español.
- Preguntas sugeridas.
- Casos principales para revisión.
- Contexto tipo LLM para responder preguntas del usuario.

## Interfaz

La interfaz en `frontend/` está enfocada en claridad:

- Resume el hallazgo principal.
- Explica cómo se llegó a la conclusión.
- Aclara que una anomalía estadística no prueba fraude.
- Muestra los principales casos a revisar.
- Incluye un asistente simple que responde preguntas frecuentes en español.

## Archivos grandes e integración con GitHub

`.gitignore` excluye los CSV originales y las tablas generadas grandes para evitar problemas con GitHub.

Si se desea versionar los datos completos, se recomienda usar Git LFS o un almacenamiento externo y documentar el enlace en `datos/README.md`.

## Limitaciones

- El modelo es no supervisado: no usa etiquetas confirmadas de fraude.
- El resultado identifica casos atípicos, no culpabilidad ni intención.
- La revisión humana y el contraste con fuentes oficiales siguen siendo necesarios.
- Los hallazgos dependen de la calidad y cobertura de los archivos originales.

## Estado actual

- Limpieza de datos completada.
- Modelo entrenado.
- Interfaz web simplificada en español.
- Proyecto preparado para repositorio GitHub sin incluir archivos CSV pesados.
