# Objets perdus et trouvés — campus universitaire

Projet pédagogique bilingue? Non: tous les livrables métier sont en français. MongoDB est la source de vérité; Neo4j sert aux liens de proximité et de parcours.

## Démarrage

Copier `.env.example` vers `.env`, remplacer les valeurs génériques par des secrets locaux, démarrer `docker compose up -d`, puis exécuter `bash scripts/run_all.sh`. `DEMO_PASSWORD` doit contenir au moins dix caractères; il est haché bcrypt coût 12 au moment de générer les données et n'est pas écrit dans le dépôt. Comptes fictifs : `personne1@campus.example.com` à `personne25@campus.example.com`. Les comptes sont réservés à la démonstration locale.

## Contenu

- `scripts/mongo`: validation, index, jeu déterministe, 25 exemples métiers.
- `scripts/neo4j`: contraintes, graphe de démo et 6 requêtes Cypher.
- `api`: routes FastAPI, contrôles d'accès, audit et tests.
- `ia`: score TF-IDF, descripteur image léger et évaluation étiquetée synthétique.
- `diagrammes`: sources et images de référence.
- `rapport/rapport.pdf` et `rapport/rapport.docx`: rapport complet.
- `presentation/soutenance.pptx`: 15 diapositives et notes d'orateur.
- `captures`: fiches Markdown et aperçus des sorties réelles `mongosh`/`cypher-shell`.

## Lancer et vérifier

Après avoir préparé `.env` et démarré MongoDB 7 et Neo4j 5, exécuter `bash scripts/run_all.sh`. Le script attend les deux bases, produit les données déterministes depuis une source commune et lance les requêtes. `python scripts/check_coverage.py` vérifie les minima; `python scripts/verify_data.py` contrôle les volumes, rôles, photos, références et identifiants MongoDB/Neo4j. Pour les tests API et IA : `pytest api/tests ia/tests -q`.

Docker Compose est fourni; si Docker Engine est indisponible, les moteurs peuvent être lancés localement. Neo4j 5 doit utiliser une version de Java prise en charge (17 ou 21).

Les diagrammes Mermaid se modifient dans `diagrammes/src` et leurs PNG sont rendus avec le [Mermaid CLI](https://github.com/mermaid-js/mermaid-cli). Le Gantt affiche la fenêtre des horodatages observés des livrables du 11 décembre 2026; la répartition A/B reprend le plan du sujet.

## Sécurité

Les identifiants de démonstration sont les adresses de test indiquées ci-dessus; leur secret local est défini uniquement dans `.env`. Ne jamais committer ce fichier.
