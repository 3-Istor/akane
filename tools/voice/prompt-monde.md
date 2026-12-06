Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : générer les voix du « monde » d'Akane (les répliques des habitants du sanctuaire et du village) avec VOICEVOX sur le GPU, puis les apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

Ce prompt se relance tel quel plus tard, quand de nouvelles répliques sont écrites : l'outil ne fabrique que les répliques qui n'ont pas encore leur fichier.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant, et pars de `main` à jour (`git checkout main && git pull`).
- Le monde (`#/monde`) fait parler ses habitants : Kon, Obaachan, Tsuru, Gen-san, Rai... Les répliques sont dans `backend/content/monde/pnj/*.json` et `backend/content/monde/quetes/*.json` ; la voix de chaque habitant (personnage VOICEVOX, style, vitesse, hauteur, intonation) est le champ `voice` de son fichier `pnj/<id>.json`.
- L'outil existe déjà : `tools/voice/monde_voices.py`, qui s'appuie sur `tools/voice/akane_voice.py` et reprend la liste des voix de `tools/voice/dojo_voices.py` (`VOICES`). Lis d'abord `tools/voice/README.md` en entier, en particulier la section « Voix du monde ». Bibliothèque standard Python, ffmpeg s'il est présent (sortie AAC `.m4a`).
- Un fichier par réplique : `frontend/public/audio/monde/<habitant>/<clé>.m4a`, où la clé est un hachage de la voix et du texte. Une réplique changée a donc une nouvelle clé (un nouveau fichier) ; une réplique inchangée garde son fichier. `build` saute les clés déjà présentes : relancer la même commande reprend là où elle s'est arrêtée, ou ne fabrique que les nouvelles répliques.
- Une réplique qui contient le nom du joueur (`{name}`) n'est jamais dite : aucune voix ne peut connaître un prénom à l'avance. C'est normal qu'elle n'ait pas de fichier.
- `index.json` (dans `frontend/public/audio/monde/`) liste les répliques qui ont leur fichier et les crédits des voix : l'appli n'affiche un ▶ que pour celles-là, et les crédits dans « Aller à… ».

## Étapes

1. Prérequis NixOS. `docker run --gpus all` ou `--device nvidia.com/gpu=all` exige `hardware.nvidia-container-toolkit.enable = true;` dans la configuration.
   - Si ce n'est pas activé, ne modifie pas la configuration système toi-même. Dis à Brian la ligne à ajouter et la commande `sudo nixos-rebuild switch`, puis attends.
   - Pour ffmpeg et Python : `nix-shell -p ffmpeg python3`.
2. Lancer le moteur, en local uniquement :
   `docker run --rm -d --name voicevox --device nvidia.com/gpu=all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   Si `--device` n'est pas reconnu, essaie `--gpus all`. Attends que `curl -s 127.0.0.1:50021/version` réponde.
3. Lancer les tests de l'outil (sans réseau) : `python3 -m pytest tools/voice -q` (installe pytest dans un venv temporaire si besoin, ou `nix-shell -p python3Packages.pytest`). Tout doit passer.
4. Voir ce qui reste à faire : `python3 tools/voice/monde_voices.py build --dry-run`. La première ligne donne le nombre de répliques et le nombre à fabriquer. Si c'est `0 to make`, il n'y a rien de nouveau : passe à l'étape 7 (relancer `index` et `make_index.py` ne coûte rien), et s'il n'y a aucun changement dans `git status`, arrête-toi et dis-le à Brian.
5. Vérifier les voix utilisées : relève le `voice.speaker` et le `voice.style` de chaque `backend/content/monde/pnj/*.json`, puis lance `python3 tools/voice/dojo_voices.py voices`. Chaque voix utilisée doit avoir un identifiant de style, pas `MISSING`. Si une voix manque, arrête-toi et dis-le à Brian avec la sortie de `python3 tools/voice/akane_voice.py speakers`.
6. Faire un essai sur un seul habitant, puis la génération complète :
   - `python3 tools/voice/monde_voices.py build --npc kon` (les fichiers vont directement dans le dépôt ; c'est la même commande que la génération complète, limitée à Kon).
   - Écoute (`mpv` ou `ffplay`) trois ou quatre répliques de chaque habitant, une fois la génération complète faite : `python3 tools/voice/monde_voices.py lines --npc <id>` donne pour chaque réplique son fichier (`<habitant>/<clé>`), où elle est dite et son texte. Vérifie que le texte est bien dit (pas de kanji mal lu, pas de mot avalé), que chaque habitant a sa voix (Obaachan plus lente et plus grave, Rai plus rapide...), et que deux habitants qui partagent un personnage VOICEVOX (Obaachan et Tsuru) restent distincts. `monde_voices.py` n'applique pas `tools/voice/readings.json` : une lecture fausse ne se corrige pas ici. Note-la pour Brian (fichier, texte, ce qui est dit) sans changer le contenu ni l'outil ; garde quand même le fichier, la réplique sera refaite quand son texte changera.
   - La génération complète : `python3 tools/voice/monde_voices.py build`. En cas d'échecs (`failed ...`), relance la même commande : elle ne refait que ce qui manque. Elle recopie aussi les mots des étapes « écoute » (`ecoute/`) et réécrit `index.json`.
7. Contrôler le résultat :
   - `python3 tools/voice/monde_voices.py index`, puis `python3 tools/voice/monde_voices.py build --dry-run` : il doit afficher `0 to make` ;
   - `frontend/public/audio/monde/index.json` liste les répliques et les crédits (`credits`) des voix utilisées ;
   - le nombre de fichiers par habitant (`find frontend/public/audio/monde -name '*.m4a' | cut -d/ -f5 | sort | uniq -c`) et la taille totale (`du -sh frontend/public/audio/monde`) sont notés ;
   - des fichiers d'une ancienne version d'une réplique peuvent rester dans les dossiers (l'index ne les liste plus) : laisse-les, ou supprime ceux que `index.json` ne liste pas, et dis à Brian combien.
8. Licences : pour chaque voix utilisée par `backend/content/monde/pnj/*.json` (aujourd'hui 四国めたん, ずんだもん, 玄野武宏, 白上虎太郎 ; refais la liste à l'étape 5, elle a pu changer), ouvre ses conditions (liens `terms` et `page` dans `VOICES` de `tools/voice/dojo_voices.py`). Vérifie pour chacune : usage commercial avec crédit autorisé, crédit exact exigé (`VOICEVOX:<nom>`), restrictions particulières (un personnage qui parle au nom d'une entreprise, un rôle interdit, etc.). Si un lien de conditions a changé, dis-le à Brian sans modifier `dojo_voices.py` dans cette branche. Si une voix n'autorise pas cet usage, arrête-toi avant la PR et dis-le à Brian.
9. Apporter l'audio au dépôt :
   - Crée une branche `audio-monde` depuis `main` (si elle existe déjà d'une fois précédente et a été fusionnée, supprime-la et recrée-la depuis `main` à jour).
   - Lance `python3 tools/voice/make_index.py` (il réécrit `frontend/public/audio/versions.json`, la version de chaque fichier, ceux du monde compris).
   - Ajoute seulement `frontend/public/audio/monde/` (fichiers audio, `index.json`) et `frontend/public/audio/versions.json`. Vérifie avec `git status` qu'aucun autre fichier n'est modifié ni ajouté.
   - Commit avec un message clair. Pousse la branche et ouvre une pull request vers `main` intitulée « Audio : voix du monde » (ou « Audio : nouvelles répliques du monde » pour une relance). Mets dans la description les chiffres de l'étape 7, les crédits des voix utilisées et le résultat de l'écoute de l'étape 6.
   - Ne modifie AUCUN autre fichier du dépôt. L'appli lit `index.json` toute seule et montre un ▶ pour chaque réplique qui a son fichier.
10. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- le nombre de répliques dites, par habitant, et la taille ;
- la durée de la génération ;
- les crédits exigés et ce que disent les conditions de chaque voix utilisée ;
- les lectures fausses entendues (avec le fichier et le texte), et tout problème rencontré (voix manquante, échecs répétés, lien de conditions changé).
