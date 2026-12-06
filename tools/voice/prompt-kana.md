Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : faire les sons du « chemin des kana » d'Akane (un court fichier par son de kana, dit par la voix 四国めたん de VOICEVOX sur le GPU), puis les apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant, et pars de `main` à jour (`git checkout main && git pull`).
- Le chemin des kana (`#/kana`) apprend les hiragana puis les katakana à un débutant. Ses leçons sont dans `backend/content/kana/kana.json` : chaque kana a un champ `audio` (le nom de son fichier son, par exemple `ka`, `shi`, `kya`) ; un katakana a le même `audio` que son hiragana, donc un seul fichier pour か et カ. Les règles (petit っ, voyelles longues) n'ont pas de son.
- L'outil existe déjà : `tools/voice/akane_voice.py build --only kana` fait dire chaque son depuis son hiragana et l'écrit dans `kana/<nom>.m4a`, avec `manifest.json` ; `tools/voice/make_index.py` écrit ensuite `frontend/public/audio/kana/index.json` (la liste des sons présents) et `frontend/public/audio/versions.json`. Lis d'abord `tools/voice/README.md` en entier. Bibliothèque standard Python, ffmpeg s'il est présent (sortie AAC `.m4a`).
- Tant que `kana/index.json` n'existe pas, l'appli n'affiche aucun bouton de son sur les écrans des kana : rien n'est cassé, c'est juste muet.
- Voix : la même que pour les mots, 四国めたん (style 2, « ノーマル »). Le crédit « VOICEVOX:四国めたん » est déjà affiché dans l'appli.
- Tu n'as pas de sortie audio : tu ne peux pas écouter. Le contrôle se fait par la lecture que le moteur annonce (le kana de `/audio_query`, comparé au kana attendu) et par la durée des fichiers.

## Étapes

1. Prérequis NixOS. `docker run --gpus all` ou `--device nvidia.com/gpu=all` exige `hardware.nvidia-container-toolkit.enable = true;` dans la configuration.
   - Si ce n'est pas activé, ne modifie pas la configuration système toi-même. Dis à Brian la ligne à ajouter et la commande `sudo nixos-rebuild switch`, puis attends.
   - Pour ffmpeg et Python : `nix-shell -p ffmpeg python3`.
2. Lancer le moteur, en local uniquement :
   `docker run --rm -d --name voicevox --device nvidia.com/gpu=all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   Si `--device` n'est pas reconnu, essaie `--gpus all`. Attends que `curl -s 127.0.0.1:50021/version` réponde.
3. Lancer les tests de l'outil (sans réseau). Deux tests importent le backend, dont une dépendance (fsrs) n'est pas dans nixpkgs : crée un venv temporaire hors du dépôt et lance les tests avec le backend dans le chemin :
   ```
   python3 -m venv /tmp/akane-voice-venv
   /tmp/akane-voice-venv/bin/pip install -r backend/requirements.txt pytest
   PYTHONPATH=backend /tmp/akane-voice-venv/bin/python -m pytest tools/voice -q
   ```
   Tout doit passer. Supprime `/tmp/akane-voice-venv` à la fin.
4. Vérifier le style : `python3 tools/voice/akane_voice.py speakers` doit lister 四国めたん avec le style 2 (ノーマル). Si l'identifiant a changé, arrête-toi et dis-le à Brian.
5. Voir ce qui reste à faire : `python3 tools/voice/akane_voice.py build --style 2 --out frontend/public/audio --only kana --dry-run`. Il doit y avoir un peu plus de cent sons (les hiragana de base, à dakuten et handakuten, et les yōon).
6. Contrôler les lectures avant de générer : pour chaque son, demande au moteur sa lecture :
   `curl -s -X POST -G "127.0.0.1:50021/audio_query" --data-urlencode "speaker=2" --data-urlencode "text=<kana>"`
   et lis le kana des `moras` de chaque `accent_phrases`. Il doit être exactement le kana attendu (en katakana). Points à surveiller : を doit se dire オ, ぢ comme ジ et づ comme ズ, un yōon (きゃ) une seule mora, ん une mora ン. Un kana seul lu autrement (un nom d'unité, une lettre) se corrige dans `tools/voice/readings.json` (voir la section « Lectures corrigées » du README) ; note chaque correction pour Brian.
7. Générer : `python3 tools/voice/akane_voice.py build --style 2 --out frontend/public/audio --only kana`. En cas d'échecs (`failed ...`), relance la même commande : elle ne refait que ce qui manque.
8. Contrôler le résultat :
   - la même commande avec `--dry-run` doit dire qu'il n'y a plus rien à faire ;
   - mesure la durée de chaque fichier de `frontend/public/audio/kana/` (ffmpeg ou un petit script Python) : un kana seul dure environ 0,3 à 0,8 s ; signale tout fichier hors de cette plage ;
   - note le nombre de fichiers et la taille totale (`du -sh frontend/public/audio/kana`).
9. Apporter l'audio au dépôt :
   - Crée une branche `audio-kana` depuis `main` (si une branche de ce nom existe déjà, fusionnée, supprime-la et recrée-la depuis `main` à jour).
   - Lance `python3 tools/voice/make_index.py` : il écrit `frontend/public/audio/kana/index.json` et réécrit `frontend/public/audio/versions.json`.
   - Ajoute seulement `frontend/public/audio/kana/`, `frontend/public/audio/manifest.json` si `build` l'a modifié, `frontend/public/audio/versions.json` et, si tu en as ajouté à l'étape 6, `tools/voice/readings.json`. Vérifie avec `git status` qu'aucun autre fichier n'est modifié ni ajouté.
   - Lance une dernière fois les tests de l'étape 3 : `test_repository_audio_needs_only_the_overridden_files` compte maintenant les sons des kana et doit passer.
   - Commit avec un message clair, sans aucune ligne de fin (ni `Co-Authored-By` ni autre trailer : la configuration locale de Brian les interdit). Pousse la branche et ouvre une pull request vers `main` intitulée « Audio : les sons du chemin des kana ». Mets dans la description le nombre de fichiers, la taille, les corrections de lecture ajoutées et le résultat des contrôles des étapes 6 et 8.
   - Ne modifie AUCUN autre fichier du dépôt. L'appli lit `kana/index.json` toute seule et montre un bouton de son pour chaque kana qui a son fichier.
10. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- le nombre de sons faits et la taille totale ;
- la durée de la génération ;
- les corrections de lecture ajoutées (kana, ce qui était lu, ce qui est dit maintenant) ;
- tout problème rencontré (style manquant, échecs répétés, durée anormale).
