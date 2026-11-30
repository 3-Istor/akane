# 0004. Émetteur OIDC par défaut dans config.py

Date : 2026-11-30

## Contexte

Le backend lit l'identité de l'utilisateur dans le jeton fourni par le SSO de la plateforme. Il lui faut l'URL de l'émetteur (le realm Keycloak). La fournir par variable d'environnement demanderait de modifier `deploy/`, un dossier que la plateforme gère.

## Décision

`oidc_issuer` vaut par défaut `https://auth.3istor.com/realms/akane` dans `backend/app/config.py`. La variable d'environnement `OIDC_ISSUER` le remplace quand elle est définie.

## Raison

Ne pas toucher aux fichiers de déploiement gérés par la plateforme. L'URL n'est pas un secret.

## Conséquences

- En production, rien à configurer.
- Un autre realm (test, amis plus tard) se règle avec `OIDC_ISSUER`, sans changer le code.
