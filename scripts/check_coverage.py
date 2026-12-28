"""Compare les marqueurs Q/C aux minima du sujet."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / 'scripts/mongo/requetes_metier.js').read_text(encoding='utf8')
queries = re.findall(r'^// Q(\d+) \| (.*?) \| (CU[^\r\n]*)$', src, re.M)
groups = {
    'CRUD': [1,2,3,4,5], 'recherche': [6,7,8,9],
    'imbriques_tableaux': [10,11,12,13], 'lookup': [14,15],
    'agregation': [16,17,18], 'performance': [19,20,21],
    'securite_journalisation': [22,23,24,25],
}
cypher = re.findall(r'^// C(\d+) \|', (ROOT/'scripts/neo4j/03_requetes.cypher').read_text(encoding='utf8'), re.M)
result = {'mongo_total': len(queries), 'mongo_categories': {k:len(v) for k,v in groups.items()}, 'cypher_total':len(cypher), 'seuils': {'mongo_total':20,'CRUD':5,'recherche':4,'imbriques_tableaux':4,'lookup':2,'agregation':2,'performance':3,'securite_journalisation':1,'cypher_total':5}}
for k,v in groups.items(): result['mongo_categories'][k]={'count':len(v),'requis':result['seuils'][k],'conforme':len(v)>=result['seuils'][k]}
result['conforme']=len(queries)>=20 and len(cypher)>=5 and all(v['conforme'] for v in result['mongo_categories'].values())
(ROOT/'captures'/'couverture.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps(result,indent=2,ensure_ascii=False))
