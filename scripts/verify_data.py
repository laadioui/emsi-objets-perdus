"""Vérifie les comptes, références MongoDB et recouvrements d'identifiants Neo4j."""
import json, os
from collections import Counter
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from neo4j import GraphDatabase

ROOT=Path(__file__).resolve().parents[1]; load_dotenv(ROOT/'.env')
mongo=MongoClient(os.environ['MONGO_URI'],serverSelectionTimeoutMS=5000)
db=mongo.get_database('objets_perdus')
driver=GraphDatabase.driver(os.environ['NEO4J_URI'],auth=(os.getenv('NEO4J_USER','neo4j'),os.environ['NEO4J_PASSWORD']))
collections=['users','sites','lost_reports','found_items','matches','returns','audit_logs']
counts={c:db[c].count_documents({}) for c in collections}
lookups={
 'lost_reports.declarantId':('lost_reports','declarantId','users','_id'),
 'found_items.trouvePar':('found_items','trouvePar','users','_id'),
 'matches.lostReportId':('matches','lostReportId','lost_reports','_id'),
 'matches.foundItemId':('matches','foundItemId','found_items','_id'),
 'returns.matchId':('returns','matchId','matches','_id'),
 'returns.agentId':('returns','agentId','users','_id'),
}
orphans={}
for label,(source,field,target,key) in lookups.items():
    missing=[]
    for doc in db[source].find({}, {field:1}):
        if doc.get(field) is not None and db[target].count_documents({key:doc[field]},limit=1)==0: missing.append(str(doc['_id']))
    if missing: orphans[label]=len(missing)
fixture=json.loads((ROOT/'scripts/data/seed.json').read_text(encoding='utf8'))
role_counts=dict(Counter(x['role'] for x in fixture['users']))
locations_ok=len(fixture['sites'])==3 and all(len(s['lieux'])>=8 for s in fixture['sites'])
photo_sets=fixture['lost_reports']+fixture['found_items']
photos_ok=all(1<=len(x.get('photos',[]))<=3 and all(len(p.get('vecteur',[]))==8 for p in x['photos']) for x in photo_sets)
hashes_ok=all(x['passwordHash'].startswith('$2b$12$') for x in fixture['users'])
with driver.session() as s:
    graph_counts=s.run('MATCH (n) UNWIND labels(n) AS label RETURN label,count(*) AS n ORDER BY label').data()
    relation_counts=s.run('MATCH ()-[r]->() RETURN type(r) AS type,count(*) AS n ORDER BY type').data()
    pairs={label:{r['id'] for r in s.run(f'MATCH (n:{label}) RETURN n.id AS id') if r['id']} for label in ['Utilisateur','Perte','ObjetTrouve','Site']}
expected={
 'Utilisateur':{x['_id']['$oid'] for x in fixture['users']},
 'Perte':{x['_id']['$oid'] for x in fixture['lost_reports']},
 'ObjetTrouve':{x['_id']['$oid'] for x in fixture['found_items']},
 'Site':{x['_id']['$oid'] for x in fixture['sites']},
}
missing_graph={k:len(v-pairs[k]) for k,v in expected.items() if v-pairs[k]}
    
expected_counts={'users':25,'sites':3,'lost_reports':30,'found_items':33,'matches':25,'returns':8,'audit_logs':60}
quality={'role_counts':role_counts,'roles_match':role_counts=={'admin':2,'agent':4,'usager':19},'three_sites_with_eight_places':locations_ok,'photos_1_to_3_and_vectors_length_8':photos_ok,'bcrypt_cost_12_hashes':hashes_ok}
result={'mongo_counts':counts,'expected_counts':expected_counts,'counts_match':counts==expected_counts,'mongo_orphan_references':orphans,'missing_seed_ids_in_graph':missing_graph,'data_quality':quality,'neo4j_nodes':graph_counts,'neo4j_relationships':relation_counts}
print(json.dumps(result,ensure_ascii=False,indent=2))
driver.close(); mongo.close()
if not result['counts_match'] or orphans or missing_graph or not all(v for k,v in quality.items() if k!='role_counts'): raise SystemExit(1)
if not quality['roles_match']: raise SystemExit(1)
