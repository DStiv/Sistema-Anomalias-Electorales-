# Reporte de calidad y limpieza de datos

## Alcance

Se limpiaron los cuatro CSV originales de `datos` y se escribieron salidas UTF-8 en `datos/limpios`.
La limpieza normaliza nombres de columnas a `snake_case`, recorta espacios, colapsa espacios repetidos, convierte votos y censos a enteros, clasifica votos especiales y agrega banderas de calidad.

## Archivos generados

| archivo | filas | columnas |
| --- | --- | --- |
| participacion_limpia.csv | 12513 | 29 |
| resultados_limpios.csv | 106710 | 17 |
| resultados_primera_vuelta_limpios.csv | 727510 | 22 |
| resultados_segunda_vuelta_limpios.csv | 398386 | 22 |
| participacion_alertas_calidad.csv | 23 | 29 |

## Hallazgos principales

- `Participacion.csv` tenia 8 filas con comas no escapadas dentro del nombre del puesto; fueron reparadas preservando el texto del puesto.
- Los archivos `ResutadosVotacionesPre2022_Pri.csv` y `ResutadosVotacionesPre2022_Sec.csv` estaban en `cp1252`; las salidas quedaron en UTF-8.
- No se encontraron filas duplicadas exactas despues de normalizar espacios.
- No se encontraron campos vacios ni valores no numericos en las columnas de votos/censos revisadas.
- La aritmetica de participacion cuadra: censo mujeres + hombres, componentes de voto y abstencion contra censo no presentan inconsistencias.
- Hay 21 puestos donde `voto_total` supera `total_censo`; se conservaron y se marcaron porque son relevantes para deteccion de anomalias.
- Hay 2 puestos con censo cero y votos cero.

## Metricas por archivo

| dataset | filas entrada | filas salida | duplicados eliminados | observacion |
| --- | --- | --- | --- | --- |
| Participacion | 12513 | 12513 | 0 | 8 filas reparadas por delimitador |
| Resultados | 106710 | 106710 | 0 | 582 filas con votos cero |
| Primera vuelta mesa | 727510 | 727510 | 0 | 103364 mesas unicas |
| Segunda vuelta mesa | 398386 | 398386 | 0 | 103364 mesas unicas |

## Cruces de consistencia

- Puestos en participacion: 12513
- Puestos en resultados agregados: 13261
- Puestos comunes: 12511
- En puestos comunes, votos agregados en resultados = 21,279,308 y voto_total en participacion = 21,279,308.
- Resultados tiene 750 puestos adicionales, todos en `CONSULADOS`, con 162,992 votos.
- Participacion tiene 2 puestos sin resultado agregado; ambos tienen censo cero y votos cero.

## Totales por candidato o tipo de voto

| dataset | candidato/tipo | votos |
| --- | --- | --- |
| Resultados agregados | GUSTAVO PETRO | 8542020 |
| Resultados agregados | RODOLFO HERNÁNDEZ | 5965531 |
| Resultados agregados | FEDERICO GUTIÉRREZ | 5069526 |
| Resultados agregados | SERGIO FAJARDO | 885291 |
| Resultados agregados | VOTOS EN BLANCO | 365777 |
| Resultados agregados | JOHN MILTON RODRÍGUEZ | 271386 |
| Resultados agregados | VOTOS NULOS | 241826 |
| Resultados agregados | ENRIQUE GÓMEZ MARTÍNEZ | 48643 |
| Resultados agregados | VOTOS NO MARCADOS | 26632 |
| Resultados agregados | INGRID BETANCOURT | 14161 |
| Resultados agregados | LUIS PÉREZ | 11507 |
| Primera vuelta mesa | GUSTAVO PETRO | 8542020 |
| Primera vuelta mesa | RODOLFO HERNÁNDEZ | 5965531 |
| Primera vuelta mesa | FEDERICO GUTIÉRREZ | 5069526 |
| Primera vuelta mesa | SERGIO FAJARDO | 885291 |
| Primera vuelta mesa | VOTOS EN BLANCO | 365777 |
| Primera vuelta mesa | JOHN MILTON RODRÍGUEZ | 271386 |
| Primera vuelta mesa | VOTOS NULOS | 241826 |
| Primera vuelta mesa | ENRIQUE GÓMEZ MARTÍNEZ | 48643 |
| Primera vuelta mesa | VOTOS NO MARCADOS | 26632 |
| Primera vuelta mesa | INGRID BETANCOURT | 14161 |
| Primera vuelta mesa | LUIS PÉREZ | 11507 |
| Segunda vuelta mesa | GUSTAVO PETRO | 11292758 |
| Segunda vuelta mesa | RODOLFO HERNÁNDEZ | 10604656 |
| Segunda vuelta mesa | VOTOS EN BLANCO | 500069 |
| Segunda vuelta mesa | VOTOS NULOS | 270090 |
| Segunda vuelta mesa | VOTOS NO MARCADOS | 21461 |

## Recomendacion para modelado

Usar los CSV limpios como fuente base. Para deteccion de anomalias, no eliminar las filas marcadas en `participacion_alertas_calidad.csv`; esas banderas pueden entrar como variables o como casos a revisar manualmente.
