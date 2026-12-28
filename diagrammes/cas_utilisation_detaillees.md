# Cas d’utilisation détaillés

Les cas décrits ci-dessous correspondent aux routes présentes dans `api/main.py`. La décision de correspondance appartient à l’agent. Les notifications sont simulées par un événement d’audit; aucun service e-mail/SMS n’est intégré.

## CU-01 — Déclarer une perte

- **Acteur :** usager authentifié.
- **Préconditions :** compte actif, rôle `usager`, jeton JWT valide.
- **Scénario nominal :** l’usager fournit la description, la catégorie, la date, le lieu et éventuellement des photos. L’API valide les champs, récupère l’identifiant du propriétaire depuis le jeton, crée le document `lost_reports`, puis cherche et stocke les propositions admissibles.
- **Alternatives :** données invalides → réponse de validation; catégorie/date sans candidat admissible → déclaration créée sans proposition; photo absente → le poids du score image est redistribué vers le texte.
- **Postconditions :** déclaration persistée, propriétaire attribué par le serveur et résultats éventuels stockés dans MongoDB et le graphe.

## CU-02 — Enregistrer un objet trouvé

- **Acteur :** agent authentifié.
- **Préconditions :** compte actif, rôle `agent`, jeton valide.
- **Scénario nominal :** l’agent renseigne la description, la date de découverte, le site, le lieu et le stockage. L’API valide les champs, écrit `found_items`, synchronise les nœuds/relations utiles dans Neo4j et recherche les déclarations compatibles.
- **Alternatives :** données non valides → rejet sans écriture; aucun candidat admissible → objet laissé en stock et enregistré sans match.
- **Postconditions :** objet en stock, acteur rattaché et candidats éventuels enregistrés.

## CU-03 — Valider une correspondance

- **Acteur :** agent authentifié.
- **Préconditions :** correspondance existante, rôle `agent`.
- **Scénario nominal :** l’agent examine l’objet et la déclaration liés, puis envoie `confirmee` ou `rejetee` à `PATCH /correspondances/{id}`. L’API met à jour le match et la relation `CORRESPOND_A`.
- **Alternatives :** identifiant mal formé ou match absent → erreur; valeur de décision non permise → validation rejetée.
- **Postconditions :** statut synchronisé dans MongoDB et Neo4j. La décision n’est pas prise automatiquement par le score.

## CU-04 — Enregistrer une restitution

- **Acteur :** agent authentifié.
- **Préconditions :** match confirmé, rôle `agent`, jeu MongoDB en replica set.
- **Scénario nominal :** l’agent soumet le match et le numéro de pièce masqué. MongoDB ouvre une transaction, ajoute `returns`, actualise le match, la perte et l’objet, puis ajoute l’audit. Après commit, l’API synchronise la relation de restitution dans Neo4j.
- **Alternatives :** une écriture transactionnelle échoue → rollback; la synchronisation Neo4j échoue après commit → les données MongoDB restent la source de vérité et une reprise est nécessaire.
- **Postconditions :** restitution et audit enregistrés atomiquement dans MongoDB; relation de graphe synchronisée si le service Neo4j répond.
