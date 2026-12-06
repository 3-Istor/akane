# Mesure d'usage pour Akane : quelles fonctions servent vraiment ?

Date : 2026-12-02. Statut : recommandation, rien n'est implémenté.

## Question

Brian et quelques amis utilisent Akane. Le propriétaire veut savoir quelles fonctions sont utilisées, et si leur usage va avec la progression (rétention, mots solides). Contraintes : une poignée d'utilisateurs, vie privée entre amis, pas de service de plus à payer, pods endormis de 01:00 à 06:00, bloqueurs de pub.

## Verdict

Choisir l'option (d) : une table `events` dans notre PostgreSQL, alimentée par un petit endpoint `POST /api/events`, plus une page admin de lecture, plus quelques compteurs Prometheus pour l'exploitation. Aucun script tiers.

Raison décisive : la question qui compte (« est-ce que l'usage de X va avec plus de mots retenus ? ») se pose en jointure entre événements et tables `cards`, `review_logs`, `day_logs`. Un outil externe a sa propre base : on ne peut pas joindre sans exporter. En plus, avec un seul utilisateur régulier, un outil de statistiques « web » (pages vues, pays, navigateurs) n'apporte presque rien.

## Ce que dit le dépôt

- `AGENTS.md` : pas d'appel à un modèle, données dans PostgreSQL, pods sans état, pas de boucle ni timer en processus, aucun secret ni URL interne dans le bundle, accès contrôlé côté backend, nouvelle dépendance épinglée.
- `.claude/skills/using-cnp-services/SKILL.md` : `/metrics` ne sert que `http_server_request_duration_seconds` (méthode, route, statut). Pas de métrique métier ; on peut en ajouter avec `prometheus_client`, mais les valeurs de labels doivent venir d'un petit ensemble fixe (jamais un id ni un nom). Les logs sont du JSON sur stdout, conservés 14 jours par défaut (7, 14 ou 30), sans données personnelles. Donc logs et Prometheus conviennent à la santé du service, pas à l'analyse par utilisateur ni à la corrélation avec l'apprentissage.
- `backend/app/models.py` : on a déjà `review_logs` (note, durée, stabilité), `lookup_logs`, `answer_logs`, `story_reads`, `day_logs`, `achievements`, `profiles`. Plusieurs « usages » sont donc déjà mesurables sans rien ajouter (révisions, consultations du dictionnaire, histoires finies, jours complétés, succès). Il manque surtout ce qui ne laisse pas de trace métier : navigation, mode d'écoute, furigana, omikuji vu, changements de profil, erreurs.
- Identité : le jeton SSO arrive au backend (`reference/identity.md`) ; le backend connaît déjà `users.id`. Aucun identifiant de navigateur n'est nécessaire.

## Comparatif

Nota : les pages de documentation officielles de Plausible, PostHog et la page « tracker functions » d'Umami n'ont pas pu être ouvertes pendant cette recherche (demande de permission non accordée). Seule la page d'installation d'Umami a été lue. Le reste vient des résultats de recherche (titres et liens) et de connaissances générales : à revérifier avant toute décision d'adopter l'un d'eux.

### (a) Umami auto-hébergé

- Source lue : https://docs.umami.is/docs/install . Node.js 20.19 minimum (22 LTS recommandé), PostgreSQL 12.14 minimum, base en UTC. Variables obligatoires `DATABASE_URL` et `APP_SECRET`. Image `docker.umami.is/umami-software/umami:latest`, à utiliser avec sa propre base. Depuis la 3.5.0, le mot de passe par défaut doit être changé à la première connexion. Un chart Helm tiers (HelmForge) existe pour Kubernetes.
- Un seul conteneur Node plus PostgreSQL : c'est l'option externe la plus légère. Licence MIT (connaissance générale, non revérifiée ici).
- API d'événements : `umami.track(...)` côté navigateur et attributs `data-umami-event` ; envoi serveur possible via `/api/send`. Détails à confirmer sur https://docs.umami.is/docs/tracker-functions .
- Vie privée : sans cookie, pas d'identifiant personnel par défaut, mais l'identification d'un utilisateur existe (`identify`) et il faudrait y mettre `users.id`, sinon pas de corrélation.
- Sur CNP : il faudrait une seconde application dans le projet, avec sa propre base PostgreSQL (CloudNativePG, une instance par application) et sa propre exposition SSO. Il ne peut pas utiliser la base d'Akane sans y mêler ses tables ni ses migrations, ce qui est déconseillé. Coût : un pod, une base, un disque, une surveillance, des mises à jour de sécurité, et le réveil la nuit.
- Bloqueurs de pub : le script par défaut `script.js` est connu des listes de filtres. Contournement documenté (renommer le script, proxy côté serveur) sur https://docs.umami.is/docs/bypass-ad-blockers . Dans notre cas le proxy serait un chemin sous `/api/` : possible mais c'est du code et de la configuration en plus.
- Limite principale : pas de jointure avec nos tables d'apprentissage.

### (b) Plausible Community Edition

- Résultats de recherche : https://github.com/plausible/community-edition et https://github.com/plausible/hosting . Connaissance générale : il faut ClickHouse en plus de PostgreSQL, une machine avec plusieurs Go de RAM, licence AGPL. Les événements personnalisés existent, mais les propriétés sont limitées et l'identification d'un utilisateur est volontairement absente (modèle sans identifiant).
- Disproportionné pour quelques utilisateurs, et ClickHouse n'a pas de place sur CNP aujourd'hui. L'absence d'identité empêche la corrélation avec les mots retenus. À écarter.

### (c) PostHog

- Résultats de recherche : https://posthog.com/docs/self-host et https://posthog.com/docs/self-host/deploy/docker-compose . Connaissance générale : l'auto-hébergement « hobby » empile ClickHouse, Kafka, Redis, PostgreSQL et plusieurs services, avec une machine de l'ordre de 4 Go de RAM, et PostHog n'en assure pas le support à l'échelle. Très riche (entonnoirs, rétention, enregistrement de sessions) mais très lourd.
- Enregistrement de sessions et autocapture : contraire à l'esprit « entre amis » et à la vie privée voulue. À écarter.

### (d) Table maison + page admin + Prometheus et logs

- Aucun service à ajouter : même base, mêmes sauvegardes, mêmes migrations Alembic, même SSO.
- Aucun script tiers, donc rien à bloquer : l'envoi est un `fetch("/api/events")` en URL relative, même origine, avec `navigator.sendBeacon` pour la fermeture de page. Un bloqueur de pub ne filtre pas un appel de même origine vers un chemin neutre (on évite de nommer le chemin `analytics` ou `track`).
- Corrélation directe en SQL avec `cards`, `review_logs`, `day_logs`.
- Contrôle total de ce qui est collecté et de la durée de conservation.
- Coûts : on écrit les requêtes et la page nous-mêmes (une demi-journée à une journée) ; pas d'entonnoirs ni de cartes, ce qui est sans importance ici.

### Tableau de synthèse

| Critère | Umami | Plausible CE | PostHog | Table maison |
|---|---|---|---|---|
| Service en plus | 1 pod + 1 base | ClickHouse + PostgreSQL + app | ~6 services | aucun |
| Corrélation avec l'apprentissage | non (export) | non | export | oui, en SQL |
| Script tiers / bloqueurs | oui (contournable) | oui | oui | non |
| Données hors de notre base | oui | oui | oui | non |
| Effort initial | faible | moyen | élevé | moyen |
| Coût courant | moyen | élevé | élevé | quasi nul |

## Conception retenue

### Principe de collecte

1. Le backend est la source de vérité : tout ce qui est déjà un fait métier est déduit des tables existantes, sans événement dupliqué (révisions, consultations, histoires finies, jours complétés, succès). Les requêtes de la page admin lisent directement `review_logs`, `lookup_logs`, `story_reads`, `day_logs`, `achievements`.
2. Les événements ne servent donc qu'à ce que le backend ne voit pas. Deux sources : le front (via `POST /api/events`, lot de 1 à 20 événements) et quelques points du backend (erreurs, profil, omikuji) qui écrivent directement dans `events`.
3. L'identité vient du jeton SSO vérifié par `current_user` : jamais envoyée par le client. Si la personne n'est pas connectée, l'événement est refusé (401).
4. Liste blanche : le backend rejette (422) tout `name` qui n'est pas dans le catalogue ci-dessous, et tout `props` hors des clés autorisées pour ce nom, avec des valeurs courtes (chaîne de 40 caractères maximum, entiers, booléens). Cela empêche d'y glisser du texte libre, par erreur ou autrement.
5. Un échec d'enregistrement ne doit jamais gêner l'apprenant : le front ignore les erreurs, le backend répond 204 et ne lève pas d'exception si l'insertion échoue (il journalise un avertissement).
6. Pas d'horloge à boucle ni de tâche de fond (les pods dorment) : la purge se fait à l'écriture (voir rétention).

### Catalogue d'événements

Noms en `domaine.action`. Colonne « Source » : `table` signifie que la donnée existe déjà, `événement` qu'il faut l'émettre.

| Nom | Props autorisées | Source | Utilité |
|---|---|---|---|
| `session.start` | `kind` (`daily`, `placement`) | événement | séances démarrées, abandons (début sans fin) |
| `session.end` | `completed` (bool), `duration_s` (int, arrondi à 5 s), `cards` (int) | événement | durée réelle d'une séance de 15 minutes |
| `card.reveal` | `kind` (`meaning`, `reading`) | événement | la carte est-elle retournée avant d'essayer ? |
| `card.rate` | `rating` (1 à 4), `kind` | table `review_logs` | usage et réussite (pas de doublon) |
| `reading.answer` | `verdict` | table `answer_logs` | saisie des lectures |
| `audio.play` | `source` (`card`, `story`), `ok` (bool) | événement | prêt pour quand l'audio arrivera ; mesure aussi les échecs de lecture |
| `story.open` | `story` (slug), `level` | événement | histoires ouvertes vs finies |
| `story.finish` | `story` | table `story_reads` | histoires finies |
| `story.listen_mode` | `on` (bool) | événement | mode écoute, quand il existera |
| `furigana.tap` | `scope` (`word`, `all`), `state` (`show`, `hide`) | événement | furigana : aide ou béquille ? |
| `lookup` | `kind`, `from` (`story`, `card`) | table `lookup_logs` | consultations du dictionnaire |
| `omikuji.open` | aucune | événement | le rituel de fin est-il atteint et ouvert ? |
| `profile.change` | `field` (`character`, `bandana`, `accessory`, `background`, `nickname`) | événement backend | la personnalisation est-elle utilisée ? (jamais la valeur du pseudo) |
| `achievement.unlock` | `key` | table `achievements` | succès débloqués |
| `nav.tab` | `to` (`home`, `stories`, `progress`, `profile`, `pitfalls`), `from` | événement | navigation par onglet |
| `settings.change` | `field` (`new_per_day`, `reading_per_day`) | événement backend | réglages |
| `error.client` | `where` (écran), `kind` (`network`, `render`, `http_4xx`, `http_5xx`) | événement | erreurs vues par l'apprenant ; jamais de message ni de trace |

Volume estimé : environ 100 à 200 événements par personne et par jour, soit moins de 1 000 lignes par jour pour cinq utilisateurs. Négligeable pour PostgreSQL (disque de 1 Gi) : environ 100 octets utiles par ligne, soit de l'ordre de 35 Mo par an, index compris, bien en dessous de ce qui poserait problème.

### Schéma

```sql
CREATE TABLE events (
    id         bigserial PRIMARY KEY,
    user_id    integer NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       varchar(40) NOT NULL,
    props      jsonb NOT NULL DEFAULT '{}'::jsonb,
    at         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_events_user_id_at ON events (user_id, at);
CREATE INDEX ix_events_name_at    ON events (name, at);
```

Choix :

- `ON DELETE CASCADE` : si un compte est supprimé, ses événements partent avec.
- Pas d'adresse IP, pas d'agent utilisateur, pas de langue, pas de taille d'écran, pas de référent. Rien qui puisse servir d'empreinte.
- Pas de `session_id` côté client. Une « séance » se reconstruit en SQL (événements d'un utilisateur séparés de moins de 30 minutes), ou avec `session.start` et `session.end`.
- Pas de colonne `day` : le jour d'apprentissage est calculé avec `services/days.py` pour rester cohérent avec `day_logs` (fuseau Europe/Paris).
- Migration Alembic additive (nouvelle table), donc compatible avec la version précédente du code pendant une mise en production. Respecter `.claude/rules/migrations.md`.
- Un modèle `Event` dans `models.py`, un service `services/events.py` (catalogue, validation, insertion, purge), un routeur `routers/events.py` (mince), schémas dans `schemas/`.
- Chaque nouvel endpoint a son test `TestClient` : refus d'un nom inconnu, refus d'une prop inconnue, refus sans identité, insertion correcte, purge.

### Rétention

- Événements bruts : 180 jours. Suffisant pour comparer des semaines sur un semestre.
- Purge à l'écriture : environ une fois sur 200 insertions, le service exécute `DELETE FROM events WHERE at < now() - interval '180 days'` (suppression bornée à quelques milliers de lignes). Pas de timer ni de tâche planifiée dans le pod.
- Agrégats : si on veut garder plus longtemps, une table `event_weekly(user_id, week, name, n)` remplie au moment de la purge. À ne faire que si le besoin apparaît.
- `review_logs`, `lookup_logs`, `story_reads`, `day_logs`, `achievements` ne sont pas concernés : ce sont des données d'apprentissage, gardées tant que le compte existe.
- Sauvegardes : les événements sont dans la base, donc dans les sauvegardes de la plateforme (7 jours par défaut si activées).

### Répondre aux deux questions

Page `/admin/usage` (écran React) alimentée par `GET /api/admin/usage?weeks=12`. Accès réservé : le backend vérifie le groupe `project-admins` dans le jeton (voir `reference/identity.md`) ; masquer le lien dans React ne suffit pas. Retourne des agrégats uniquement, jamais la liste brute des événements d'une personne.

1. « Cette fonction est-elle utilisée ? » Tableau, une ligne par fonction, colonnes : nombre d'événements sur 7 jours, personnes distinctes sur 7 jours, personnes distinctes sur 28 jours, dernière utilisation, et une mini-courbe par semaine sur 12 semaines. Une fonction avec 0 personne sur 28 jours est marquée « dormante » : candidate à la suppression ou à une meilleure mise en avant. Les fonctions sont définies par un regroupement de noms (par exemple « furigana » = `furigana.tap`, « dictionnaire » = `lookup`).
2. « Cela va-t-il avec la progression ? » Pour chaque personne et chaque semaine : `usage` (nombre d'utilisations de la fonction ou booléen « a utilisé ») et `progrès` (mots solides gagnés dans la semaine : cartes vérifiées avec stabilité de 21 jours ou plus à la fin de la semaine, moins celles de la semaine précédente ; et taux de rétention : part de notes au moins « bien » parmi les révisions de cartes déjà vues, issu de `review_logs`). La requête fait une jointure `events` x `review_logs` x `cards` par `(user_id, semaine)`.
   - Affichage : par fonction, deux moyennes de mots solides gagnés par semaine, « semaines avec usage » contre « semaines sans usage », et l'écart. Un point de repère : le nombre de semaines-personnes dans chaque groupe.
   - Avec 5 personnes, une corrélation est un indice, pas une preuve : afficher l'effectif en toutes lettres, ne pas calculer de p-valeur, ne pas parler de causalité. Les gens qui utilisent plus de fonctions sont aussi ceux qui sont plus assidus : comparer aussi à l'assiduité (nombre de jours complétés dans la semaine, `day_logs`) pour ne pas confondre les deux.
   - La page est faite pour le propriétaire, pour décider quoi améliorer ou retirer ; pas pour classer les personnes entre elles (pas de classement, conformément à l'esprit de l'application).

### Exploitation : Prometheus et logs

À utiliser pour la santé, pas pour l'usage :

- Un compteur `akane_events_total{name}` (le nom vient du catalogue fermé ci-dessus : ensemble fixe, conforme à la règle sur les labels) et `akane_events_rejected_total{reason}`. Aucun `user_id` en label.
- Les erreurs côté client (`error.client`) apparaissent aussi en logs JSON via `logger.warning("client error", extra={"where": ..., "kind": ...})`, sans donnée personnelle, avec le `trace_id` déjà fourni.
- Les métriques existantes (`http_server_request_duration_seconds`) donnent déjà les routes les plus appelées : c'est un indicateur grossier d'usage gratuit.

## Vie privée entre amis

- Transparence : une ligne dans l'écran Profil (« Akane compte quelques usages anonymisés pour s'améliorer ; rien ne quitte le serveur ») et une page ou un paragraphe qui liste les événements du catalogue. Le catalogue en code fait foi.
- Chaque personne peut voir ses propres événements (`GET /api/me/events`) et les supprimer (`DELETE /api/me/events`). Facile, utile pour la confiance, et utile en cas de demande RGPD.
- Les agrégats de la page admin n'affichent pas les noms par défaut : « Personne A, B, C » ; l'association nom et identifiant reste possible en base mais n'est pas mise en avant. À discuter avec les amis concernés.
- Pas de contenu : jamais ce que la personne a tapé (réponses de lecture, pseudo), jamais le mot précis d'une carte en événement (il est déjà dans `review_logs` pour l'apprentissage), jamais de message d'erreur brut.

## À éviter

- Aucun script, pixel, police, CDN ou service de mesure tiers. Pas de Google Analytics, pas de PostHog cloud, pas de Sentry cloud avec capture de session.
- Aucune empreinte (fingerprinting) : pas de canvas, pas de liste de polices, pas de taille d'écran, pas de combinaison agent + IP + langue, pas d'identifiant persistant en `localStorage` ou en cookie.
- Pas d'enregistrement de session, pas de heatmap, pas d'autocapture de clics ou de saisies.
- Pas de géolocalisation, pas de stockage d'IP (même hachée).
- Pas de streak, de points ni de classement dérivés de ces données : Akane n'en a pas, et ce n'est pas le but.
- Pas de nouvel appel à un modèle : tout est calculé en SQL.
- Pas de timer ni de boucle d'agrégation dans le pod (les pods dorment de 01:00 à 06:00).
- Pas de valeur libre dans `props`, pas d'identifiant utilisateur ni de pseudo en label Prometheus.
- Pas de dépendance de plus : `fetch` et `navigator.sendBeacon` suffisent.

## Plan de mise en oeuvre

1. Ticket (le tracker n'existe pas encore : fournir le texte du ticket au propriétaire), branche depuis `main`, relire les PR ouvertes qui touchent `models.py`, `main.py`.
2. Migration `events`, modèle, service avec catalogue et purge, routeur `POST /api/events`, tests.
3. Côté front : un petit module `lib/track.js` (file d'attente, envoi groupé, `sendBeacon`), appelé depuis `Session`, `ReviewCard`, `Story`, `Profile`, `Home` et le routeur d'onglets. Test Vitest du module (liste blanche côté client aussi).
4. `GET /api/admin/usage` (agrégats SQL) et écran admin. Test d'accès : 403 hors `project-admins`.
5. Compteurs Prometheus. Mise à jour de `docs/roadmap.md` et de `AGENTS.md` (nouvelle commande ou convention : « tout nouvel événement s'ajoute au catalogue de `services/events.py` »).
6. `make check`, PR.

Premier jalon utile en une demi-journée : les requêtes SQL sur les tables existantes (révisions, consultations, histoires, jours, succès) en lecture seule, avant même d'ajouter la table `events`. Cela répond déjà à la moitié de la question.

## Sources

- https://docs.umami.is/docs/install (lue)
- https://docs.umami.is/docs/tracker-functions (non ouverte, résultat de recherche)
- https://docs.umami.is/docs/bypass-ad-blockers (non ouverte, résultat de recherche)
- https://github.com/plausible/community-edition (non ouverte, résultat de recherche)
- https://posthog.com/docs/self-host (non ouverte, résultat de recherche)
- Dépôt : `AGENTS.md`, `.claude/skills/using-cnp-services/SKILL.md`, `.claude/skills/using-cnp-services/reference/identity.md`, `backend/app/models.py`, `backend/app/telemetry.py`
