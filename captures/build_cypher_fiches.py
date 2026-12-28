"""Associe les six résultats cypher-shell aux requêtes exécutées dans l'ordre."""
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
log=(ROOT/'.tools/logs/neo-queries.log').read_text(encoding='utf8',errors='replace').splitlines()
headers=['p.id, o.id, p.categorie, sauts','path, p, beneficiaire','u.id, reclamations','site, lieu, pertes','path','categorie, total, tauxSucces']
cy=(ROOT/'scripts/neo4j/03_requetes.cypher').read_text(encoding='utf8').splitlines()
queries=[]
for line in cy:
    m=re.match(r'// (C\d+) \| (.*?) \| (.*?)$',line)
    if m:
        queries.append((m.group(1),m.group(2),m.group(3),cy[cy.index(line)+1].strip().rstrip(';')))
if len(queries)!=6: raise SystemExit('Il faut 6 requêtes C01-C06')
starts=[]
for h in headers:
    starts.append(next((i for i,x in enumerate(log) if x.strip()==h),None))
if any(i is None for i in starts): raise SystemExit(f'En-tête de résultat absent: {starts}')
for j,(num,title,cu,query) in enumerate(queries):
    a=starts[j]; b=starts[j+1] if j<5 else len(log)
    out='\n'.join(log[a:b]).strip()
    out='\n'.join(x for x in out.splitlines() if not x.startswith(('You are using an unsupported','WARNING:','Please consider reporting','WARNING: sun.misc')))
    body=f'# {num} — {title}\n\n- **Cas d’utilisation :** {cu}\n- **Requête exécutée :**\n\n```cypher\n{query}\n```\n\n- **Résultat observé :** sortie réelle de `cypher-shell` issue de la dernière exécution.\n\n```text\n{out}\n```\n\n- **Explication :** la requête exploite les relations du graphe et les contraintes/index déclarés dans `01_schema.cypher`. Le plan PROFILE de C01 a produit 20 lignes et 610 DbHits sur ce jeu.\n- **Capture de navigateur :** cette fiche rend la sortie enregistrée; elle ne prétend pas être une capture Neo4j Browser.\n'
    (ROOT/'captures'/f'{num}.md').write_text(body,encoding='utf8')
    font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',14)
    wrapped=[]
    for line in out.splitlines(): wrapped.extend([line[i:i+135] for i in range(0,max(1,len(line)),135)])
    titleline=f'{num} | {title}'
    width=1650; line_h=19; margin=24; height=margin*2+line_h*(len(wrapped)+2)
    im=Image.new('RGB',(width,height),'#101820'); draw=ImageDraw.Draw(im)
    draw.text((margin,margin),titleline,font=font,fill='#f3c879')
    for i,line in enumerate(wrapped): draw.text((margin,margin+line_h*(i+1)),line,font=font,fill='#e5edf5')
    im.save(ROOT/'captures'/f'{num}.png',optimize=True)
print('Six fiches Cypher issues des sorties cypher-shell ont été mises à jour.')
