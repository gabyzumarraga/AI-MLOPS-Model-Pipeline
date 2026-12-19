# Configuración del entorno | MMIA 6024

Python 3.11 recomendado. Extraiga 08_Proyecto_Base.zip y abra una terminal en la carpeta proyecto. Use la misma raíz para todos los comandos y notebooks.

## macOS / Linux
```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip freeze > requirements-lock.txt
```
## Windows PowerShell
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip freeze > requirements-lock.txt
```
Si la activación está bloqueada, use `.venv\Scripts\python.exe -m pip install -r requirements.txt` y los ejecutables de `.venv\Scripts` directamente.

## Terminal A: servidor (mantener abierta)
```bash
mlflow server --backend-store-uri sqlite:///mlflow.db --artifacts-destination ./mlartifacts --host 127.0.0.1 --port 5000
```
Abra http://127.0.0.1:5000. No exponga este servidor sin autenticación a Internet.


```bash
curl -LsSf https://mlflow.org/wizard/setup.sh | sh -s -- --tracking-uri 'http://127.0.0.1:5000' --experiment-id '3'
```
## Terminal B: notebooks
Active el mismo entorno y ejecute `python -m jupyterlab`. Abra los notebooks de la raíz. Verifique `sys.executable` y `mlflow.__version__`. 03, 04 y 05 son autónomos; en clase use 06 o salte las celdas repetidas si conserva el mismo kernel. 05 crea su propia sesión de comparación.

## Alternativa Colab
Instale con `%pip install "mlflow>=3,<4" "scikit-learn>=1.5,<1.8" "pandas<3" matplotlib joblib`. Reinicie el runtime si cambia dependencias. Antes de las celdas de tracking, ejecute:
```python
import os, subprocess, time, urllib.request
server = subprocess.Popen(['mlflow','server','--backend-store-uri','sqlite:///mlflow.db','--artifacts-destination','./mlartifacts','--host','127.0.0.1','--port','5000'],stdout=open('mlflow-server.log','w'),stderr=subprocess.STDOUT)
for _ in range(60):
    try:
        urllib.request.urlopen('http://127.0.0.1:5000/health',timeout=2)
        break
    except Exception:
        time.sleep(2)
else:
    raise RuntimeError('Revise mlflow-server.log')
```
La API funciona dentro del runtime; la UI local no es accesible directamente desde el navegador. No use túneles públicos. Compare mediante search_runs. Al finalizar, detenga el servidor (`server.terminate(); server.wait()`), comprima mlflow.db, mlartifacts, exports, datos autorizados y dependencias, y descargue el ZIP. Para visualizar, restaure en una carpeta local y levante el mismo comando de servidor. No publique datos sensibles ni cargue modelos pickle/joblib no confiables.

## Diagnóstico
- Puerto ocupado: cambie a 5001 y configure MLFLOW_TRACKING_URI en el notebook antes de conectar.
- Connection refused: compruebe terminal A y URL.
- ModuleNotFoundError: seleccione el kernel del entorno virtual.
- Si el servidor cambia de carpeta, puede abrir otra base de datos: vuelva a la raíz original.
