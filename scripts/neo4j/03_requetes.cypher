// C01 | candidats aux lieux proches | CU rechercher une correspondance
PROFILE MATCH (p:Perte)-[:PERDU_A]->(l:Lieu)-[:PROCHE_DE*0..2]-(v:Lieu)<-[:TROUVE_A]-(o:ObjetTrouve) WHERE p.categorie=o.categorie RETURN p.id,o.id,p.categorie,length(shortestPath((l)-[:PROCHE_DE*0..2]-(v))) AS sauts LIMIT 20;
// C02 | parcours d'un objet jusqu'a restitution | CU suivre un objet
MATCH path=(agent:Utilisateur)-[:A_ENREGISTRE]->(o:ObjetTrouve)-[:STOCKE_DANS]->(stock:Lieu) OPTIONAL MATCH (p:Perte)-[:CORRESPOND_A]->(o) OPTIONAL MATCH (p)-[:RESTITUE_A]->(beneficiaire:Utilisateur) RETURN path,p,beneficiaire LIMIT 10;
// C03 | usagers avec plus de trois reclamations | CU detecter anomalies
MATCH (u:Utilisateur)-[r:RECLAME]->(:ObjetTrouve) WHERE r.date >= date()-duration('P30D') WITH u,count(r) AS reclamations WHERE reclamations>3 RETURN u.id,reclamations;
// C04 | pertes par lieu | CU consulter statistiques
MATCH (p:Perte)-[:PERDU_A]->(l:Lieu)-[:DANS_SITE]->(s:Site) RETURN s.nom AS site,l.nom AS lieu,count(p) AS pertes ORDER BY pertes DESC LIMIT 10;
// C05 | chemin entre lieu de perte et lieu trouve | CU explorer proximite
MATCH (p:Perte {id:'0000000000000000000000c9'})-[:PERDU_A]->(a:Lieu),(o:ObjetTrouve {id:'00000000000000000000012d'})-[:STOCKE_DANS]->(b:Lieu) MATCH path=shortestPath((a)-[:PROCHE_DE*0..8]-(b)) RETURN path;
// C06 | categories des correspondances proposees | CU evaluer appariement
MATCH (p:Perte)-[r:CORRESPOND_A]->(o:ObjetTrouve) RETURN p.categorie AS categorie,count(r) AS total,sum(CASE WHEN r.statut IN ['confirmee','restituee'] THEN 1 ELSE 0 END)*1.0/count(r) AS tauxSucces ORDER BY total DESC;
