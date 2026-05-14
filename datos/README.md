# Datos del proyecto

Los archivos CSV originales no se incluyen en el repositorio porque algunos superan el límite recomendado de GitHub, incluido un archivo mayor a 100 MB.

Para reproducir el proyecto, coloque los siguientes archivos en esta carpeta:

- `Participacion.csv`
- `Resultados.csv`
- `ResutadosVotacionesPre2022_Pri.csv`
- `ResutadosVotacionesPre2022_Sec.csv`

Después ejecute, desde la raíz del proyecto:

```powershell
python scripts\limpiar_datos.py
python scripts\entrenar_anomalias.py
python scripts\preparar_explicador.py
```

Los CSV limpios, tablas de entrenamiento y tablas de anomalías se regeneran localmente en `datos/limpios` y `datos/modelo`.
