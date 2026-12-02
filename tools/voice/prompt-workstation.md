Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : générer l'audio japonais d'Akane avec VOICEVOX sur le GPU, puis l'apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant, sur `main`.
- Akane est une appli d'apprentissage du japonais. Les mots sont dans `backend/content/words/*.json` (environ 706, avec un exemple chacun). Les histoires sont dans `backend/content/stories/*.json` (24).
- L'outil de génération existe déjà : `tools/voice/akane_voice.py`. Lis d'abord `tools/voice/README.md` en entier. Il utilise la bibliothèque standard Python, ffmpeg s'il est présent (sortie AAC `.m4a`), reprend là où il s'est arrêté et écrit `manifest.json`.
- Voix choisie par Brian pour cette première version : **四国めたん, style ノーマル** (identifiant de style 2 dans VOICEVOX ; vérifie-le avec la commande `speakers`, les identifiants peuvent changer selon la version du moteur).

## Étapes

1. Prérequis NixOS. `docker run --gpus all` ou `--device nvidia.com/gpu=all` exige `hardware.nvidia-container-toolkit.enable = true;` dans la configuration.
   - Si ce n'est pas activé, ne modifie pas la configuration système toi-même. Dis à Brian la ligne à ajouter et la commande `sudo nixos-rebuild switch`, puis attends.
   - Pour ffmpeg et Python : `nix-shell -p ffmpeg python3`.
2. Lancer le moteur, en local uniquement :
   `docker run --rm -d --name voicevox --device nvidia.com/gpu=all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   Si `--device` n'est pas reconnu, essaie `--gpus all`. Attends que `curl -s 127.0.0.1:50021/version` réponde.
3. Vérifier la voix : `python3 tools/voice/akane_voice.py speakers`. Repère l'identifiant de style de 四国めたん ノーマル.
4. Faire un essai : `python3 tools/voice/akane_voice.py build --style <id> --out /tmp/akane-audio-test --limit 10`. Écoute deux fichiers ou fais écouter à Brian (`mpv` ou `ffplay`). Vérifie que ce sont bien des `.m4a` lisibles.
5. Lancer la génération complète : `python3 tools/voice/akane_voice.py build --style <id> --out ~/akane-audio --workers 2`. Si le GPU tient, monte à 4 workers. Relance la même commande en cas d'erreurs : elle reprend.
6. Contrôler le résultat :
   - `manifest.json` est présent ;
   - le nombre de fichiers est cohérent (mots, exemples et phrases d'histoires) ;
   - aucune erreur restante ;
   - la taille totale (`du -sh`) est notée.
7. Licence : lis les conditions d'utilisation de 四国めたん sur le site officiel de VOICEVOX. Note le crédit exigé, en général `VOICEVOX:四国めたん`, et les éventuelles restrictions.
8. Apporter l'audio au dépôt :
   - Crée une branche `audio-v1` depuis `main` à jour.
   - Copie le contenu de `~/akane-audio/` dans `frontend/public/audio/` : `manifest.json`, `words/`, `examples/`, `stories/`.
   - Ajoute `frontend/public/audio/CREDITS.md` en français : la voix, le moteur et sa version, le style, la vitesse, la date, le crédit exigé et un lien vers les conditions.
   - Commit avec un message clair. Pousse la branche et ouvre une pull request vers `main` intitulée « Audio : voix de 四国めたん pour les mots, exemples et histoires ». Mets dans la description les chiffres de l'étape 6 et le crédit.
   - Ne modifie AUCUN autre fichier du dépôt. L'intégration dans l'appli est faite à part.
9. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- le nombre de fichiers et la taille ;
- la durée de la génération ;
- le crédit exigé ;
- tout problème rencontré.
