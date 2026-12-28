# Compte rendu final

## Livrables

- Le dépôt contient les scripts MongoDB et Neo4j, les données déterministes, l’API FastAPI, le module IA, les tests, 13 diagrammes (sources et PNG), les 31 fiches de requêtes, le rapport, la présentation et `fiche_questions.md`.
- `rapport/rapport.pdf` et `rapport/rapport.docx` sont le rapport complet avec annexes. Le corps, préliminaires et conclusion jusqu’à la bibliographie comprise, occupe 36 pages; les annexes suivent.
- `presentation/soutenance.pptx` contient 16 diapositives et des notes orateur réparties sur environ 15 minutes; `presentation/soutenance.pdf` est le rendu PDF.
- `objets-perdus-nosql.zip` est l’archive du dépôt, sans `.env` ni fichiers internes d’exécution.

## Vérifications réellement exécutées

- MongoDB 7.0.50 et Neo4j 5.26.35 ont exécuté `scripts/run_all.sh`. Les 25 requêtes MongoDB et 6 Cypher ont rendu des résultats; le contrôle final a trouvé 25 utilisateurs, 30 pertes, 33 objets trouvés, 25 correspondances et 8 restitutions, sans références MongoDB orphelines. Identifiants de seed présents dans Neo4j.
- `scripts/check_coverage.py` a confirmé les 25 requêtes MongoDB et 6 Cypher ainsi que les minima du sujet. Les explain observés sont Q19 : 33→2 documents examinés, Q20 : 25→1, Q21 : 60→3.
- `pytest api/tests ia/tests -q` : 13 tests réussis. Un parcours API réel sur les deux bases locales a aussi validé l’enregistrement transactionnel d’une restitution et les mises à jour d’audit et du graphe.
- `ia/evaluation.py` a mesuré 66 paires synthétiques (25 positives, 41 négatives). Au seuil 0,70 : précision 0,417 et rappel 1,00; les seuils 0,60 et 0,80 ont aussi été mesurés.
- Les fiches de résultats proviennent des sorties réelles de `mongosh` et `cypher-shell`. Les diagrammes ont été réalignés sur les sources et rendus en PNG; le rapport et le diaporama ont été régénérés.

## Limites et éléments à compléter

- Docker Engine n’était pas disponible : les moteurs ont été exécutés localement. Neo4j a fonctionné sous Java 25 avec un avertissement de compatibilité (Java 17 ou 21 recommandé).
- Le descripteur d’image est le repli HSV/hash, et les vecteurs d’image des fixtures sont synthétiques; le score ne représente pas une performance de vision réelle. L’agent conserve la décision finale.
- Les fiches Q/C sont rendues depuis les résultats réels du terminal, pas depuis Compass ou Neo4j Browser. Remplacer par des captures d’interface si elles sont exigées.
- Compléter les noms, l’établissement, la filière, l’encadrant et le lien du dépôt sur la page de garde/présentation; relire la bibliographie avec l’encadrant.
