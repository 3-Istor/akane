Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : refaire les voix du « monde » d'Akane (les répliques des habitants du sanctuaire et du village) avec VOICEVOX sur le GPU, pour les répliques nouvelles ou changées depuis la dernière fois, puis les apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

Les voix existent déjà dans le dépôt (première génération : pull request #51). Ce prompt sert aux relances : quand des répliques sont écrites ou changées, ou quand une correction de lecture est ajoutée dans `tools/voice/readings.json`, l'outil ne refait que les fichiers concernés.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant, et pars de `main` à jour (`git checkout main && git pull`).
- Le monde (`#/monde`) fait parler ses habitants : Kon, Obaachan, Tsuru, Gen-san, Rai... Les répliques sont dans `backend/content/monde/pnj/*.json` et `backend/content/monde/quetes/*.json` ; la voix de chaque habitant (personnage VOICEVOX, style, vitesse, hauteur, intonation) est le champ `voice` de son fichier `pnj/<id>.json`.
- L'outil existe déjà : `tools/voice/monde_voices.py`, qui s'appuie sur `tools/voice/akane_voice.py` et reprend la liste des voix de `tools/voice/dojo_voices.py` (`VOICES`). Lis d'abord `tools/voice/README.md` en entier, en particulier les sections « Lectures corrigées » et « Voix du monde ». Bibliothèque standard Python, ffmpeg s'il est présent (sortie AAC `.m4a`).
- Un fichier par réplique : `frontend/public/audio/monde/<habitant>/<clé>.m4a`, où la clé est un hachage de la voix et du texte affiché (la même que celle que l'appli calcule). Une réplique changée a une nouvelle clé, donc un nouveau fichier. Une correction de `readings.json` (sans `scope`, ou avec `"scope": "monde"`) change seulement le texte envoyé au moteur : le fichier garde son nom, et `frontend/public/audio/monde/manifest.json` note le texte dit quand il diffère du texte affiché. `build` saute tout fichier présent et dit avec le bon texte : relancer reprend là où on s'est arrêté, et ne refait que le nouveau.
- Une réplique qui contient le nom du joueur (`{name}`) n'est jamais dite : aucune voix ne peut connaître un prénom à l'avance. C'est normal qu'elle n'ait pas de fichier.
- `index.json` (dans `frontend/public/audio/monde/`) liste les répliques qui ont leur fichier et les crédits des voix : l'appli n'affiche un ▶ que pour celles-là, et les crédits dans « Aller à… ».
- Tu n'as pas de sortie audio : tu ne peux pas écouter. Le contrôle se fait par la lecture que le moteur annonce (le kana de `/audio_query`, comparé au texte) et par des mesures de hauteur (F0) et de durée des fichiers, comme à la première génération.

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
4. Voir ce qui reste à faire : `python3 tools/voice/monde_voices.py build --dry-run`. La première ligne donne le nombre de répliques et le nombre à fabriquer ; chaque réplique à faire suit, avec `(said ...)` quand une correction change le texte envoyé. Si c'est `0 to make`, il n'y a rien de nouveau : arrête-toi et dis-le à Brian.
5. Vérifier les voix utilisées : relève le `voice.speaker` et le `voice.style` de chaque `backend/content/monde/pnj/*.json`, puis lance `python3 tools/voice/dojo_voices.py voices`. Chaque voix utilisée doit avoir un identifiant de style, pas `MISSING`. Si une voix manque, arrête-toi et dis-le à Brian avec la sortie de `python3 tools/voice/akane_voice.py speakers`.
6. Contrôler les lectures avant de générer :
   - `python3 tools/voice/monde_voices.py lines` liste chaque réplique (`<habitant>/<clé>`, où elle est dite, son texte, et `(said ...)` quand une correction s'applique). Sur la sortie d'erreur, un avertissement liste les répliques toutes en kana où un mot finit par la particule は ou へ sans correction : le moteur peut les lire ハ ou ヘ au lieu de ワ ou エ. Ce n'est pas une erreur, c'est une liste à vérifier.
   - Pour chaque réplique à faire (étape 4) et chaque réplique de l'avertissement, demande au moteur sa lecture : `curl -s -X POST -G "127.0.0.1:50021/audio_query" --data-urlencode "speaker=<id de style>" --data-urlencode "text=<texte dit>"`, puis lis le kana des `moras` de chaque `accent_phrases`. Compare au texte : un kanji lu autrement, une particule は lue ハ ou へ lue ヘ, un mot avalé.
   - Une lecture fausse se corrige dans `tools/voice/readings.json` : une entrée `{"text": "<fragment exact, avec assez de contexte>", "say": "<kana à dire>", "note": "...", "scope": "monde"}` (voir la section « Lectures corrigées » du README ; l'entrée `むかしはね` en est un exemple). Ajoute-la, relance `lines` et `build --dry-run` pour vérifier qu'elle ne touche que les répliques voulues, et redemande la lecture au moteur avec le texte corrigé. Note chaque correction pour Brian.
7. Générer : `python3 tools/voice/monde_voices.py build`. En cas d'échecs (`failed ...`), relance la même commande : elle ne refait que ce qui manque. Elle recopie aussi les mots des étapes « écoute » (`ecoute/`), réécrit `index.json` et tient `manifest.json` à jour.
8. Contrôler le résultat :
   - `python3 tools/voice/monde_voices.py build --dry-run` doit afficher `0 to make` ;
   - `frontend/public/audio/monde/index.json` liste les répliques et les crédits (`credits`) des voix utilisées ;
   - mesure la hauteur médiane (F0) et la durée de chaque fichier refait (ffmpeg ou un petit script Python) : chaque habitant doit rester dans la plage de ses autres fichiers (à la première génération : Kon environ 420 à 460 Hz, Tsuru 320 à 340, Obaachan 255 à 290, Rai 200, Gen-san 105 à 125), et une durée anormale pour son texte (trop courte, trop longue) est signalée ;
   - le nombre de fichiers par habitant (`find frontend/public/audio/monde -name '*.m4a' | cut -d/ -f5 | sort | uniq -c`) et la taille totale (`du -sh frontend/public/audio/monde`) sont notés ;
   - les fichiers de l'ancienne version d'une réplique changée restent dans les dossiers (l'index ne les liste plus) : supprime ceux que `index.json` ne liste pas, et dis à Brian combien.
9. Licences : pour chaque voix utilisée par `backend/content/monde/pnj/*.json` (aujourd'hui 四国めたん, ずんだもん, 玄野武宏, 白上虎太郎 ; refais la liste à l'étape 5, elle a pu changer), relis ses conditions (liens `terms` et `page` dans `VOICES` de `tools/voice/dojo_voices.py`), au moins quand une voix est nouvelle. Vérifie : usage commercial avec crédit autorisé, crédit exact exigé (`VOICEVOX:<nom>`), restrictions particulières. Si un lien de conditions a changé, dis-le à Brian sans modifier `dojo_voices.py` dans cette branche. Si une voix n'autorise pas cet usage, arrête-toi avant la PR et dis-le à Brian.
10. Apporter l'audio au dépôt :
    - Crée une branche `audio-monde` depuis `main` (si une branche de ce nom existe déjà, fusionnée, supprime-la et recrée-la depuis `main` à jour).
    - Lance `python3 tools/voice/make_index.py` (il réécrit `frontend/public/audio/versions.json` : un fichier refait sous le même nom a une nouvelle version, et l'appli le redemande).
    - Ajoute seulement `frontend/public/audio/monde/` (fichiers audio, `index.json`, `manifest.json`), `frontend/public/audio/versions.json` et, si tu en as ajouté à l'étape 6, `tools/voice/readings.json`. Vérifie avec `git status` qu'aucun autre fichier n'est modifié ni ajouté.
    - Commit avec un message clair, sans aucune ligne de fin (ni `Co-Authored-By` ni autre trailer : la configuration locale de Brian les interdit). Pousse la branche et ouvre une pull request vers `main` intitulée « Audio : nouvelles répliques du monde ». Mets dans la description les chiffres de l'étape 8, les corrections de lecture ajoutées, les crédits des voix utilisées et le résultat des contrôles des étapes 6 et 8 (lectures du moteur, hauteurs et durées).
    - Ne modifie AUCUN autre fichier du dépôt. L'appli lit `index.json` toute seule et montre un ▶ pour chaque réplique qui a son fichier.
11. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- le nombre de répliques refaites, par habitant, et la taille totale ;
- la durée de la génération ;
- les corrections de lecture ajoutées (fragment, ce qui était lu, ce qui est dit maintenant) et les répliques de l'avertissement は/へ laissées telles quelles parce que le moteur les lit bien ;
- les crédits exigés et ce que disent les conditions de chaque voix utilisée ;
- tout problème rencontré (voix manquante, échecs répétés, hauteur ou durée anormale, lien de conditions changé).
