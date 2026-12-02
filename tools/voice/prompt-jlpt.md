Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : générer l'audio des items d'écoute du « cap JLPT » d'Akane avec VOICEVOX sur le GPU, puis l'apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant. Pars de `main` s'il contient `tools/voice/prompt-jlpt.md`, sinon de la branche `jlpt` (pas encore fusionnée).
- Les scripts d'écoute sont dans `backend/content/jlpt/listening/*.json` (12 pour commencer, N5 et N4). Chaque item a un `id`, un `type` (`immediate_response` : une phrase à laquelle répondre ; `key_points` : un petit message suivi d'une question écrite), un `script` (liste de phrases), la question et les choix. Les items sont originaux.
- L'outil de génération existe déjà : `tools/voice/akane_voice.py`. Lis d'abord `tools/voice/README.md` en entier. Il utilise la bibliothèque standard Python, ffmpeg s'il est présent (sortie AAC `.m4a`), reprend là où il s'est arrêté et écrit `manifest.json`.
- `--only jlpt` ne produit que ces fichiers : `jlpt/<id>.m4a`, les phrases du script lues à la suite.
- Même voix que le reste de l'appli : **四国めたん, style ノーマル** (identifiant de style 2 dans VOICEVOX 0.26.2 ; vérifie-le avec la commande `speakers`), même vitesse 0.95. Une seule voix : les items mesurent la compréhension de cette voix, pas la variété de voix de l'examen.

## Étapes

1. Prérequis NixOS. `docker run --gpus all` ou `--device nvidia.com/gpu=all` exige `hardware.nvidia-container-toolkit.enable = true;` dans la configuration.
   - Si ce n'est pas activé, ne modifie pas la configuration système toi-même. Dis à Brian la ligne à ajouter et la commande `sudo nixos-rebuild switch`, puis attends.
   - Pour ffmpeg et Python : `nix-shell -p ffmpeg python3`.
2. Lancer le moteur, en local uniquement :
   `docker run --rm -d --name voicevox --device nvidia.com/gpu=all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   Si `--device` n'est pas reconnu, essaie `--gpus all`. Attends que `curl -s 127.0.0.1:50021/version` réponde.
3. Vérifier la voix : `python3 tools/voice/akane_voice.py speakers`. Repère l'identifiant de style de 四国めたん ノーマル.
4. Partir de l'audio déjà versionné, pour que le manifeste garde les autres fichiers : `cp -r frontend/public/audio ~/akane-audio`.
5. Générer : `python3 tools/voice/akane_voice.py build --style <id> --out ~/akane-audio --only jlpt --workers 2`. Relance la même commande en cas d'erreurs : elle reprend.
6. Écouter chaque fichier de `~/akane-audio/jlpt/` (12 fichiers, `mpv` ou `ffplay`), en suivant le texte du script. Note toute lecture fausse (kanji lu de travers, accent qui change le sens, nombre ou heure mal dit). Une erreur de lecture fausserait l'item : ne corrige pas le texte japonais toi-même, liste les problèmes pour Brian.
7. Contrôler le résultat :
   - `manifest.json` contient les entrées `jlpt/...` et toujours les mots, exemples et histoires ;
   - 12 fichiers dans `jlpt/` ;
   - aucune erreur restante ;
   - la taille de `jlpt/` (`du -sh`) est notée.
8. Apporter l'audio au dépôt :
   - Crée une branche `audio-jlpt` depuis la branche de départ (`main` ou `jlpt`, voir plus haut).
   - Copie `~/akane-audio/jlpt/` dans `frontend/public/audio/jlpt/` et remplace `frontend/public/audio/manifest.json`.
   - Dans `frontend/public/audio/CREDITS.md`, ajoute une ligne : les items d'écoute JLPT, même voix, même moteur, la date.
   - Commit avec un message clair. Pousse la branche et ouvre une pull request vers la branche de départ intitulée « Audio : écoute du cap JLPT (四国めたん) ». Mets dans la description les chiffres de l'étape 7 et la liste de l'étape 6.
   - Ne modifie AUCUN autre fichier du dépôt. L'intégration dans l'appli (les items d'écoute sont marqués « bientôt ») est faite à part.
9. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- le nombre de fichiers et la taille ;
- les lectures douteuses entendues à l'étape 6 ;
- tout problème rencontré.
