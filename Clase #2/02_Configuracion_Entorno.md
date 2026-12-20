# Preparación (Windows, macOS y Linux)
Trabajar en la raíz de este paquete. Usar Python 3.11 y el mismo entorno de entrenamiento de semana 1 para evitar incompatibilidades de serialización. Instalar las dependencias nuevas sin actualizar scikit-learn, numpy o pandas del entorno anterior. Si se crea otro entorno, restaurar primero las versiones originales.

- macOS/Linux: `python3.11 -m venv .venv` y `source .venv/bin/activate`.
- Windows PowerShell: `py -3.11 -m venv .venv` y `.venv\Scripts\Activate.ps1`.
- `python -m pip install -r requirements-lab.txt` (en entorno nuevo, restaurar antes las versiones de semana 1).
- Instalar Git y Docker Desktop (Windows/macOS) o Docker Engine (Linux). Verificar `git --version`, `docker version`, `python --version`.
- Copiar `exports/` y `data/raw/churn_sintetico.csv` de semana 1. No inventar los artefactos. Si faltan, ejecutar el notebook anterior.
- Iniciar MLflow desde la raíz ORIGINAL de semana 1: `mlflow server --backend-store-uri sqlite:///mlflow.db --artifacts-destination ./mlartifacts --host 127.0.0.1 --port 5000`.
- Ejecutar `jupyter lab` desde esta carpeta. Abrir el notebook 03.
- Colab es opcional para inspección; Docker y el servidor local se ejecutan en el equipo, no dentro del notebook Colab.

## Git y DVC (terminal)
```sh
git init
git add .gitignore app scripts tests Dockerfile requirements.txt requirements-lab.txt
git commit -m "Servicio churn inicial"
dvc init
dvc add data/raw/churn_sintetico.csv
git add .dvc .dvcignore data/raw/churn_sintetico.csv.dvc
git commit -m "Versionar dataset"
```
Si Git ignora el descriptor por la regla `data/raw/`, usar `git add -f data/raw/churn_sintetico.csv.dvc`. Configurar un remoto DVC autorizado para compartir datos; el descriptor no contiene el dataset. No subir datos sensibles ni binarios de modelos a Git.

## Servicio
Después del notebook: `python -m uvicorn app.main:app --port 8000`; abrir `http://127.0.0.1:8000/docs`. En otra terminal ejecutar `python -m pytest -q`. Detener el servidor local antes de usar Docker en el mismo puerto.
```sh
docker build -t churn-api:1 .
docker run --rm -p 127.0.0.1:8000:8000 churn-api:1
```
En otra terminal, repetir la solicitud del notebook. No publicar esta API sin autenticación, TLS y controles de acceso.
