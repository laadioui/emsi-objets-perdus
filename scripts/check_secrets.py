"""Vérifie que .env n'est pas suivi et que ses valeurs ne sont pas empaquetées."""
import os, subprocess
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
envfile=ROOT/'.env'
secrets={}
if envfile.exists():
    for line in envfile.read_text(encoding='utf8').splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            key,value=line.split('=',1)
            if value.strip() and key in {'NEO4J_PASSWORD','JWT_SECRET','DEMO_PASSWORD'}: secrets[key]=value.strip()
tracked=subprocess.run(['git','ls-files','--','.env'],cwd=ROOT,text=True,capture_output=True).stdout.splitlines()
issues=[]
if '.env' in tracked: issues.append('.env est suivi par Git')
for p in ROOT.rglob('*'):
    if not p.is_file() or any(part in {'.git','.tools','__pycache__','.pytest_cache'} for part in p.relative_to(ROOT).parts): continue
    if p.name=='.env' or p.suffix.lower() in {'.png','.pdf','.docx','.pptx','.zip'}: continue
    try: data=p.read_text(encoding='utf8',errors='ignore')
    except OSError: continue
    for key,value in secrets.items():
        if len(value)>=8 and value in data: issues.append(f'{p.relative_to(ROOT)} contient la valeur locale {key}')
archive=ROOT/'objets-perdus-nosql.zip'
if archive.exists():
    with ZipFile(archive) as z:
        names=z.namelist()
        if any(Path(x).name=='.env' for x in names): issues.append('archive contient .env')
        for name in names:
            if Path(name).suffix.lower() in {'.png','.pdf','.docx','.pptx','.zip'}: continue
            try: data=z.read(name).decode('utf8',errors='ignore')
            except Exception: continue
            for key,value in secrets.items():
                if len(value)>=8 and value in data: issues.append(f'archive contient la valeur locale {key}')
if issues:
    print('\n'.join(sorted(set(issues)))); raise SystemExit(1)
print('OK: .env non suivi et aucun secret local trouvé dans les sources ou l’archive.')
