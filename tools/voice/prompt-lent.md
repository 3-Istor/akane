Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : générer la variante lente de l'audio d'Akane (les mots et les phrases des histoires, dits plus lentement par VOICEVOX lui-même) sur le GPU, puis l'apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant. Pars de `main` s'il contient `tools/voice/prompt-lent.md`, sinon de la branche `lecteur` (pas encore fusionnée).
- Dans le lecteur d'histoires, Brian choisit la vitesse de la voix (×0,75, ×1, ×1,25, ×1,5). À ×0,75, l'appli étire le fichier normal, ce qui sonne moins bien. Si un fichier lent existe, elle le joue à la place : la voix reste naturelle.
- L'outil existe déjà : `tools/voice/akane_voice.py`. Lis d'abord `tools/voice/README.md` en entier (section « Variante lente »). `build --slow` ne produit que les mots et les phrases d'histoires, avec `speedScale` 0.72, un silence final de 0.3 s et des pauses entre groupes un peu plus longues (`pauseLengthScale` 1.4, si le moteur le connaît). Il écrit dans `<out>/slow/` : `words/<slug>.m4a`, `stories/<histoire>/NN.m4a`, `manifest.json` et `index.json` (ce que l'appli lit).
- Même voix que le reste de l'appli : **四国めたん, style ノーマル** (identifiant de style 2 dans VOICEVOX 0.26.2 ; vérifie-le avec la commande `speakers`).

## Étapes

1. Prérequis NixOS. `docker run --gpus all` ou `--device nvidia.com/gpu=all` exige `hardware.nvidia-container-toolkit.enable = true;` dans la configuration.
   - Si ce n'est pas activé, ne modifie pas la configuration système toi-même. Dis à Brian la ligne à ajouter et la commande `sudo nixos-rebuild switch`, puis attends.
   - Pour ffmpeg et Python : `nix-shell -p ffmpeg python3`. ffmpeg est indispensable : l'appli ne lit que les `.m4a`.
2. Lancer le moteur, en local uniquement :
   `docker run --rm -d --name voicevox --device nvidia.com/gpu=all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   Si `--device` n'est pas reconnu, essaie `--gpus all`. Attends que `curl -s 127.0.0.1:50021/version` réponde.
3. Vérifier la voix : `python3 tools/voice/akane_voice.py speakers`. Repère l'identifiant de style de 四国めたん ノーマル.
4. Partir de l'audio déjà versionné (le manifeste normal donne la vitesse de référence) : `cp -r frontend/public/audio ~/akane-audio`.
5. Essai rapide : `python3 tools/voice/akane_voice.py build --slow --style <id> --out ~/akane-audio --only stories --limit 5`. Écoute `~/akane-audio/slow/stories/*/01.m4a` à côté du fichier normal : la voix doit être plus lente mais naturelle, sans hachure. Si c'est trop lent ou trop rapide, ajuste avec `--speed` (entre 0.68 et 0.8) et note la valeur retenue.
6. Générer tout, de préférence la nuit : `python3 tools/voice/akane_voice.py build --slow --style <id> --out ~/akane-audio --workers 2` (ajoute `--speed` si tu l'as changée). Relance la même commande en cas d'erreurs : elle reprend.
7. Écouter une dizaine de fichiers pris au hasard (mots et phrases), en suivant le texte du manifeste. Note toute lecture fausse. Ne corrige pas le contenu toi-même, liste les problèmes pour Brian.
8. Contrôler le résultat :
   - `~/akane-audio/slow/index.json` existe, son `ratio` est entre 0.7 et 0.85, il liste environ 700 mots et les 24 histoires ;
   - aucune erreur restante ;
   - la taille de `slow/` (`du -sh`) est notée.
9. Apporter l'audio au dépôt :
   - Crée une branche `audio-lent` depuis la branche de départ (`main` ou `lecteur`).
   - Copie `~/akane-audio/slow/` dans `frontend/public/audio/slow/` (avec `manifest.json` et `index.json`), puis lance `python3 tools/voice/make_index.py` : il réécrit aussi `slow/index.json`. Vérifie que `stories.json` et `words.json` n'ont pas changé (`git diff --stat`).
   - Dans `frontend/public/audio/CREDITS.md`, ajoute une ligne : la variante lente, même voix, même moteur, la vitesse, la date.
   - Commit avec un message clair. Pousse la branche et ouvre une pull request vers la branche de départ intitulée « Audio : variante lente des mots et des histoires (四国めたん) ». Mets dans la description les chiffres de l'étape 8 et la liste de l'étape 7.
   - Ne modifie AUCUN autre fichier du dépôt.
10. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- la vitesse retenue, le ratio, le nombre de fichiers et la taille ;
- les lectures douteuses entendues à l'étape 7 ;
- tout problème rencontré.
