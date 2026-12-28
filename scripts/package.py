"""Construit l'archive de remise sans secrets ni moteurs de développement locaux."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'objets-perdus-nosql.zip'
skip_dirs={'.git','.tools','__pycache__','.pytest_cache'}
skip_names={'.env',OUT.name,'rapport_initial.docx','rapport_initial.pdf','soutenance_initial.pdf'}
with ZipFile(OUT,'w',ZIP_DEFLATED,compresslevel=7) as z:
    for p in ROOT.rglob('*'):
        if not p.is_file(): continue
        rel=p.relative_to(ROOT)
        if any(part in skip_dirs for part in rel.parts) or p.name in skip_names or p.suffix=='.pyc': continue
        z.write(p,Path(ROOT.name)/rel)
print(f'Archive créée : {OUT.name} ({OUT.stat().st_size:,} octets)')
