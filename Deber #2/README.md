# Detección de Fraude en Transacciones Bancarias de trajetas de creditos con Datos Sintéticos Sparkov

## Descripción del Proyecto

Este proyecto capstone tiene como objetivo analizar y comparar diferentes modelos de detección de fraude en transacciones bancarias utilizando datos sintéticos generados con [Sparkov]. Se exploran técnicas de balanceo de clases y se evalúa el desempeño de modelos como Random Forest, XGBoost, LightGBM y ensambladores, aplicando métodos como SMOTE, submuestreo y TomekLinks. El análisis incluye un pipeline completo de EDA, ingeniería de características, modelado y evaluación, orientado a escenarios realistas de fraude financiero. Se busca aportar evidencia y mejores prácticas para la detección de fraude en ambientes bancarios, considerando el fuerte desbalance de clases y la importancia de minimizar falsos negativos.

**Sobre el dataset:**
El dataset utilizado es una simulación de transacciones de tarjetas de crédito (legítimas y fraudulentas) generadas entre el 1 de enero de 2023 al 31 de diciembre de 2023. Fue generado con la herramienta Sparkov Data Generation, que utiliza perfiles predefinidos de clientes y comercios, y la librería "faker" para simular comportamientos realistas según parámetros de cada perfil (frecuencia, montos, categorías, etc). Los archivos de cada perfil se combinaron para obtener un conjunto de datos más representativo y realista.

**Sobre el simulador Sparkov:**
Sparkov permite definir distintos perfiles de personas y simular transacciones con propiedades estadísticas específicas (número de transacciones, distribución por días, montos, etc). El simulador fue realizado por el desarrollador Brandon Harris, y se utilizó para generar los datos de este proyecto. Se generaron transacciones para todos los perfiles y luego se unificaron para crear el dataset final.

**Referencias:**
- Generador Sparkov: [https://github.com/namebrandon/Sparkov_Data_Generation/tree/master](https://github.com/namebrandon/Sparkov_Data_Generation/tree/master)
- Kaggle: [https://www.kaggle.com/datasets/kartik2112/fraud-detection/data](https://www.kaggle.com/datasets/kartik2112/fraud-detection/data)

## Estructura del Proyecto

```
Deber #1/
│
├── data/
│   ├── generated/                     # 61 archivos CSV generados
│   └── Sparkov_Data_Generation/       # Código y recursos del generador Sparkov
├── mlartifacts/                       # Artefactos registrados por MLflow
├── reports/                           # Gráficos de resultados (archivos PNG)
├── 1_FraudDetection.ipynb             # Notebook de análisis y modelado
├── mlflow.db                          # Base de datos local de MLflow
├── requirements.txt                  # Rangos de dependencias del proyecto
├── requirements-lock.txt             # Versiones fijadas para reproducibilidad
├── .gitignore
└── README.md
```

## Requisitos

- Python 3.11 o 3.12 recomendado.
- Instala las dependencias de los notebooks desde la carpeta del proyecto:
  ```powershell
  python -m pip install -r requirements.txt
  ```
- Usa JupyterLab o VS Code con el kernel del entorno instalado.
- La celda `%load_ext cuml.accel` requiere RAPIDS y una GPU compatible.
  Sin RAPIDS, omite esa celda para ejecutar el análisis en CPU.

## Generación de Datos con Sparkov

1. Clona el repositorio de Sparkov o navega a la carpeta `data/generated/Sparkov_Data_Generation`.
2. Desde la carpeta de Sparkov, instala sus requisitos en un entorno separado:
	 ```bash
	 pip install -r requirements.txt
	 ```
	 Su archivo fija una versión antigua de NumPy, incompatible con Python 3.12;
	 no lo instales sobre el entorno de los notebooks sin revisar compatibilidad.
3. Ejecuta la generación de datos (ejemplo):
	 ```bash
	 python datagen.py -n 200 -o output/ 01-01-2024 12-31-2024 -seed 42
	 ```
	 - Cambia `-n` por el número de clientes a simular.
	 - Ajusta fechas y carpeta de salida según necesidad.
	 - Coloca el seed para poder replicar los resultados
4. Los archivos generados estarán en `output/`.

## Ejecución del Análisis

1. Clona este repositorio y navega a la carpeta del proyecto.
2. (Opcional) Conéctate al contenedor de la universidad vía VPN (ver instrucciones abajo).
3. Abre el notebook `1_FraudDetection.ipynb` en Jupyter o VS Code.
4. Ejecuta las celdas para reproducir el análisis, visualizaciones y comparativas de modelos.

## Notas y Comandos Útiles

- Pipeline reproducible
```bash
cd "C:\Users\gabyz\Downloads\AI-MLOPS-Model-Pipeline\Deber #1"
mlflow server --backend-store-uri sqlite:///mlflow.db --artifacts-destination .\mlartifacts --host 127.0.0.1 --port 5000```

- Se recomienda monitorear recursos al ejecutar procesos pesados. Comandos útiles:
	- Ver uso de recursos del contenedor:
		```bash
		docker stats
		docker stats <nombre_contenedor>
		```
	- Ver capacidad del contenedor:
		```bash
		docker inspect --format '{{.Name}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}}' <container_id>
		```
	- Reiniciar contenedor:
		```bash
		docker restart <container_id>
		```
	- Ver recursos del host (Linux):
		```bash
		echo "=== RECURSOS DEL HOST ===" && echo "CPUs: $(nproc)" && echo "Memoria Total: $(grep MemTotal /proc/meminfo | awk '{print $2/1024/1024 " GB"}')" && echo "Memoria Disponible: $(grep MemAvailable /proc/meminfo | awk '{print $2/1024/1024 " GB"}')" && echo "Uso de Memoria: $(free -m | awk 'NR==2{printf \"%.2f%%\", $3*100/$2 }')" && echo "Load Average: $(uptime | awk -F'load average:' '{print $2}')"
		```