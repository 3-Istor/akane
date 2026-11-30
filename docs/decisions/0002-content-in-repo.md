# 0002. Contenu en JSON dans le dépôt, chargé par backend/migrate

Date : 2026-11-30

## Contexte

Le vocabulaire et les histoires doivent être faciles à écrire, à relire et à corriger, sans interface d'administration.

## Décision

Le contenu vit dans `backend/content/words/*.json` et `backend/content/stories/*.json`. Le script `backend/migrate` lance Alembic, puis `python -m app.content.sync`, qui valide les fichiers et fait un upsert par `slug`, sans jamais supprimer.

## Raison

Un fichier JSON se versionne, se relit dans une PR et se produit facilement dans une session Claude. La plateforme lance déjà `backend/migrate` avant chaque release : le contenu est donc à jour à chaque mise en ligne, sans mécanisme de plus. Les pods sont sans état, donc rien d'autre ne pourrait porter ce contenu.

## Conséquences

- Ajouter du contenu = un commit, un tag, une release.
- La synchronisation est répétable. Un mot retiré des fichiers reste en base (les cartes qui le référencent restent valides).
- Les règles de validation sont dans `backend/content/README.md` et `backend/app/content/schema.py`.
