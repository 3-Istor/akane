Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : régénérer avec VOICEVOX, sur le GPU, les seuls fichiers audio d'Akane dont la lecture a été corrigée dans `tools/voice/readings.json`, puis les apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant, et pars de `main` (il contient `tools/voice/readings.json`).
- VOICEVOX lisait de travers quelques kanji (降りません lu おりません, 辛い lu つらい, 七夕 lu ナナユウ, 源さん lu ミナモトサン, 日本茶 lu ニッポンチャ, 十分 lu じゅうぶん pour « dix minutes », 10ぷん lu ジュウプン dans l'écoute JLPT…). `readings.json` impose la bonne lecture, sans changer le texte affiché.
- L'outil : `tools/voice/akane_voice.py`. Lis d'abord `tools/voice/README.md` en entier (sections « Lectures corrigées » et « Variante lente »). Le hash de chaque fichier porte sur le texte envoyé au moteur : relancer `build` ne régénère que les fichiers touchés par une correction.
- Même voix que le reste de l'appli : **四国めたん, style ノーマル** (identifiant de style 2 dans VOICEVOX 0.26.2 ; vérifie-le avec la commande `speakers`). Ne change ni la vitesse ni la pause : les valeurs par défaut sont celles des fichiers existants (0.95 pour l'audio normal, 0.72 pour la variante lente).

## Étapes

1. Prérequis NixOS. `docker run --gpus all` ou `--device nvidia.com/gpu=all` exige `hardware.nvidia-container-toolkit.enable = true;` dans la configuration.
   - Si ce n'est pas activé, ne modifie pas la configuration système toi-même. Dis à Brian la ligne à ajouter et la commande `sudo nixos-rebuild switch`, puis attends.
   - Pour ffmpeg et Python : `nix-shell -p ffmpeg python3`. ffmpeg est indispensable : l'appli ne lit que les `.m4a`.
2. Lancer le moteur, en local uniquement :
   `docker run --rm -d --name voicevox --device nvidia.com/gpu=all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   Si `--device` n'est pas reconnu, essaie `--gpus all`. Attends que `curl -s 127.0.0.1:50021/version` réponde.
3. Vérifier la voix : `python3 tools/voice/akane_voice.py speakers`. Repère l'identifiant de style de 四国めたん ノーマル.
4. Partir de l'audio déjà versionné, pour que les manifestes gardent tous les autres fichiers : `rm -rf ~/akane-audio && cp -r frontend/public/audio ~/akane-audio`.
5. Voir ce qui va changer, sans moteur :
   - `python3 tools/voice/akane_voice.py readings` : chaque correction et ses fichiers (code de sortie 0 attendu) ;
   - `python3 tools/voice/akane_voice.py build --style <id> --out ~/akane-audio --dry-run > /tmp/corr-normal.txt`
   - `python3 tools/voice/akane_voice.py build --style <id> --out ~/akane-audio --slow --dry-run > /tmp/corr-slow.txt`
   Note les deux nombres affichés (environ 33 fichiers normaux, dont 1 JLPT, et 24 lents). S'ils sont beaucoup plus grands, arrête-toi et dis-le à Brian : quelque chose d'autre que les corrections a changé.
6. Régénérer :
   - `python3 tools/voice/akane_voice.py build --style <id> --out ~/akane-audio --workers 2` (mots, exemples, histoires et JLPT : seuls les fichiers de `/tmp/corr-normal.txt` sont refaits) ;
   - `python3 tools/voice/akane_voice.py build --style <id> --out ~/akane-audio --slow --workers 2` (variante lente).
   Relance la même commande en cas d'erreurs : elle reprend. Les deux lignes « N items, M up to date, K to generate » doivent donner les mêmes K qu'à l'étape 5.
7. Écouter CHAQUE fichier régénéré (`mpv` ou `ffplay`), normal et lent, en suivant le texte (colonne de droite des fichiers de l'étape 5). Vérifie la lecture corrigée (ふりません, からい, たなばた, ちいさい かみ, げんさん, とお, にほんちゃ, はつもうで d'un seul tenant, じゅっぷん) et que le reste de la phrase sonne comme avant. Note toute lecture encore fausse. Ne corrige pas le contenu toi-même ; si une correction est mal écrite, liste-la pour Brian avec ce que tu as entendu.
8. Apporter l'audio au dépôt :
   - Crée une branche `audio-corrections` depuis `main`.
   - Copie `~/akane-audio/` dans `frontend/public/audio/` (`cp -r ~/akane-audio/. frontend/public/audio/`), puis lance `python3 tools/voice/make_index.py`.
   - Contrôle avec `git status` et `git diff --stat` que seuls ont changé : les `.m4a` listés à l'étape 5 (normaux sous `words/`, `examples/`, `stories/`, `jlpt/`, lents sous `slow/`), `manifest.json`, `slow/manifest.json` et `jlpt/index.json` (qui gagne `n5-li-05`, une fois sa lecture corrigée : vérifie qu'il y est). `stories.json`, `words.json` et `slow/index.json` ne doivent pas changer. Un autre fichier modifié : ne le commite pas, dis-le à Brian.
   - Relance les deux commandes `--dry-run` de l'étape 5 : elles doivent annoncer 0 fichier à générer.
   - Dans `frontend/public/audio/CREDITS.md`, ajoute une ligne : lectures corrigées (`readings.json`), même voix, même moteur, la date.
   - Commit avec un message clair. Pousse la branche et ouvre une pull request vers `main` intitulée « Audio : lectures corrigées (四国めたん) ». Mets dans la description le nombre de fichiers régénérés (normaux, lents, JLPT) et la liste de l'étape 7.
   - Ne modifie AUCUN autre fichier du dépôt.
9. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- le nombre de fichiers régénérés (normaux, lents, JLPT) ;
- les lectures encore douteuses entendues à l'étape 7 ;
- tout problème rencontré.
