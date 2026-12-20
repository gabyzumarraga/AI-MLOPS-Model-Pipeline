import hashlib, json, shutil, sys, subprocess
from pathlib import Path
from importlib.metadata import version

def prepare(model_version):
    source = Path('exports')
    target = Path('release')
    metadata = json.loads((source/'model_metadata.json').read_text())
    data = Path('data/raw/churn_sintetico.csv')
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    if digest(data) != metadata['dataset_hash']:
        raise ValueError('El dataset no coincide con el run de semana 1')
    target.mkdir(exist_ok=True)
    for name in ['churn_pipeline.joblib','model_metadata.json','input_example.json']:
        shutil.copy2(source/name,target/name)
    packages = ['scikit-learn','numpy','scipy','pandas','joblib','cloudpickle','fastapi','uvicorn','pydantic','pytest','httpx']
    Path('requirements-serving.lock').write_text(''.join(f'{x}=={version(x)}\n' for x in packages))
    commit = subprocess.run(['git','rev-parse','HEAD'],capture_output=True,text=True).stdout.strip() or 'uncommitted'
    manifest = {**metadata,'model_version':str(model_version),'model_sha256':digest(target/'churn_pipeline.joblib'),'code_commit':commit,'dependencies':{x:version(x) for x in packages}}
    (target/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return manifest

if __name__ == '__main__':
    print(prepare(sys.argv[1]))
