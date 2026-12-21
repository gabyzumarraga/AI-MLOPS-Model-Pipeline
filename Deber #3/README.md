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

### Resumen del conjunto analizado

El conjunto consolidado contiene **169.912 transacciones** a partir de 60 archivos CSV y una tabla de **200 registros de clientes** (`customers.csv`). En la revisión del notebook no se encontraron valores faltantes ni filas duplicadas en las tablas de transacciones y clientes. Las 17 variables numéricas de entrada del modelo son variables derivadas o codificadas; la API no recibe una transacción cruda.

Con `random_state=42` y estratificación por la variable objetivo, se separaron **118.938 filas para entrenamiento** y **50.974 para prueba** (70/30). La selección de modelos usa validación cruzada estratificada de cinco particiones sobre entrenamiento; no hay una partición independiente adicional de validación.

## Datos y prevención de fuga

### Prevención de fuga e integridad

Antes del modelado se excluyen identificadores directos o de alta cardinalidad, incluidos `ssn`, `cc_num`, `acct_num`, `trans_num` y los nombres propios. El split del notebook es estratificado por transacción, no agrupado por cliente o tarjeta: por ello, conserva la proporción de fraude, pero no garantiza que todas las transacciones de un mismo cliente queden en un único subconjunto. Si se requiere medir generalización a clientes nuevos, se debe evaluar adicionalmente con una partición agrupada por cliente.

La integridad de los 61 archivos de `data/generated` se verifica con SHA-256 en [generated_data_manifest.json](./exports/generated_data_manifest.json). Para cada archivo se calcula `hashlib.sha256(path.read_bytes()).hexdigest()` sobre sus bytes exactos y se registra el digest junto a su ruta relativa. El hash agregado se calcula ordenando las rutas y hasheando la secuencia UTF-8 `ruta_relativa + NUL + digest + salto de línea`. La verificación comprueba hashes individuales, cantidad de archivos y archivos faltantes, inesperados o modificados. El digest agregado actual es `e9515979bfe626b61f106f25387abe2164ea280c20db4f46cf46e94b52b5d7bb`.

El seguimiento del directorio también está declarado en [generated.dvc](./data/generated.dvc). DVC conserva su propio checksum MD5 de directorio; es distinto del manifiesto SHA-256 descrito arriba.

El transporte y la recuperación del conjunto se hacen con **Git LFS**, como mecanismo equivalente al remoto DVC. Por eso `.dvc/config` no contiene un remoto: `generated.dvc` conserva el descriptor/checksum, mientras que los objetos de los 61 CSV se almacenan en LFS mediante `.gitattributes`. Tras clonar el repositorio, desde su raíz restaura los objetos y luego usa el notebook para verificar los hashes:

```powershell
git lfs install
git lfs pull
```

## Estructura del Proyecto

```
Deber #3/
│
├── app/
│   ├── __init__.py
│   └── main.py                        # API FastAPI y contrato Pydantic
├── data/
│   ├── generated/                     # 60 CSV de transacciones y customers.csv
│   └── generated.dvc                  # Descriptor DVC del directorio generado
├── exports/
│   ├── generated_data_manifest.json   # Hashes SHA-256 por archivo
│   ├── inference_input_example.json
│   ├── inference_schema.json
│   ├── model_metadata.json
│   └── xgb_smote_inference_pipeline.joblib  # Local; excluido de Git
├── mlartifacts/                       # Artefactos locales de MLflow
├── reports/                           # Gráficos de resultados (archivos PNG)
├── release/
│   └── DS-Fraud-Detection-Deber_2/v1/
│       ├── manifest.json
│       ├── requirements-serving.lock
│       ├── registry_model/
│       └── xgb_smote_inference_pipeline.joblib  # Local; excluido de Git
├── tests/
│   ├── test_api.py                    # Contrato y validaciones de la API
│   ├── test_contract_schema.py        # OpenAPI sin modelo privado
│   ├── docker_smoke.py                # Smoke test en contenedor Docker
│   └── benchmark_api.py               # Latencia y carga local controlada
├── scripts/
│   ├── release_bundle.py              # Empaquetar, verificar y restaurar release
│   ├── smoke_url.py                   # Smoke test HTTP autenticado
│   ├── s3_object_store_smoke.py       # Publicar/recuperar con S3 SigV4 local
│   └── test_local_object_store.ps1    # Levantar RustFS efímero en loopback
├── MODEL_CARD.md                      # Riesgos, límites y condiciones de uso
├── .dvc/                              # Configuración y caché local de DVC
├── 1_FraudDetection.ipynb             # Análisis, tracking, release y despliegue
├── Dockerfile
├── mlflow.db                          # Tracking y Registry versionados de MLflow
├── requirements.txt                   # Rangos de dependencias del proyecto
├── requirements-lock.txt              # Dependencias fijadas del análisis
├── requirements-serving.lock          # Dependencias fijadas para la API
├── .dockerignore
├── .dvcignore
├── .gitignore
└── README.md
```

Los workflows de GitHub Actions están en la raíz del repositorio, fuera de esta carpeta: `../.github/workflows/ci-fraud-deber3.yml` y `../.github/workflows/deploy-fraud-deber3.yml`.

## Requisitos

- Python 3.11 o 3.12 recomendado.
- Git LFS instalado para recuperar `data/generated` desde un clon.
- Instala las dependencias de los notebooks desde la carpeta del proyecto:
  ```powershell
  python -m pip install -r requirements.txt
  ```
- Usa JupyterLab o VS Code con el kernel del entorno instalado.
- La celda `%load_ext cuml.accel` requiere RAPIDS y una GPU compatible.
  Sin RAPIDS, omite esa celda para ejecutar el análisis en CPU.

### Instalación y verificación sin servidor

Desde la carpeta `Deber #3`, crea un entorno con Python 3.12 (el modelo fue serializado con Python 3.12.9), instala las dependencias fijadas de serving y ejecuta la prueba. `TestClient` prueba la aplicación ASGI dentro del proceso: no inicia Uvicorn ni requiere abrir un puerto HTTP.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-serving.lock
python -m pytest -q
```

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

### Pruebas y gobernanza

La suite automatizada de [test_api.py](./tests/test_api.py) comprueba `/health`, inferencias válidas en los máximos codificados y el rechazo HTTP 422 de códigos categóricos fuera del dominio, límites temporales inválidos, valores no finitos, monto negativo y campos adicionales. Usa `TestClient` directamente sobre la aplicación ASGI; no requiere iniciar Uvicorn ni levantar un servidor HTTP. Desde la carpeta `Deber #3`, activa el entorno creado con [requirements-serving.lock](./requirements-serving.lock) y ejecútala con:

```powershell
python -m pytest -q tests/test_api.py
```

La prueba carga el artefacto serializado con scikit-learn 1.7.2; por ello, ejecútala con el entorno fijado y no con un entorno global que pueda tener otra versión de scikit-learn.
Validación realizada en un entorno temporal instalado desde el lock: **13 passed** con scikit-learn 1.7.2. Persisten 2 advertencias deprecadas de OpenTelemetry y Starlette/httpx; no se reportaron advertencias de incompatibilidad del modelo.

El [smoke test Docker](./tests/docker_smoke.py) construye la imagen, inicia un contenedor aislado en un puerto local disponible, valida `/health` y `/predict` con el ejemplo exportado y elimina el contenedor e imagen temporales al terminar. Requiere Docker Desktop activo. Desde la carpeta `Deber #3`, ejecútalo con el mismo Python:

```powershell
python .\tests\docker_smoke.py
```

El test termina con error si no logra construir la imagen, cargar el release o recibir una predicción con clase, probabilidad y versión válidas. Verificado localmente: `GET /health` devolvió versión `1`, `POST /predict` devolvió clase `0` y probabilidad `0.0008469772292301059`; resultado **Smoke test Docker: OK**.

La ficha [MODEL_CARD.md](./MODEL_CARD.md) registra el uso previsto y excluido, el linaje y métricas del release, los riesgos de datos sintéticos y de fuga por partición, las limitaciones de evaluación y las condiciones para cualquier promoción del modelo. El modelo permanece como candidato; esta ficha no constituye aprobación para decisiones financieras automatizadas ni certifica cumplimiento normativo.

### Workflows de GitHub Actions

Los archivos de automatización están en `../.github/workflows`, en la raíz del repositorio:

| Workflow | Cuándo se ejecuta | Qué hace y qué evidencia conserva |
|---|---|---|
| [ci-fraud-deber3.yml](../.github/workflows/ci-fraud-deber3.yml) | En `push` y `pull_request` hacia `main`, si cambia `Deber #3/**` o el propio workflow. | Configura Python 3.12, instala `requirements-serving.lock`, compila `app`, `scripts` y `tests`, y ejecuta `tests/test_contract_schema.py`. Esta prueba valida el esquema OpenAPI de `/health` y `/predict` sin cargar el modelo privado. Sube `contract.xml` como el artefacto `fraud-deber3-ci-<run_id>`, con retención de 30 días. |
| [deploy-fraud-deber3.yml](../.github/workflows/deploy-fraud-deber3.yml) | Manualmente desde `main` (`workflow_dispatch`), proporcionando el SHA-256 del bundle privado. | Valida la configuración del entorno `production`, autentica en Google Cloud mediante Workload Identity Federation, recupera y verifica el bundle, ejecuta la suite completa, publica la imagen y despliega Cloud Run con acceso autenticado. El smoke test comprueba salud, versión, inferencia válida y HTTP 422 para una entrada inválida. Añade un resumen de despliegue y conserva el XML JUnit como artefacto por 30 días. |

Para revisar la CI, abre **Actions** en GitHub, selecciona la ejecución y confirma que los pasos de compilación y prueba hayan terminado correctamente. Descarga el artefacto de esa ejecución para conservar el XML JUnit; si necesitas guardar evidencia por más de 30 días, archívalo fuera del repositorio. La presencia del YAML por sí sola no demuestra que haya ocurrido una ejecución exitosa.

La CI del contrato no necesita secretos ni artefactos del modelo. El build de la imagen se ejecuta en CD, después de recuperar y verificar el bundle privado; por eso no hay un workflow Docker separado en los pull requests. No agregues credenciales, bundles privados ni pesos serializados al repositorio; el workflow de despliegue recupera el bundle desde el almacenamiento privado usando la identidad federada configurada para `production`. El directorio local `test-results/` y los pesos `.joblib` están excluidos por el [`.gitignore`](./.gitignore).

### Restaurar el Registry versionado

El backend SQLite local está en `mlflow.db` y los artefactos de tracking en `mlartifacts/`. Los pesos serializados (`*.joblib` y `model.pkl`) se excluyen con `.gitignore` y no se deben versionar; la copia portable para serving se recupera desde el bundle privado descrito en **Automatización, release y evaluación**. El Registry `DS-Fraud-Detection-Deber_2`, versión `1`, corresponde al run `f0d0f3b6384e47b897ada580c8c650dc` y al alias `candidate`.

Desde la carpeta `Deber #3`, inicia el servidor contra esos archivos:

```powershell
mlflow server --backend-store-uri "sqlite:///mlflow.db" --registry-store-uri "sqlite:///mlflow.db" --serve-artifacts --artifacts-destination ".\mlartifacts" --host 127.0.0.1 --port 5000
```

En otra terminal, antes de abrir o reiniciar el kernel, configura el mismo servidor como tracking y registry:

```powershell
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"
$env:MLFLOW_REGISTRY_URI = "http://127.0.0.1:5000"
```

La referencia `models:/DS-Fraud-Detection-Deber_2/1` se verificó a través de este servidor: resuelve al run indicado y permite descargar el modelo; el SHA-256 de `model.pkl` coincide con el manifiesto. Un almacén independiente sirve para nuevos experimentos, pero genera IDs distintos y no reemplaza este Registry versionado.

### Levantar el contenedor y usar FastAPI

Con Docker Desktop en ejecución, desde la carpeta `Deber #3` construye la imagen e inicia el servicio:

```powershell
docker build -t ds-fraud-api:latest .
docker run -d --name deber3-fraud-api -p 8001:8000 ds-fraud-api:latest
docker ps --filter "name=deber3-fraud-api"
```

Para una verificación automatizada y autocontenida que también comprueba `POST /predict`, usa `python .\tests\docker_smoke.py` como se describe en **Pruebas y gobernanza**.

La API queda disponible en `http://127.0.0.1:8001`; la interfaz interactiva de FastAPI está en `http://127.0.0.1:8001/docs`. Si ya existe un contenedor con ese nombre y se desea recrearlo, deténlo y elimínalo antes de ejecutar `docker run`:

```powershell
docker stop deber3-fraud-api
docker rm deber3-fraud-api
```

#### Endpoints de inferencia

`GET /health` comprueba que la API cargó el release:

```http
GET http://127.0.0.1:8001/health
```

Respuesta:

```json
{"status":"ok","model_version":"1"}
```

`POST /predict` requiere las 17 variables numéricas ya derivadas y codificadas. Campos adicionales, valores fuera de rango y valores no finitos son rechazados por Pydantic con HTTP 422. Ejemplo basado en [inference_input_example.json](./exports/inference_input_example.json):

Los límites de los códigos categóricos reflejan las clases observadas al ajustar `LabelEncoder` sobre este dataset: `gender_encoded` 0–1, `state_encoded` 0–39, `zip_encoded` 0–197, `job_encoded` 0–165, `profile_encoded` 0–8 y `category_encoded` 0–13. Un código dentro del rango no sustituye al codificador entrenado: el consumidor debe usar la misma correspondencia de categorías del notebook; la API no acepta categorías crudas ni transforma etiquetas nuevas.

```http
POST http://127.0.0.1:8001/predict
Content-Type: application/json
```

```json
{
  "city_pop": 564824,
  "amt": 22.37,
  "month": 11,
  "day": 17,
  "hour": 18,
  "minute": 23,
  "weekday": 6,
  "is_weekend": 1,
  "age": 62,
  "is_outlier_amt": 0,
  "distance_km": 62.6741383946,
  "gender_encoded": 0,
  "state_encoded": 26,
  "zip_encoded": 13,
  "job_encoded": 62,
  "profile_encoded": 4,
  "category_encoded": 7
}
```

Respuesta de ejemplo:

```json
{
  "fraude_predicho": 0,
  "probabilidad_fraude": 0.0008469772292301059,
  "model_version": "1"
}
```

Para probar el endpoint desde PowerShell con el ejemplo exportado:

```powershell
$transaction = (Get-Content .\exports\inference_input_example.json -Raw | ConvertFrom-Json)[0]
Invoke-RestMethod -Uri "http://127.0.0.1:8001/predict" -Method Post -ContentType "application/json" -Body ($transaction | ConvertTo-Json -Depth 10)
```

## Evidencias del Deber 3

| Criterio | Archivos y resultados |
|---|---|
| Datos y código | [Notebook de análisis](./1_FraudDetection.ipynb) · [Descriptor DVC](./data/generated.dvc) · [Manifiesto SHA-256](./exports/generated_data_manifest.json) · [Metadatos del modelo](./exports/model_metadata.json) |
| Linaje y release | [Manifiesto del release](./release/DS-Fraud-Detection-Deber_2/v1/manifest.json) · Registry `models:/DS-Fraud-Detection-Deber_2/1` · Run `f0d0f3b6384e47b897ada580c8c650dc` · CV F1 `0.9097` |
| API | [FastAPI y esquema Pydantic](./app/main.py) · [Esquema de inferencia](./exports/inference_schema.json) · [Ejemplo de entrada](./exports/inference_input_example.json) |
| Docker | [Dockerfile](./Dockerfile) · [Smoke test](./tests/docker_smoke.py) · [Lock de serving](./requirements-serving.lock) · [Lock incluido en el release](./release/DS-Fraud-Detection-Deber_2/v1/requirements-serving.lock) |
| Reportes | [Ejecuciones MLflow](./reports/1.Ejecuciones.png) · [RF-SMOTE](./reports/2.RF_SMOTE.png) · [RF-SMOTE-Tomek](./reports/2.RF_SMOTE_TOMEK.png) · [RF-Under-SMOTE](./reports/2.RF_UNDER_SMOTE.png) · [XGB-SMOTE](./reports/3.XGB_SMOTE.png) · [XGB-SMOTE-Tomek](./reports/3.XGB_SMOTE_TOMEK.png) · [XGB-Under-SMOTE](./reports/3.XGB_UNDER_SMOTE.png) · [Logs Docker](./reports/4.Docker_Logs.png) · [Documentación API](./reports/5.APIs.png) |
| Pruebas y gobernanza | [Prueba sin servidor](./tests/test_api.py) · [Ficha del modelo](./MODEL_CARD.md) · Las tres peticiones HTTP y su tabla comparativa están en la sección **Despliegue** del [notebook](./1_FraudDetection.ipynb). |
| CI/CD y rendimiento | [Workflow CI](../.github/workflows/ci-fraud-deber3.yml) · [Workflow CD](../.github/workflows/deploy-fraud-deber3.yml) · [Empaquetado/verificación del release](./scripts/release_bundle.py) · [Prueba de contrato sin modelo privado](./tests/test_contract_schema.py) · [Benchmark local controlado](./tests/benchmark_api.py) |

## Notas y Comandos Útiles

- Pipeline reproducible
```bash
cd "C:\Users\gabyz\Downloads\AI-MLOPS-Model-Pipeline\Deber #3"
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

## Uso de inteligencia artificial generativa

Se utilizó IA generativa como apoyo para estructurar el código, preparar visualizaciones, y revisar la metodología.

## Automatización, release y evaluación

La automatización sigue el patrón del [Laboratorio de Semana 3](../Clase%20%233/03_Laboratorio_Semana3_Actualizado.ipynb), adaptado al release existente `DS-Fraud-Detection-Deber_2/v1`. La CI de contrato se ejecutó correctamente en [GitHub Actions, run #4](https://github.com/gabyzumarraga/AI-MLOPS-Model-Pipeline/actions/runs/50739055399), sobre el commit `195d0f4`, y conservó el JUnit. La CD no se ejecutó ni se desplegó en un proveedor de nube; no hay servicio externo, objeto GCS ni digest de imagen de registro que reportar.

### Release, hashes y linaje

El release contiene el modelo, su manifiesto, el lock de serving, el esquema y el ejemplo de inferencia. [release_bundle.py](./scripts/release_bundle.py) comprueba primero los SHA-256 del manifiesto, modelo y dependencias; produce un ZIP con rutas estables; y vuelve a verificar el ZIP antes de darlo por válido. El bundle queda en `.artifacts/`, ignorado por Git. Los pesos `*.joblib` y `registry_model/model.pkl` ya no están rastreados en el snapshot actual de `main`; `.gitignore` evita agregarlos de nuevo. Los commits anteriores aún pueden contener esas versiones; el historial no se reescribió. No subas credenciales, tokens ni archivos de claves.

Desde PowerShell, en la carpeta `Deber #3`:

```powershell
py -3.12 scripts\release_bundle.py build
$bundle = ".artifacts\fraud-detection-v1.zip"
$bundleSha = (Get-FileHash $bundle -Algorithm SHA256).Hash.ToLowerInvariant()
py -3.12 scripts\release_bundle.py verify --bundle $bundle --sha256 $bundleSha
```

Para publicar el bundle, configura `RELEASE_BUCKET` con un bucket privado ya creado. Comprueba en Cloud Storage que tenga **Public Access Prevention** y **Uniform bucket-level access** activos; autentícate con una identidad autorizada y sube con precondición de no sobrescritura:

```powershell
$env:RELEASE_BUCKET = "<bucket-privado-autorizado>"
gcloud storage cp $bundle "gs://$env:RELEASE_BUCKET/releases/$bundleSha.zip" --if-generation-match=0
gcloud storage objects describe "gs://$env:RELEASE_BUCKET/releases/$bundleSha.zip"
```

#### Demostración local de almacenamiento privado S3-compatible, sin proveedor cloud

Para comprobar publicación, recuperación e integridad sin desplegar recursos facturables, ejecuta el smoke test local de [RustFS](./scripts/test_local_object_store.ps1). El script crea credenciales aleatorias de un solo uso, limita el servicio a loopback, publica el bundle con S3 SigV4, lo recupera, comprueba el SHA-256, valida otra vez el ZIP y confirma que una lectura anónima se rechaza. Al terminar, detiene y elimina el contenedor efímero.

Resultado observado:

```text
OBJECT_URI=s3://fraud-release-194a6fe7da/releases/7b9827b27f24906407f3433f2fe349e908d24a2e28925fbeffc0ea472334fbe1.zip
BUNDLE_SHA256=7b9827b27f24906407f3433f2fe349e908d24a2e28925fbeffc0ea472334fbe1
ANONYMOUS_READ_HTTP=403
RECOVERY=verified
```

La evidencia también está en [private_object_store_smoke.txt](./reports/private_object_store_smoke.txt). Es una prueba local S3-compatible: el objeto dejó de existir al detener RustFS y **no equivale a publicar en GCS ni a tener un endpoint persistente**. No generó cargos de nube.

La publicación en GCS no se ejecutó; el hash de la tabla identifica el ZIP local, no un objeto confirmado en GCS. Cuando haya bucket autorizado, la recuperación debe exigir el mismo SHA antes de extraer:

```powershell
gcloud storage cp "gs://$env:RELEASE_BUCKET/releases/$bundleSha.zip" .artifacts\fraud-release.zip
py -3.12 scripts\release_bundle.py restore --root . --bundle .artifacts\fraud-release.zip --sha256 $bundleSha
```

El linaje registrado en `manifest.json` enlaza el modelo versión `1`, alias `candidate`, run MLflow `f0d0f3b6384e47b897ada580c8c650dc`, el hash del modelo y el manifiesto SHA-256 de los 61 archivos de datos. El identificador del run y los hashes permiten relacionar datos, modelo, bundle y futuras imágenes sin publicar los pesos.

| Elemento | Evidencia actual |
|---|---|
| Versión del modelo | `DS-Fraud-Detection-Deber_2`, versión `1` |
| SHA-256 de `manifest.json` | `f9aed9c0faffaccc87cc3bc8827ff18b694e140f773c9c6fe9679bd006115df8` |
| SHA-256 del modelo | `b00cd0fd07978233afc56aa532a83a0eccd394369ab37475732a16e745e1463c` |
| SHA-256 del bundle ZIP local | `7b9827b27f24906407f3433f2fe349e908d24a2e28925fbeffc0ea472334fbe1` |
| Objeto S3-compatible local | Publicación/recuperación verificadas; lectura anónima HTTP 403. Objeto efímero, no GCS. |
| Digest de imagen en Artifact Registry | Pendiente: no se publicó una imagen en un registro |
| URL de servicio de nube | No existe: no se desplegó el servicio |

### GitHub Actions: CI y CD

1. Sube el código, tests y workflows a GitHub; confirma que pesos, bundles, credenciales y tokens no estén en el commit.
2. El workflow [ci-fraud-deber3.yml](../.github/workflows/ci-fraud-deber3.yml) se activa en `push` y `pull_request` a `main`. Instala el lock, compila `app`, `scripts` y `tests`, y valida el contrato OpenAPI sin descargar el modelo privado. Guarda el XML JUnit como artifact de la ejecución para conservar la evidencia.
3. En Google Cloud crea un pool/proveedor de **Workload Identity Federation** y restringe su condición al repositorio y la rama `main`. Vincula el principal federado con la cuenta de despliegue; no crees ni guardes una clave JSON de service account en GitHub.
4. Crea el environment `production` en GitHub y configura estas variables (no son secretos): `GCP_PROJECT_ID`, `GCP_REGION`, `RELEASE_BUCKET`, `ARTIFACT_REGISTRY_REPOSITORY`, `CLOUD_RUN_SERVICE`, `RUNTIME_SERVICE_ACCOUNT`, `WIF_PROVIDER` y `DEPLOY_SERVICE_ACCOUNT`. Protege el environment con aprobación de un revisor.
5. Asigna permisos mínimos y acotados: lectura de objetos al bucket, escritura en el repositorio Artifact Registry, permisos de despliegue Cloud Run, `Service Account User` sobre la cuenta runtime y `Service Account Token Creator` sobre la cuenta de despliegue solo para emitir el token del smoke test. Restringe WIF al repo/branch. Concede `roles/run.invoker` a la cuenta de despliegue para el smoke test y al docente autorizado; nunca a `allUsers`.
6. Publica el bundle desde una identidad autorizada, copia su SHA-256 exacto y ejecuta manualmente [deploy-fraud-deber3.yml](../.github/workflows/deploy-fraud-deber3.yml) desde `main`. El workflow recupera y verifica el bundle, corre la suite completa, construye y publica la imagen, captura su digest y despliega Cloud Run con autenticación requerida. Registra hash, digest, revisión previa (si existe) y URL privada en el resumen; conserva el JUnit como artifact.

El workflow CD es una plantilla operativa pendiente de variables, permisos y aprobación. **No se ha ejecutado**, por lo que la URL del docente, la ejecución de GitHub Actions y el digest de registro aún no existen. Cuando haya despliegue, se debe dar al docente acceso autenticado con su identidad autorizada y `roles/run.invoker`; no publicar tokens ni habilitar acceso anónimo.

### Arquitectura híbrida

```mermaid
flowchart LR
    subgraph Local["Entorno local (implementado)"]
        N["Notebook: análisis y selección"]
        M["MLflow: run y Registry"]
        R["Release v1 + manifiesto"]
        P["Empaquetar y validar SHA-256"]
        D["FastAPI en Docker :8001"]
        N --> M --> R --> P
        R --> D
    end

    subgraph GitHub["GitHub (workflows configurados; pendientes de ejecución)"]
        Repo["Código, tests y YAML<br/>sin pesos ni secretos"]
        CI["CI: contrato en push/PR"]
        CD["CD manual: WIF + verificación"]
        Repo --> CI
        Repo --> CD
    end

    subgraph Cloud["Proveedor cloud (destino propuesto; no desplegado)"]
        GCS["Bucket privado<br/>bundle por SHA-256"]
        AR["Artifact Registry<br/>imagen por digest"]
        CR["Cloud Run privado<br/>acceso por IAM"]
        GCS --> CD
        CD --> AR --> CR
    end

    P -. "publicación pendiente" .-> GCS
    CI -. "sin artefactos privados" .-> Repo
    classDef pending fill:#fff,stroke:#777,stroke-dasharray:5 5;
    class GCS,AR,CR pending;
```

Las cajas punteadas representan arquitectura objetivo, no recursos actualmente creados. La inferencia demostrada y medida es local; no se presenta como servicio accesible desde Internet.

### Pruebas, smoke test y carga controlada

| Validación local | Resultado |
|---|---|
| Suite `pytest` | **14 passed, 2 advertencias deprecadas** dentro del contenedor Python 3.12.9 con `requirements-serving.lock`. El Python global tenía scikit-learn 1.6.1 y generaba 27 advertencias de compatibilidad; la ejecución fijada no reportó ese desajuste. |
| Smoke test local del contenedor | **OK**, `/health` reportó `model_version=1`; `/predict` válido devolvió clase `0` y probabilidad `0.000847`; una solicitud con monto negativo recibió HTTP `422`. Validado con `scripts/smoke_url.py` contra Docker local; no es una ejecución Cloud Run. |
| Bundle | ZIP construido, verificado por hash y restaurado en un directorio temporal; versión `1`, 13 archivos incluyendo el manifiesto. |
| Carga local | 12 solicitudes por escenario, 1 solicitud de calentamiento excluida de las métricas; concurrencias 1 y 4; **0 errores**. |

El benchmark reproducible está en [benchmark_api.py](./tests/benchmark_api.py). Construye e inicia el contenedor en un puerto local temporal, ejecuta la medición y deténlo al terminar:

```powershell
docker build -t ds-fraud-api:latest .
docker run --rm -d --name fraud-deber3-benchmark -p 18001:8000 ds-fraud-api:latest
py -3.12 tests\benchmark_api.py --url http://127.0.0.1:18001 --requests 12 --concurrency 1 4
docker stop fraud-deber3-benchmark
```

| Concurrencia | Solicitudes | Errores | Latencia media | p50 | p95 | Rendimiento |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 0 | 57.27 ms | 56.49 ms | 66.65 ms | 17.41 req/s |
| 4 | 12 | 0 | 45.42 ms | 49.25 ms | 57.15 ms | 78.17 req/s |

Es una prueba pequeña de un solo ejemplo y una máquina local; no es una prueba de capacidad, SLA ni estimación de rendimiento en nube. No se midieron costos por solicitud ni comportamiento con varias instancias.

### Costos, endpoint y rollback

No se desplegó en ninguna nube de proveedor y no se incurrió en costos de nube. El endpoint de la prueba fue local (`http://127.0.0.1:18001`), no es una URL del docente. La URL externa y la identidad autorizada solo podrán documentarse tras un despliegue aprobado; el servicio debe permanecer privado.

Antes de cada despliegue, guarda la revisión activa y el digest actual. Si falla el smoke test o la revisión presenta errores, reasigna todo el tráfico a la revisión anterior verificada:

```bash
gcloud run revisions list --service "$CLOUD_RUN_SERVICE" \
  --project "$GCP_PROJECT_ID" --region "$GCP_REGION"
gcloud run services update-traffic "$CLOUD_RUN_SERVICE" \
  --project "$GCP_PROJECT_ID" --region "$GCP_REGION" \
  --to-revisions "$PREVIOUS_REVISION=100"
```

Después valida `/health` y `/predict` con identidad autorizada y confirma la versión del manifiesto restaurado. En despliegues posteriores, el workflow conserva la revisión anterior para esta operación; el primer despliegue no tiene revisión previa. **No hace rollback automático**. En el estado actual no hay revisión cloud a la cual volver.