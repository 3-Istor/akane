Tu travailles sur la workstation de Brian (NixOS, RTX 5080, Docker avec le toolkit NVIDIA). Objectif : générer l'audio du « dojo de l'oreille » d'Akane avec VOICEVOX sur le GPU, en six voix, puis l'apporter au dépôt dans une pull request. Brian n'a rien d'autre à faire que valider à la fin.

## Contexte

- Dépôt : https://github.com/3-Istor/akane (public). Clone-le, ou mets à jour un clone existant. Pars de `main` s'il contient `backend/content/dojo/pairs.json`, sinon de la branche `dojo` (pas encore fusionnée).
- Le dojo fait entendre des paires minimales (おばさん et おばあさん, きて et きって, 橋 et 箸...) dites par plusieurs voix. Les mots sont dans `backend/content/dojo/pairs.json` (environ 140 mots, champ `words`). Les mots d'accent tonal ont un champ `accent` (nombre du dictionnaire).
- L'outil existe déjà : `tools/voice/dojo_voices.py`, qui s'appuie sur `tools/voice/akane_voice.py`. Lis d'abord `tools/voice/README.md` en entier, en particulier la section « Dojo de l'oreille ». Bibliothèque standard Python, ffmpeg s'il est présent (sortie AAC `.m4a`), reprise là où il s'est arrêté.
- Les six voix (trois de femmes, trois d'hommes), trouvées par nom sur le moteur : 四国めたん ノーマル, ずんだもん ノーマル, 春日部つむぎ ノーマル, 玄野武宏 ノーマル, 白上虎太郎 ふつう, 雀松朱司 ノーマル. Ne change pas cette liste sans le dire à Brian.

## Étapes

1. Prérequis NixOS. `docker run --gpus all` ou `--device nvidia.com/gpu=all` exige `hardware.nvidia-container-toolkit.enable = true;` dans la configuration.
   - Si ce n'est pas activé, ne modifie pas la configuration système toi-même. Dis à Brian la ligne à ajouter et la commande `sudo nixos-rebuild switch`, puis attends.
   - Pour ffmpeg et Python : `nix-shell -p ffmpeg python3`.
2. Lancer le moteur, en local uniquement :
   `docker run --rm -d --name voicevox --device nvidia.com/gpu=all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   Si `--device` n'est pas reconnu, essaie `--gpus all`. Attends que `curl -s 127.0.0.1:50021/version` réponde.
3. Lancer les tests de l'outil (sans réseau) : `python3 -m pytest tools/voice -q` (installe pytest dans un venv temporaire si besoin, ou `nix-shell -p python3Packages.pytest`). Tout doit passer.
4. Vérifier les voix : `python3 tools/voice/dojo_voices.py voices`. Les six lignes doivent avoir un identifiant de style, aucune `MISSING`. Si une voix manque, arrête-toi et dis-le à Brian avec la sortie de `python3 tools/voice/akane_voice.py speakers`.
5. Faire un essai : `python3 tools/voice/dojo_voices.py build --out /tmp/dojo-test --limit 12`. Écoute (`mpv` ou `ffplay`) au moins :
   - `/tmp/dojo-test/metan/hashi-pont.m4a` et `/tmp/dojo-test/metan/hashi-baguettes.m4a` si présents (sinon lance `build --out /tmp/dojo-test --voices metan` en entier) : 橋 doit monter (ha-SHI), 箸 doit descendre (HA-shi). Si les deux sonnent pareil, l'accent n'est pas appliqué : arrête-toi et dis-le à Brian.
   - un mot dans deux voix différentes, pour vérifier que les voix changent bien.
6. Lancer la génération complète dans le dépôt : `python3 tools/voice/dojo_voices.py build --workers 2` (sortie par défaut : `frontend/public/audio/dojo/`). Monte à 4 workers si le GPU tient. Relance la même commande en cas d'erreurs : elle reprend.
7. Contrôler le résultat :
   - `frontend/public/audio/dojo/index.json`, `manifest.json` et `CREDITS.md` sont présents ;
   - `index.json` liste six voix, et chaque mot de `pairs.json` a six voix (compte-le avec un petit script Python) ;
   - le nombre de fichiers est mots × 6 (environ 850), aucune erreur restante ;
   - la taille totale (`du -sh frontend/public/audio/dojo`) est notée.
8. Licences : ouvre la page officielle de chaque voix (liens dans `CREDITS.md` et dans `VOICES` de `dojo_voices.py`) et ses conditions. Vérifie pour chacune : usage commercial avec crédit autorisé, crédit exact exigé (`VOICEVOX:<nom>`), restrictions particulières. Si un lien de conditions a changé, corrige-le dans `VOICES` puis relance `python3 tools/voice/dojo_voices.py index`. Si une voix n'autorise pas cet usage, retire-la (`build --voices ...` avec les cinq autres, après avoir supprimé son dossier et ses entrées du manifeste) et dis-le à Brian.
9. Apporter l'audio au dépôt :
   - Crée une branche `audio-dojo` depuis la branche de départ (`main` ou `dojo`, voir plus haut).
   - Lance `python3 tools/voice/make_index.py` (il réécrit `frontend/public/audio/versions.json`, la version de chaque fichier).
   - Ajoute seulement `frontend/public/audio/dojo/` (fichiers audio, `manifest.json`, `index.json`, `CREDITS.md`), `frontend/public/audio/versions.json`, et les éventuelles corrections de liens de l'étape 8 dans `tools/voice/dojo_voices.py`.
   - Commit avec un message clair. Pousse la branche et ouvre une pull request vers la branche de départ intitulée « Audio : six voix VOICEVOX pour le dojo de l'oreille ». Mets dans la description les chiffres de l'étape 7, les six crédits et le résultat de l'écoute de l'étape 5.
   - Ne modifie AUCUN autre fichier du dépôt. L'écran du dojo détecte `index.json` tout seul et passe de « les voix arrivent » au vrai entraînement.
10. Arrêter le moteur : `docker stop voicevox`.

## À la fin

Donne à Brian :
- le lien de la PR ;
- le nombre de fichiers, de mots et de voix, et la taille ;
- la durée de la génération ;
- les six crédits exigés et ce que disent les conditions de chaque voix ;
- tout problème rencontré (voix manquante, accent non appliqué, lien de conditions changé).
