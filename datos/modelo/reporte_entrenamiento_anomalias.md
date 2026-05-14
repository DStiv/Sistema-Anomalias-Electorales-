# Reporte de entrenamiento de deteccion de anomalias

## Alcance

Se entreno un modelo no supervisado a nivel de puesto de votacion usando participacion y resultados agregados de primera vuelta.
El score final combina tres enfoques: desviacion robusta global con MAD, desviacion local frente a pares del mismo municipio/departamento e Isolation Forest.

## Configuracion

| parametro | valor |
| --- | --- |
| filas entrenadas y puntuadas | 12513 |
| features del modelo | 32 |
| contamination Isolation Forest | 0.02 |
| random_state | 42 |
| grupo local minimo | 10 |
| anomalias detectadas | 258 |

## Resultados

- Puestos marcados como anomalia: 258 de 12513 (2.06%).
- Score minimo en anomalias: 87.93.
- Score maximo total: 99.98.
- Alertas de calidad heredadas de limpieza: 23.
- Alertas estadisticas MAD/local en percentil superior 2%: 437.
- Anomalias directas Isolation Forest: 251.

## Top 25 puestos por score combinado

| score_anomalia_0_100 | codigo_departamento | departamento | codigo_municipio | municipio | codigo_puesto | puesto | participacion_pct | voto_total | total_censo | razones_anomalia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 99.98 | 01 | ANTIOQUIA | 1283 | URRAO | 01283009915 | NENDO | 0.087 | 18 | 207 | MAD alto en share_votos_no_marcados; desviacion local alta en share_votos_no_marcados; Isolation Forest |
| 99.96 | 17 | CHOCO | 17001 | QUIBDO | 17001249930 | SAN PEDRO CLAVER (MOJAUDO) | 0.2581 | 32 | 124 | MAD alto en share_votos_no_marcados; desviacion local alta en voto_no_marcado_pct; Isolation Forest |
| 99.85 | 01 | ANTIOQUIA | 1127 | FRONTINO | 01127009955 | PANTANOS | 0.2295 | 14 | 61 | MAD alto en share_votos_no_marcados; desviacion local alta en voto_no_marcado_pct; Isolation Forest |
| 99.82 | 23 | NARIÑO | 23041 | EL CHARCO | 23041009960 | PAMBILERO | 0.0682 | 26 | 381 | MAD alto en share_votos_no_marcados; desviacion local alta en voto_nulo_pct; Isolation Forest |
| 99.81 | 07 | BOYACA | 7073 | CHITA | 07073009904 | EL EMPALME | 3.5 | 7 | 2 | calidad: flag_votos_superan_censo, flag_abstenciones_negativas; MAD alto en share_enrique_gomez_martinez; desviacion local alta en share_enrique_gomez_martinez; Isolation Forest |
| 99.81 | 52 | META | 52060 | SAN MARTIN DE LOS LLANOS | 52060009903 | BRISAS DEL MANACACIAS | 0.3846 | 10 | 26 | MAD alto en votos_candidatos_pct; desviacion local alta en voto_blanco_pct; Isolation Forest |
| 99.7 | 52 | META | 52049 | PUERTO RICO | 52049009930 | LINDOSA | 0.3714 | 26 | 70 | MAD alto en share_votos_no_marcados; desviacion local alta en share_votos_no_marcados; Isolation Forest |
| 99.69 | 09 | CALDAS | 9004 | AGUADAS | 09004009801 | CARCEL | 0.475 | 19 | 40 | MAD alto en share_votos_no_marcados; desviacion local alta en share_ingrid_betancourt; Isolation Forest |
| 99.66 | 88 |  CONSULADOS | 88690 | REPUBLICA SOCIALISTA DEVIETNAM | 88690000502 | HANOI CONSULADO | 0.0364 | 2 | 55 | MAD alto en share_votos_en_blanco; desviacion local alta en share_votos_en_blanco; Isolation Forest |
| 99.61 | 11 | CAUCA | 11082 | SILVIA | 11082009801 | CARCEL | 0.425 | 17 | 40 | MAD alto en share_votos_no_marcados; desviacion local alta en ratio_censo_mujeres; Isolation Forest |
| 99.6 | 01 | ANTIOQUIA | 1031 | ANTIOQUIA | 01031009907 | LAS AZULES | 0.2458 | 58 | 236 | MAD alto en share_votos_no_marcados; desviacion local alta en share_ingrid_betancourt; Isolation Forest |
| 99.5 | 07 | BOYACA | 7073 | CHITA | 07073009903 | EL ARENAL   | 0.0 | 0 | 0 | calidad: flag_censo_cero; MAD alto en votos_candidatos_pct; desviacion local alta en votos_candidatos_pct; Isolation Forest |
| 99.47 | 40 | ARAUCA | 40015 | CRAVO NORTE | 40015009901 | VEREDA EL COROZO   | 0.0 | 0 | 0 | calidad: flag_censo_cero; MAD alto en votos_candidatos_pct; desviacion local alta en votos_candidatos_pct; Isolation Forest |
| 99.47 | 17 | CHOCO | 17001 | QUIBDO | 17001339975 | WINANDO | 0.3465 | 44 | 127 | MAD alto en share_votos_no_marcados; desviacion local alta en voto_no_marcado_pct; Isolation Forest |
| 99.46 | 48 | LA GUAJIRA | 48010 | MAICAO | 48010089922 | IPAPURE | 0.0471 | 60 | 1275 | MAD alto en share_votos_no_marcados; desviacion local alta en voto_no_marcado_pct; Isolation Forest |
| 99.46 | 21 | MAGDALENA | 21058 | REMOLINO | 21058009930 | SAN JOSE DE LAS CASITAS | 0.2191 | 71 | 324 | MAD alto en share_votos_no_marcados; desviacion local alta en share_votos_no_marcados; Isolation Forest |
| 99.46 | 88 |  CONSULADOS | 88655 | PANAMA | 88655001202 | JAQUÉ CONSULADO | 0.0645 | 10 | 155 | MAD alto en share_enrique_gomez_martinez; desviacion local alta en share_john_milton_rodriguez; Isolation Forest |
| 99.44 | 01 | ANTIOQUIA | 1117 | EL BAGRE | 01117009801 | CARCEL MUNICIPAL | 0.0 | 0 | 1 | MAD alto en votos_candidatos_pct; desviacion local alta en votos_candidatos_pct; Isolation Forest |
| 99.44 | 23 | NARIÑO | 23112 | ROBERTO PAYAN (SAN JOSE) | 23112009905 | PEÑON (GERARDO MARTINEZ) | 0.25 | 39 | 156 | MAD alto en share_votos_no_marcados; desviacion local alta en share_sergio_fajardo; Isolation Forest |
| 99.41 | 01 | ANTIOQUIA | 1259 | SEGOVIA | 01259009801 | CARCEL | 0.5455 | 6 | 11 | MAD alto en share_votos_en_blanco; desviacion local alta en share_votos_en_blanco; Isolation Forest |
| 99.39 | 15 | CUNDINAMARCA | 15076 | FACATATIVA | 15076009801 | CTRO RECLUSION POLICIA NAL | 1.8 | 9 | 5 | calidad: flag_votos_superan_censo, flag_abstenciones_negativas; MAD alto en share_votos_en_blanco; desviacion local alta en share_votos_en_blanco; Isolation Forest |
| 99.37 | 01 | ANTIOQUIA | 1073 | CAMPAMENTO | 01073009910 | LA CHIQUITA | 0.4045 | 125 | 309 | MAD alto en share_votos_no_marcados; desviacion local alta en share_ingrid_betancourt; Isolation Forest |
| 99.22 | 05 | BOLIVAR | 5118 | TURBACO | 05118009801 | CARCEL DE TURBACO | 1.4286 | 10 | 7 | calidad: flag_votos_superan_censo, flag_abstenciones_negativas; MAD alto en share_enrique_gomez_martinez; desviacion local alta en share_enrique_gomez_martinez; Isolation Forest |
| 99.19 | 19 | HUILA | 19049 | LA PLATA | 19049009801 | CARCEL | 0.6346 | 33 | 52 | MAD alto en share_votos_no_marcados; desviacion local alta en voto_no_marcado_pct; Isolation Forest |
| 99.18 | 01 | ANTIOQUIA | 1223 | SAN ANDRES | 01223009908 | SAN MIGUEL | 0.2159 | 49 | 227 | MAD alto en share_votos_no_marcados; desviacion local alta en share_luis_perez; Isolation Forest |

## Features mas frecuentes como desviacion principal

| metodo | feature | conteo |
| --- | --- | --- |
| mad_feature_principal | share_votos_no_marcados | 3729 |
| mad_feature_principal | share_rodolfo_hernandez | 1547 |
| mad_feature_principal | share_sergio_fajardo | 1195 |
| mad_feature_principal | hhi_resultados | 919 |
| mad_feature_principal | ratio_censo_hombres | 820 |
| mad_feature_principal | share_enrique_gomez_martinez | 787 |
| mad_feature_principal | share_federico_gutierrez | 767 |
| mad_feature_principal | share_john_milton_rodriguez | 681 |
| mad_feature_principal | voto_nulo_pct | 461 |
| mad_feature_principal | abstencion_pct | 436 |
| local_feature_principal | share_enrique_gomez_martinez | 807 |
| local_feature_principal | voto_no_marcado_pct | 759 |
| local_feature_principal | share_john_milton_rodriguez | 745 |
| local_feature_principal | hhi_resultados | 745 |
| local_feature_principal | share_federico_gutierrez | 726 |
| local_feature_principal | share_sergio_fajardo | 716 |
| local_feature_principal | ratio_censo_mujeres | 687 |
| local_feature_principal | share_votos_no_marcados | 675 |
| local_feature_principal | share_rodolfo_hernandez | 517 |
| local_feature_principal | ratio_censo_hombres | 494 |

## Interpretacion

El archivo `anomalias_puestos.csv` contiene el score 0-100, las banderas por metodo y una columna `razones_anomalia` para priorizar revision humana.
Como no hay etiquetas de fraude confirmadas, este entrenamiento debe leerse como deteccion de casos atipicos, no como prueba concluyente de irregularidad.
