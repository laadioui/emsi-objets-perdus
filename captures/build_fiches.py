"""Produit les fiches Qxx et captures lisibles depuis une vraie sortie mongosh."""
import argparse,re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
INDEX={1:'_id_ unique',2:'_id_ unique',3:'_id_ unique',4:'matches.statut + scoreGlobal',5:'_id_ unique',6:'statut, categorie, dateTrouve',7:'statut en préfixe de l’index composé',8:'index textuel',9:'declarantId + datePerte',10:'index multikey photos.hash',11:'historiqueStatut.statut + historiqueStatut.date',12:'_id_ unique',13:'_id_ unique et arrayFilters',14:'lostReportId et foundItemId',15:'returns.matchId et les identifiants de jointure',16:'dateTrouve puis site et categorie',17:'matches.lostReportId et returns.matchId',18:'agrégation complète, aucun index ne supprime le groupement global',19:'index composé de stock',20:'index unique email',21:'userId + horodatage',22:'horodatage (index TTL 365 jours)',23:'index _id des users pour le lookup; lecture du journal',24:'agrégation complète du journal',25:'statut composé et unwind des photos'}
EXPL={1:'insertOne crée un document avec un ObjectId fixe. L’index _id garantit son unicité.',2:'insertMany insère les trois objets dans une seule requête.',3:'updateOne avec $set ne change que le texte descriptif.',4:'updateMany sélectionne selon le statut et le score, puis $set modifie le statut.',5:'deleteOne supprime la déclaration temporaire Q01 par son identifiant.',6:'$and, $in et $gte filtrent le stock; le tri et limit bornent la liste.',7:'$or et expressions régulières combinent les critères; le statut amorce le filtre indexé.',8:'$text cherche dans les champs textuels; $meta renvoie le score de pertinence.',9:'Le filtre propriétaire, le tri décroissant et limit sont couverts par l’index déclarant/date.',10:'$elemMatch teste un sous-document photo; l’index photos.hash est multikey.',11:'$elemMatch impose statut et date sur le même événement d’historique.',12:'$push ajoute un événement au tableau sans remplacer les événements existants.',13:'arrayFilters cible l’événement précis sans remplacer tout le tableau.',14:'Deux $lookup joignent la déclaration et l’objet via les ObjectId référencés.',15:'Les $lookup imbriqués réunissent la restitution, la correspondance, les objets et les acteurs.',16:'$match, $group, $sort et $project construisent le tableau par site et catégorie.',17:'$lookup relie les restitutions; $dateDiff calcule le délai moyen et le groupe estime le taux.',18:'$group compte les paires catégorie/couleur, $sort puis $limit retiennent les cinq premières.',19:'explain(executionStats) compare COLLSCAN et IXSCAN. Les métriques viennent des deux exécutions.',20:'La comparaison force l’absence puis la recréation de l’index unique e-mail.',21:'La lecture naturelle sert de référence COLLSCAN; l’index composé accélère filtre et tri.',22:'$cond compte échecs et tentatives sur l’intervalle fixe de 24 heures.',23:'$lookup relie les événements à users, puis le groupe compte les actions par agent.',24:'$group et $sort classent les comptes selon le nombre d’événements.',25:'$unwind transforme les photos en lignes; $project choisit les champs utiles.'}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--mongo-log',required=True); args=ap.parse_args()
    text=Path(args.mongo_log).read_text(encoding='utf-8',errors='replace'); lines=text.splitlines()
    starts=[i for i,line in enumerate(lines) if re.match(r'^Q\d\d \| ',line)]
    if len(starts)!=25: raise SystemExit(f'Attendu 25 sections Q, trouve {len(starts)}.')
    js=(ROOT/'scripts/mongo/requetes_metier.js').read_text(encoding='utf-8').splitlines()
    queries={}; needs={}
    for i,line in enumerate(js):
        match=re.match(r'// Q(\d\d) \| (.*?) \| (CU[^\r\n]*)',line)
        if match and i+1<len(js): queries[int(match.group(1))]=js[i+1].strip(); needs[int(match.group(1))]=(match.group(2),match.group(3))
    font_path=Path('C:/Windows/Fonts/consola.ttf')
    for ix,start in enumerate(starts):
        end=starts[ix+1] if ix+1<len(starts) else next((j for j in range(start+1,len(lines)) if lines[j].startswith('p.id, o.id,')),len(lines))
        block=lines[start:end]; number=int(block[0][1:3]); result='\n'.join(block[1:]).rstrip()
        if not result: raise SystemExit(f'Q{number:02d} sans sortie observée')
        need,cu=needs[number]
        body=f"# Q{number:02d} — {need}\n\n- **Cas d’utilisation :** {cu}\n- **Requête exécutée :**\n\n```javascript\n{queries[number]}\n```\n\n- **Résultat observé :** sortie mongosh réelle du lancement global; les images jointes sont des rendus de cette sortie et non des captures de Compass.\n\n```text\n{result}\n```\n\n- **Explication et index :** {EXPL[number]}\n"
        (ROOT/'captures'/f'Q{number:02d}.md').write_text(body,encoding='utf-8')
        preview=block[:101]
        truncated=len(block)>101
        if truncated: preview += ['… aperçu limité à 100 lignes; résultat intégral dans la fiche Markdown …']
        wrapped=[]
        for line in preview:
            if len(line)>130:
                wrapped.extend(line[i:i+130] for i in range(0,len(line),130))
            else: wrapped.append(line)
        font=ImageFont.truetype(str(font_path),15)
        margin=20; line_h=20; width=1500; height=margin*2+line_h*(len(wrapped)+2)
        im=Image.new('RGB',(width,height),'#101820'); draw=ImageDraw.Draw(im)
        draw.text((margin,margin),f'Objets perdus — Q{number:02d} | {block[0][7:]}',font=font,fill='#f3c879')
        y=margin+line_h
        for line in wrapped:
            draw.text((margin,y),line,font=font,fill='#e5edf5');y+=line_h
        if truncated: draw.text((margin,y),'Sortie détaillée conservée dans la fiche Markdown.',font=font,fill='#ffb27a')
        im.save(ROOT/'captures'/f'Q{number:02d}.png',optimize=True)
    print('25 fiches et aperçus PNG issus des sorties mongosh enregistrées.')
if __name__=='__main__':main()
