"""Génère le rapport universitaire à partir des faits et sorties observés."""
from pathlib import Path
import re
import json, textwrap
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image as PILImage

ROOT=Path(__file__).resolve().parents[1]; OUT=Path(__file__).parent
doc=Document(); sec=doc.sections[0]
sec.top_margin=Inches(.72); sec.bottom_margin=Inches(.7); sec.left_margin=Inches(.82); sec.right_margin=Inches(.82)
styles=doc.styles
for name in ['Normal','Body Text']:
    styles[name].font.name='Times New Roman'; styles[name].font.size=Pt(12)
    styles[name].paragraph_format.line_spacing=1.15; styles[name].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
for name,size in [('Heading 1',16),('Heading 2',13),('Heading 3',12)]:
    styles[name].font.name='Times New Roman'; styles[name].font.size=Pt(size); styles[name].font.bold=True
    styles[name].font.color.rgb=RGBColor(31,78,121)
header=sec.header.paragraphs[0]; header.text='Objets perdus et trouvés — Projet NoSQL'; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('Année universitaire 2026–2027  •  Page ')
fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); footer._p.append(fld)

def para(text): doc.add_paragraph(text)
def heading(text,level=1): doc.add_heading(text,level=level)
TABLES={
 'Chapitre 2 — Besoins fonctionnels par module':(1,'Responsabilités par acteur',['Acteur','Fonctions livrées'],[['Usager','Inscription, connexion, création et lecture de ses déclarations'],['Agent','Objets trouvés, inventaire, décisions et restitutions'],['Administrateur','Indicateurs, audit et modification des rôles'],['Service IA','Recherche des candidats et calcul de scores; décision humaine']]),
 'Chapitre 2 — Exigences non fonctionnelles':(2,'Critères de vérification',['Critère','Mécanisme / preuve'],[['Sécurité','bcrypt coût 12, JWT 1 h, rôles et propriétaire; tests pytest'],['Entrées','Pydantic extra=forbid et rejet de clés opérateur'],['Performance','explain avant/après index; petits volumes de fixture'],['Disponibilité','Dépend des deux moteurs locaux; pas de SLA mesuré'],['Maintenabilité','Seed commun, schémas stricts et scripts déterministes']]),
 'Chapitre 3 — Imbrication et références':(3,'Répartition des documents et références',['Collection','Imbriqué','Références'],[['users','contact','aucune'],['sites','lieux stables du site','aucune'],['lost_reports','description, photos, lieu, historique','declarantId → users'],['found_items','description, photos, lieu, historique','trouvePar → users'],['matches','scores et décision','lostReportId, foundItemId'],['returns','pieceIdentite masquée','matchId, agentId'],['audit_logs','detail','userId → users']]),
 'Chapitre 3 — Schémas, contraintes et index':(4,'Index principaux et requêtes servies',['Index','Besoin'],[['users.email unique','Connexion et unicité du compte'],['lost_reports statut/catégorie/date','Recherche et listes par période'],['found_items statut/catégorie/date','Q06, Q19'],['declarantId/datePerte','Q09 et consultation propriétaire'],['matches lostReportId; foundItemId/statut','Recherche de match dans les deux sens'],['photos.hash multikey; index texte','Recherche photo et Q08/Q10'],['audit_logs userId/horodatage; TTL','Q21 et rétention 365 jours']]),
 'Chapitre 3 — Sécurité et matrice d’accès':(5,'Matrice des rôles et routes',['Action','Public','Usager','Agent','Admin'],[['Créer compte / login','Oui','Oui','Oui','Oui'],['Créer une déclaration','Non','Oui','Non','Non'],['Lire ses déclarations','Non','Oui, propriétaire','Non','Non'],['Créer un objet trouvé','Non','Non','Oui','Non'],['Inventaire','Non','Non','Oui','Oui'],['Décider / restituer','Non','Non','Oui','Non'],['Tableau de bord / audit','Non','Non','Non','Oui'],['Modifier un rôle','Non','Non','Non','Oui']]),
 'Chapitre 4 — Couverture MongoDB et Cypher':(6,'Couverture des exigences',['Catégorie','Minimum','Réalisé'],[['CRUD','5','5'],['Recherche combinée','4','4'],['Imbriqués / tableaux','4','4'],['$lookup','2','2'],['Agrégation','2','3'],['Performance explain','3','3'],['Sécurité / journal','1','4'],['Cypher','5','6']]),
 'Chapitre 4 — Index et mesures explain':(7,'Résultats observés de explain(executionStats)',['Requête','Avant (stage; examinés; rendus)','Après (stage; examinés; rendus)','Temps ms (avant/après)'],[['Q19 stock','COLLSCAN; 33; 2','IXSCAN; 2; 2','0 / 3'],['Q20 e-mail','COLLSCAN; 25; 1','IXSCAN; 1; 1','0 / 1'],['Q21 audit','COLLSCAN; 60; 3','IXSCAN; 3; 3','1 / 1']]),
 'Chapitre 4 — Évaluation IA':(8,'Évaluation sur les paires synthétiques',['Seuil','TP','FP','FN','Précision','Rappel'],[['0,60','25','41','0','0,379','1,000'],['0,70','25','35','0','0,417','1,000'],['0,80','25','14','0','0,641','1,000']]),
}
def add_table(spec):
    number,title,headers,rows=spec
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run=p.add_run(f'Tableau {number} — {title}.'); run.bold=True
    t=doc.add_table(rows=1,cols=len(headers)); t.style='Table Grid'; t.autofit=True
    for i,x in enumerate(headers): t.rows[0].cells[i].text=x
    for row in rows:
        cells=t.add_row().cells
        for i,x in enumerate(row): cells[i].text=x
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(0); p.paragraph_format.line_spacing=1.0
                for r in p.runs: r.font.name='Times New Roman'; r.font.size=Pt(8.5)
def page(title, paragraphs, figure=None):
    heading(title,1)
    for p in paragraphs: para(p)
    if title in TABLES: add_table(TABLES[title])
    figure=figure or {
        'Chapitre 1 — Choix des bases et organisation':'01_architecture.png',
        'Chapitre 2 — Acteurs et besoins':'02_cas_utilisation_global.png',
        'Chapitre 2 — Besoins fonctionnels par module':'13_cas_utilisation_modules.png',
        'Chapitre 2 — Exigences non fonctionnelles':'03_sequence_authentification.png',
        'Chapitre 2 — Cas d’utilisation : déclarer une perte':'04_sequence_declaration_perte.png',
        'Chapitre 2 — Cas d’utilisation : objet trouvé et validation':'05_sequence_objet_trouve.png',
        'Chapitre 2 — Cas d’utilisation : restitution':'06_sequence_restitution.png',
        'Chapitre 3 — Principes de conception':'07_diagramme_classes.png',
        'Chapitre 3 — Imbrication et références':'08_modele_mongodb.png',
        'Chapitre 3 — Modèle graphe Neo4j':'09_modele_neo4j_soutenance.png',
        'Chapitre 3 — Module de rapprochement':'10_flux_module_ia_soutenance.png',
        'Chapitre 4 — Environnement et exécution':'12_gantt.png',
        'Chapitre 4 — Couverture MongoDB et Cypher':'11_etats_objet_trouve.png',
    }.get(title)
    if figure:
        path=ROOT/'diagrammes/png'/figure
        if path.exists():
            iw,ih=PILImage.open(path).size; scale=min(6.2/iw,3.45/ih)
            p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(path),width=Inches(iw*scale),height=Inches(ih*scale))
            cap=doc.add_paragraph(f'Figure {figure[:2]} — {figure[3:-4].replace("_"," ")}. Source : modélisation Mermaid du projet, rendue en PNG.')
            cap.alignment=WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

# Pages préliminaires
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p.add_run('ÉTABLISSEMENT — [ÉTABLISSEMENT]\nFILIÈRE — [FILIÈRE]\n\n\n').bold=True
p.add_run('OBJETS PERDUS ET TROUVÉS\n').bold=True
p.add_run('Centralisation, rapprochement et restitution sur un campus universitaire\n\n')
p.add_run('Rapport de projet — Bases de données modernes NoSQL\n\n\n')
p.add_run('Étudiant A : [NOM A]\nÉtudiant B : [NOM B]\nEncadrant : [ENCADRANT]\n\nAnnée universitaire 2026–2027')
doc.add_page_break()
heading('Remerciements'); para('Nous remercions l’équipe pédagogique et l’encadrant du module pour les orientations données sur les bases de données modernes et la conduite du projet. Les emplacements d’identité sont conservés sous forme de champs visibles afin que les étudiants les complètent avant dépôt.'); para('Ce rapport distingue les résultats issus d’une exécution locale des limites de l’environnement de démonstration. Les jeux de données sont synthétiques et ne contiennent pas de données personnelles réelles.'); doc.add_page_break()
heading('Résumé'); para('Ce projet conçoit un service de déclaration des objets perdus et trouvés pour un campus de trois sites. MongoDB conserve les documents métier et leur historique; Neo4j représente les lieux, leur proximité et les parcours de restitution. Une API FastAPI applique l’authentification JWT, les rôles, les contrôles de propriété et la journalisation. Un module expérimental calcule un score à partir du texte, d’un descripteur d’image léger, du lieu et de la date. Les scripts couvrent 25 requêtes MongoDB et six requêtes Cypher. L’exécution locale des bases et les tests automatisés ont été réalisés. L’évaluation IA porte sur 66 paires synthétiques; les métriques ne préjugent pas d’une performance sur de vraies photos.'); para('Mots-clés : NoSQL, MongoDB, Neo4j, API, sécurité, rapprochement, campus.'); doc.add_page_break()
heading('Table des matières'); para('Pages préliminaires ........................................ 1–6\nIntroduction générale ....................................... 7–8\nChapitre 1 — Contexte général ............................... 9–12\nChapitre 2 — Analyse des besoins ............................ 13–19\nChapitre 3 — Conception ..................................... 20–27\nChapitre 4 — Réalisation et résultats ....................... 28–34\nConclusion générale ......................................... 35\nBibliographie et webographie ................................. 36\nAnnexes ..................................................... 37 et suivantes'); para('La pagination est générée à partir de sauts de page de section; les figures sont insérées dans les chapitres correspondants.'); doc.add_page_break()
heading('Liste des figures et tableaux'); para('Figures : 1 Architecture; 2 Cas d’utilisation global; 3 Authentification; 4 Déclaration de perte; 5 Enregistrement d’un objet trouvé; 6 Restitution; 7 Classes; 8 Modèle MongoDB; 9 Modèle Neo4j; 10 Flux IA; 11 États d’un objet trouvé; 12 Planification; 13 Cas d’utilisation détaillés par module. Les sources et PNG sont livrés dans diagrammes/src et diagrammes/png.'); para('Tableaux : 1 responsabilités; 2 critères non fonctionnels; 3 imbrication et références; 4 index et besoins; 5 matrice d’accès; 6 couverture; 7 explain; 8 évaluation IA.'); doc.add_page_break()
heading('Abréviations'); para('API : interface de programmation; CRUD : créer, lire, modifier, supprimer; CQL : Cypher Query Language; JWT : JSON Web Token; IA : intelligence artificielle; JSON : JavaScript Object Notation; NoSQL : familles de bases non relationnelles; TF-IDF : fréquence de terme, inverse de fréquence documentaire; UML : langage de modélisation unifié; TTL : durée de vie d’un document; BSON : représentation binaire de JSON; REST : style d’interface web.'); doc.add_page_break()

pages=[
('Introduction générale — Problématique',['Sur un campus, la déclaration d’une perte peut être faite auprès de plusieurs services. L’information se disperse entre registres, messages et dépôts physiques. Le rapprochement entre une déclaration et un objet trouvé dépend alors de recherches manuelles et du souvenir des agents.','La problématique étudiée est la suivante : comment centraliser ces informations, proposer des rapprochements explicables et conserver une trace contrôlée de la restitution, tout en utilisant deux modèles NoSQL complémentaires ? Le projet vise un prototype reproductible, dont les résultats sont vérifiés sur des données synthétiques.']),
('Introduction générale — Objectifs et démarche',['Les objectifs sont de gérer les déclarations, l’inventaire, les correspondances et les restitutions; de séparer les données documentaires du réseau de lieux; de contrôler les accès; et de mesurer l’effet des index ainsi que les limites du score IA.','Le rapport suit quatre chapitres. Le premier situe le domaine et les choix technologiques. Le deuxième formalise les acteurs et exigences. Le troisième présente les modèles, la sécurité et l’algorithme. Le quatrième décrit l’implémentation et restitue uniquement les observations réellement exécutées.']),
('Chapitre 1 — Domaine et contexte',['Le périmètre représente trois sites universitaires et au moins huit lieux par site. Les objets typiques incluent des clés, cartes étudiantes, sacs, appareils électroniques, vêtements et accessoires. Le système suit un cycle allant de la déclaration à la clôture ou à la restitution.','Un registre papier est facile à mettre en place mais rend la recherche croisée lente, la traçabilité fragile et les statistiques difficiles. Une application centralisée améliore la recherche et l’historique; elle doit toutefois limiter l’exposition des informations personnelles et laisser la décision finale à un agent.']),
('Chapitre 1 — Existant et limites',['Le projet ne prétend pas comparer exhaustivement des produits commerciaux. Les références techniques consultées portent sur la documentation officielle des bases, de l’API et des méthodes d’indexation. Cette documentation décrit les mécanismes utilisés, mais ne constitue pas une étude comparative de marché.','Les limites fonctionnelles à traiter dans tout service de ce type sont la qualité variable des descriptions, les objets similaires, les erreurs de saisie et les risques de fausse attribution. Notre réponse combine des filtres déterministes, un score présenté comme aide et une validation humaine.']),
('Chapitre 1 — Solution et objectifs vérifiables',['Le prototype vise un parcours complet : l’usager déclare une perte; l’algorithme recherche des objets compatibles; l’agent valide une correspondance; la restitution est enregistrée et auditée. Les objectifs vérifiables comprennent les collections, les relations du graphe, les contrôles d’accès, 25 requêtes MongoDB, six requêtes Cypher et les tests automatisés.','L’exécution observée a créé 25 utilisateurs, trois sites, 30 déclarations initiales, 30 objets trouvés, 25 correspondances, huit restitutions et 60 événements d’audit. La requête Q02 ajoute trois éléments temporaires; Q01 crée puis Q05 supprime un document temporaire.']),
('Chapitre 1 — Choix des bases et organisation',['MongoDB est la source de vérité des documents transactionnels : profils, déclarations, objets, correspondances, restitutions et audit. Les sous-documents photos, lieux et historiques sont embarqués lorsqu’ils sont lus avec leur parent; les identifiants d’acteurs et relations de cycle de vie sont référencés.','Neo4j porte les relations de proximité entre lieux, l’association des acteurs aux objets et les parcours. Il permet de demander un plus court chemin sans construire manuellement des jointures successives. La figure 1 montre cette répartition; les deux bases ne remplacent pas l’une l’autre.']),
('Chapitre 2 — Acteurs et besoins',['L’usager peut créer un compte, déclarer une perte et consulter uniquement ses propres déclarations. L’agent peut enregistrer un objet trouvé, examiner les candidats, confirmer ou rejeter une correspondance et documenter la restitution. L’administrateur consulte les indicateurs, l’audit et gère les rôles.','Le système doit permettre à l’IA de filtrer par catégorie et dates, puis de calculer un score texte, image, lieu et date. Elle ne décide pas de la restitution. La figure 2 présente les acteurs et fonctions principales.']),
('Chapitre 2 — Besoins fonctionnels par module',['Module usager : inscription avec courriel unique, authentification, création d’une déclaration avec description et lieu, consultation propriétaire. Module agent : enregistrement d’objet, recherche filtrée de l’inventaire, revue de suggestions, statut de correspondance, restitution.','Module administration : tableau de bord et consultation des journaux. Module IA : sélection des candidats admissibles, calcul des sous-scores et stockage des propositions. Module graphe : résolution de proximité et parcours. Les exigences servent de base aux routes API et aux cas d’utilisation décrits dans les diagrammes.']),
('Chapitre 2 — Exigences non fonctionnelles',['Sécurité : mots de passe bcrypt avec coût 12, JWT HS256 expirant après une heure, autorisations par rôle et propriété, rejet des clés d’injection. Test : suite pytest. Performance : comparaison explain sur les recherches ciblées; aucune latence de production n’est promise à partir d’un petit jeu local.','Disponibilité : le prototype dépend des services MongoDB et Neo4j locaux. Évolutivité : les collections et les index rendent les accès usuels explicites; une mesure de charge distribuée reste à faire. Maintenabilité : schémas validés, scripts séparés et génération déterministe. Ergonomie : Swagger sert de démonstrateur API; aucune interface graphique utilisateur n’est livrée.']),
('Chapitre 2 — Cas d’utilisation : déclarer une perte',['Acteur principal : usager authentifié. Précondition : le compte est actif et le jeton valide. Scénario nominal : l’usager transmet une description structurée, une date, un lieu et éventuellement des photos; l’API valide le corps, associe le propriétaire à partir du jeton, crée la déclaration, puis déclenche la recherche de candidats.','Alternatives : une valeur non conforme est rejetée; une photo absente entraîne une redistribution du poids image vers le texte; aucun candidat n’est retourné si la fenêtre de dates ou la catégorie ne convient pas. Postcondition : la déclaration existe et les propositions éventuelles sont persistées et journalisées.']),
('Chapitre 2 — Cas d’utilisation : objet trouvé et validation',['Acteur : agent. Précondition : authentification avec rôle agent. L’agent décrit l’objet, le lieu de découverte et le stockage. Le système le conserve, le relie à l’agent et lance la recherche inverse. Un candidat reste proposé jusqu’à la revue humaine.','En validation, l’agent confirme ou rejette une correspondance. Un rejet conserve la trace et ne supprime pas les données. Une confirmation met à jour le cycle métier; l’agent peut ensuite vérifier l’identité du demandeur conformément aux règles de l’établissement.']),
('Chapitre 2 — Cas d’utilisation : restitution',['Acteur : agent. Préconditions : correspondance confirmée, objet disponible, informations de remise recueillies. Le système ouvre une transaction MongoDB, écrit la restitution, met à jour le match et les statuts liés, puis valide l’ensemble.','Si une écriture échoue avant validation, la transaction est annulée. Après validation MongoDB, Neo4j reçoit la relation de restitution. Cette synchronisation inter-bases n’est pas une transaction distribuée; une stratégie de reprise est nécessaire en production.']),
('Chapitre 2 — Critères et diagrammes',['Tableau 1 résume les permissions : l’usager gère ses seules déclarations; l’agent gère les objets et les correspondances; l’administrateur consulte l’audit et les statistiques. Les routes appliquent également un contrôle propriétaire, ce qui évite de s’appuyer uniquement sur le rôle.','Les séquences d’authentification, de déclaration, d’objet trouvé et de restitution figurent dans les figures 3 à 6. La figure 7 montre les classes conceptuelles. Elles décrivent le prototype livré; les échanges entre bases, en particulier après commit de restitution, restent soumis à une éventuelle reprise.']),
('Chapitre 3 — Principes de conception',['Le modèle documentaire privilégie l’agrégat métier : une déclaration contient sa description, le lieu déclaré, les photos et son historique de statuts. Une modification du document rend le cycle de vie lisible sans requête de jointure. Les valeurs de référence stables, comme l’identifiant du déclarant, restent référencées.','La figure 8 expose les sept collections principales. Le modèle emploie les noms imposés : users, sites, lost_reports, found_items, matches, returns et audit_logs. Les règles de validation contrôlent les champs requis, les types et les valeurs autorisées.']),
('Chapitre 3 — Imbrication et références',['Le tableau 3 justifie les décisions. Dans users, contact est embarqué; dans sites, les lieux du site sont regroupés. Dans lost_reports et found_items, description, photos, lieu et historique sont embarqués car ils appartiennent au même objet métier.','Les références declarantId et trouvePar pointent vers users; lostReportId et foundItemId pointent vers les objets associés au match; matchId et agentId relient une restitution; userId relie l’audit. Cette stratégie évite de dupliquer des profils susceptibles de changer et soutient les accès dans les deux sens.']),
('Chapitre 3 — Schémas, contraintes et index',['Chaque collection est créée avec validation stricte JSON Schema. Les énumérations contrôlent rôles et statuts; les scores sont bornés. Les identifiants ObjectId sont générés une fois par le générateur de fixtures puis réutilisés dans les relations du graphe.','Le tableau 4 relie les index aux recherches qui les utilisent. Ils couvrent statut, catégorie, date, propriétaire, e-mail, texte et hash photo. L’index TTL conserve l’audit 365 jours; les index supplémentaires soutiennent Q09, Q11, Q16 et Q19–Q23.']),
('Chapitre 3 — Exemples documentaires',['Un document lost_reports rassemble le texte descriptif, catégorie, couleur, marque, datePerte, photos vectorisées, lieuPerte, declarantId et historiqueStatut. Un objet found_items emploie la dateTrouve, le lieuTrouve, l’emplacement de stockage et le statut.','Un match stocke scoreTexte, scoreImage, scoreGlobal, statut, dateCalcul et les références vers la perte et l’objet. Une restitution masque le numéro de pièce d’identité. Le journal contient action, adresse IP, horodatage et détail. Les exemples complets sont générés par les scripts plutôt que reproduits ici en totalité.']),
('Chapitre 3 — Modèle graphe Neo4j',['La figure 9 montre les nœuds Utilisateur, Site, Lieu, Categorie, Perte et ObjetTrouve. Les relations incluent A_DECLARE, A_ENREGISTRE, CORRESPOND_A, DE_CATEGORIE, PERDU_A, TROUVE_A, STOCKE_DANS, DANS_SITE, PROCHE_DE, RESTITUE_A et RECLAME.','Les contraintes d’unicité protègent les identifiants et codes de lieu. La proximité PROCHE_DE porte distance_m. Les relations du graphe facilitent parcours et analyses; MongoDB reste la source des états métier transactionnels.']),
('Chapitre 3 — Répartition et cohérence',['Les identifiants sont des chaînes hexadécimales côté graphe et ObjectId côté MongoDB. Le générateur commun garantit l’égalité de leur représentation. Le graphe ne copie que les propriétés utiles à ses parcours.','Les données sont produites par scripts/generate_seed.py à partir de scripts/data/seed.json. Les requêtes de vérification comparent les identifiants et contrôlent les références. Le chargement des données est déterministe; les opérations de démonstration sont rejouables.']),
('Chapitre 3 — Sécurité et matrice d’accès',['Les mots de passe sont hachés bcrypt; l’API ne renvoie pas passwordHash. Les jetons contiennent l’identité, le rôle et une expiration. Les routes d’usager filtrent à partir de l’identité du jeton plutôt qu’un identifiant brut fourni par le client.','Le tableau 5 synthétise les autorisations des dépendances FastAPI : l’usager est propriétaire de ses déclarations; l’inventaire est ouvert aux agents et administrateurs; les agents décident et restituent; audit, statistiques et rôles sont réservés aux administrateurs. Les clés d’injection sont rejetées et Cypher est paramétré.']),
('Chapitre 3 — Module de rapprochement',['Le filtrage retient la même catégorie et une date compatible dans les 60 jours. Le texte est vectorisé par TF-IDF après normalisation et suppression des mots vides français; la similarité cosinus forme scoreTexte.','La solution d’image disponible est un descripteur léger HSV et hachage perceptuel, non un réseau pré-entraîné. Les fixtures possèdent des vecteurs synthétiques catégoriels; ils vérifient le flux mais ne mesurent pas une vision réelle. Neo4j fournit scoreLieu (1 même lieu, 0,7 à un saut, 0,4 à deux sauts, sinon 0). Le score date décroît sur 30 jours.']),
('Chapitre 4 — Environnement et exécution',['Docker Engine n’était pas disponible. Conformément à l’alternative prévue, MongoDB 7.0.50 et Neo4j 5.26.35 ont été exécutés localement. Le jeu MongoDB est un replica set rs0 à un nœud pour permettre les transactions. Neo4j a fonctionné sous Java 25 avec avertissement de compatibilité; la documentation recommande Java 17 ou 21.','Le script run_all.sh génère les données, prépare les collections et index, insère les documents, puis exécute les requêtes MongoDB et Cypher. Deux exécutions antérieures et une exécution finale ont été lancées; la dernière sortie enregistrée est dans .tools/logs et les secrets restent dans .env ignoré.']),
('Chapitre 4 — Couverture MongoDB et Cypher',['Le tableau 6 reprend le contrôle généré par scripts/check_coverage.py. Il compte 25 requêtes MongoDB : cinq CRUD, quatre recherches, quatre requêtes imbriquées/tableaux, deux $lookup, trois agrégations, trois performances et quatre sécurité/journalisation. Six requêtes Cypher dépassent le minimum de cinq.','Chaque fiche Q01–Q25 associe besoin, cas d’utilisation, requête et sortie réelle de mongosh. Chaque fiche C01–C06 associe la requête et la sortie enregistrée de cypher-shell. Les PNG sont des rendus de texte terminal; ce ne sont pas des captures de Compass ou Neo4j Browser.']),
('Chapitre 4 — Index et mesures explain',['Le tableau 7 reprend les métriques réellement observées. Q19 : COLLSCAN examine 33 documents, renvoie 2; après index, IXSCAN examine 2 et renvoie 2. Q20 : COLLSCAN examine 25 et renvoie 1; IXSCAN examine 1 et renvoie 1. Q21 : COLLSCAN examine 60 et renvoie 3; IXSCAN examine 3 et renvoie 3.','Les temps locaux mesurés étaient respectivement 0/3 ms pour Q19, 0/1 ms pour Q20 et 1/1 ms pour Q21. Sur de petites collections, ces temps entiers dépendent du bruit système et ne démontrent pas un gain de latence stable. La réduction des documents examinés est la comparaison la plus interprétable.']),
('Chapitre 4 — Résultats des requêtes Cypher',['C01 recherche des candidats proches et utilise PROFILE. Sur cette exécution, le plan a rendu 20 lignes et comptabilisé 610 DbHits. C03 a repéré l’utilisateur de fixture ayant huit réclamations sur la fenêtre demandée. C05 a trouvé un chemin entre le lieu de perte et l’emplacement de stockage.','C02 suit les relations d’un objet; C04 agrège les pertes par lieu; C06 calcule un taux par catégorie. Les sorties sont enregistrées dans les fiches. La représentation tabulaire de cypher-shell ne reproduit pas le rendu visuel d’un graphe dans Neo4j Browser.']),
('Chapitre 4 — API et tests de sécurité',['L’API FastAPI expose inscription, connexion, déclarations, objets trouvés, décisions de correspondance, restitutions, statistiques et audit. Les mots de passe sont vérifiés avec bcrypt, le login applique une limite de débit et les réponses d’échec d’authentification restent uniformes.','La suite pytest a passé 13 tests : authentification, expiration, contrôle de rôle et de propriétaire, rejet d’injection, limitation et transaction avec rollback simulé. En plus, une requête HTTP réelle via TestClient s’est connectée au replica set MongoDB et à Neo4j; la restitution a validé l’écriture atomique des statuts/audit et les relations de graphe. Deux avertissements de dépendances de test subsistent.']),
('Chapitre 4 — Évaluation IA',['Le tableau 8 et ia/evaluation.json présentent les résultats sur 66 paires : 25 positives programmées et 41 négatives admissibles de même catégorie/date. Le lieu a été interrogé dans Neo4j. La précision est 0,379 au seuil 0,60, 0,417 à 0,70 et 0,641 à 0,80; le rappel vaut 1,00 pour les trois seuils.','Le résultat au seuil demandé de 0,70 est rapporté sans correction. Les vecteurs photo sont synthétiques et les paires positives proviennent de la construction des fixtures. Une validation sur des photos réelles, annotées indépendamment, reste indispensable avant tout déploiement.']),
('Chapitre 4 — Difficultés et limites',['Le manque de Docker a nécessité une installation locale des moteurs; le lancement et les requêtes ont alors été observés réellement. La version Java de l’hôte est plus récente que celles recommandées par Neo4j et produit un avertissement, même si les commandes exécutées aboutissent.','Les captures de résultats ont été générées à partir des sorties textuelles réelles. Les noms d’équipe restent à remplir. Les diagrammes sources et PNG ont été alignés sur le code et rendus en Mermaid. Les métriques de latence sur de petits volumes, le descripteur léger, l’absence d’interface et le besoin d’une reprise en cas de panne Neo4j après commit constituent des limites explicites.']),
('Conclusion générale',['Le projet livre un prototype cohérent autour de MongoDB et Neo4j, une API sécurisée, un module de rapprochement explicable, des données déterministes, 31 requêtes exécutées, des tests et des livrables de soutenance. Les index diminuent le nombre de documents examinés dans les trois mesures locales.','Les suites à donner sont l’évaluation avec de vraies photos et des annotations indépendantes, l’utilisation d’un environnement Java supporté, la reprise fiable des mises à jour Neo4j, une interface utilisateur, des mesures de charge et la revue finale des identités et références avec l’encadrant.']),
]
for title,body in pages: page(title,body)

heading('Bibliographie et webographie',1)
refs=[
('MongoDB — Installation Windows en archive ZIP, version 7.0','https://www.mongodb.com/docs/v7.0/tutorial/install-mongodb-on-windows-zip/'),
('MongoDB — cursor.explain()','https://www.mongodb.com/docs/v7.0/reference/method/cursor.explain/'),
('MongoDB — Explain Results','https://www.mongodb.com/docs/v7.0/reference/explain-results/'),
('MongoDB — JSON Schema Validation','https://www.mongodb.com/docs/v7.0/core/schema-validation/specify-json-schema/'),
('MongoDB — Transactions','https://www.mongodb.com/docs/v7.0/core/transactions/'),
('MongoDB — Compound Indexes','https://www.mongodb.com/docs/v7.0/core/indexes/index-types/index-compound/'),
('Neo4j — Deployment Center','https://neo4j.com/deployment-center/'),
('Neo4j — Query tuning, Cypher Manual 5','https://neo4j.com/docs/cypher-manual/5/planning-and-tuning/query-tuning/'),
('FastAPI — OAuth2 with Password and Bearer, JWT','https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/'),
('scikit-learn — TfidfVectorizer','https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html'),
('scikit-learn — Metrics: pairwise cosine similarity','https://scikit-learn.org/stable/modules/metrics.html'),
('Mermaid — Gantt diagrams','https://mermaid.js.org/syntax/gantt.html'),
('Mermaid CLI — project documentation','https://github.com/mermaid-js/mermaid-cli'),
]
for title,url in refs: para(f'{title}. {url}. Consulté le 11 décembre 2026.')
para('Les références ci-dessus sont les pages de documentation ouvertes pendant la réalisation. Aucune source bibliographique académique ou étude de marché non consultée n’est citée.')
doc.add_page_break()
heading('Annexe A — Reproductibilité',1); para('Préparer un fichier .env local à partir de .env.example, définir des secrets dédiés, démarrer les services MongoDB et Neo4j, puis lancer bash scripts/run_all.sh. Le fichier .env ne doit pas être distribué. Pour le mode Docker, utiliser docker compose up -d avant le script. Les fichiers de données sont générés depuis scripts/data/seed.json.');
heading('Annexe B — Requêtes et fiches',1); para('Les scripts complets figurent dans scripts/mongo et scripts/neo4j. Les résultats observés, la requête et l’explication sont archivés dans captures/Q01.md à Q25.md et captures/C01.md à C06.md. Les versions PNG sont des rendus des sorties enregistrées; les captures Compass/Browser peuvent être substituées avant soutenance.');
heading('Annexe C — Éléments à personnaliser',1); para('Compléter [ÉTABLISSEMENT], [FILIÈRE], [NOM A], [NOM B], [ENCADRANT] et le lien du dépôt. Réviser la bibliographie selon les consignes de l’établissement. Aucune identité n’a été inventée.');
doc.add_page_break(); heading('Annexe D — Fiches des requêtes exécutées',1)
para('Les fiches ci-dessous associent pour chaque requête le besoin, le cas d’utilisation, le code réellement exécuté, une sortie capturée et l’explication. Les images sont des rendus des sorties réelles de mongosh/cypher-shell; elles ne proviennent pas de Compass ni de Neo4j Browser. Les sorties intégrales sont aussi conservées en Markdown dans captures/.')
for path in sorted((ROOT/'captures').glob('[QC][0-9][0-9].md')):
    text=path.read_text(encoding='utf8'); isq=path.name.startswith('Q')
    code=re.search(r'```(?:javascript|cypher)\n(.*?)\n```',text,re.S)
    result=re.search(r'```text\n(.*?)\n```',text,re.S)
    if not code or not result: continue
    heading(path.stem+' — '+text.splitlines()[0].split('—',1)[-1].strip(),2)
    need=re.search(r'\*\*Cas d’utilisation :\*\* ([^\n]+)',text)
    if need: para(f'Cas d’utilisation : {need.group(1)}')
    p=doc.add_paragraph(); p.paragraph_format.line_spacing=1.0; p.paragraph_format.space_after=Pt(2)
    r=p.add_run(code.group(1)); r.font.name='Consolas'; r.font.size=Pt(7)
    exp=re.search(r'\*\*Explication(?: et index)?:\*\* ([^\n]+)',text)
    if exp: para(exp.group(1))
    img=ROOT/'captures'/f'{path.stem}.png'
    if img.exists():
        iw,ih=PILImage.open(img).size; scale=min(6.3/iw,3.3/ih)
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(img),width=Inches(iw*scale),height=Inches(ih*scale))
        cap=p.add_run(f'\nFigure {path.stem} — Résultat capturé depuis la sortie terminal enregistrée.'); cap.font.size=Pt(8)
    else:
        p=doc.add_paragraph(); r=p.add_run('\n'.join(result.group(1).splitlines()[:12])); r.font.name='Consolas'; r.font.size=Pt(7)
    doc.add_page_break()
heading('Annexe E — Exemples JSON par collection',1)
seed=json.loads((ROOT/'scripts/data/seed.json').read_text(encoding='utf8'))
def extjson(value):
    if isinstance(value,list): return [extjson(x) for x in value]
    if isinstance(value,dict):
        if '$oid' in value: return value['$oid']
        if '$date' in value: return value['$date']
        return {k:extjson(v) for k,v in value.items()}
    return value
for col in ['users','sites','lost_reports','found_items','matches','returns','audit_logs']:
    sample=extjson(seed[col][0])
    if col=='users': sample['passwordHash']='<hachage bcrypt coût 12 omis du rapport>'
    heading(f'Exemple {col}',2)
    p=doc.add_paragraph(); p.paragraph_format.line_spacing=1.0; p.paragraph_format.space_after=Pt(2)
    r=p.add_run(json.dumps(sample,ensure_ascii=False,indent=2)); r.font.name='Consolas'; r.font.size=Pt(7.5)
    para(f'Exemple représentatif de la fixture déterministe de {col}; les objets BSON spéciaux sont affichés sous forme lisible. Le hash utilisateur n’est pas divulgué dans le rapport.')
heading('Annexe F — Scripts exécutables',1)
para('Les versions ci-dessous sont les scripts complets remis avec le dépôt. Les sorties et la génération des données sont également reproductibles depuis les commandes du README.')
script_paths=['scripts/mongo/00_creation.js','scripts/mongo/donnees_test.js','scripts/mongo/requetes_metier.js','scripts/neo4j/01_schema.cypher','scripts/neo4j/02_donnees.cypher','scripts/neo4j/03_requetes.cypher']
for relative in script_paths:
    heading(relative,2)
    code=(ROOT/relative).read_text(encoding='utf8')
    p=doc.add_paragraph(); p.paragraph_format.line_spacing=1.0; p.paragraph_format.space_after=Pt(0)
    r=p.add_run('\n'.join(line for original in code.splitlines() for line in textwrap.wrap(original,width=140,break_long_words=False,break_on_hyphens=False) or ['']))
    r.font.name='Consolas'; r.font.size=Pt(6.5)
    doc.add_page_break()
doc.save(OUT/'rapport.docx')
print(f'DOCX généré : {OUT / "rapport.docx"}')
