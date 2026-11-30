# Appli de japonais : document de conception

30 novembre 2026. Auteur : Claude, pour Brian Perret. Statut : en attente d'approbation.

Légende : **[Brian]** = décidé par Brian dans la conversation. **[Choix Claude]** = proposé par Claude, à corriger si besoin.

## 1. Intention

Brian apprend le japonais depuis presque cinq ans, surtout avec Duolingo. Il connaît les kana, garde sa série, mais ne progresse plus depuis deux ans : il fait le minimum pour ne pas casser la série. Genki lui paraît trop théorique, et le contenu natif (mangas, films) est trop dur et lui enlève le plaisir. Il a une difficulté durable à retenir les règles de grammaire.

Il veut sa propre appli : belle, gamifiée, sur téléphone, iPad et PC, qu'on fait évoluer ensemble dans la durée, et qui mêle la langue à ce qu'il aime (cuisine asiatique, thé, histoire et culture du Japon). D'abord pour lui, plus tard pour des amis. **[Brian]**

Pourquoi une appli maison plutôt qu'Anki : pour le plaisir d'un univers à lui, pour brancher ses centres d'intérêt, et pour pouvoir itérer librement. Le risque assumé : construire au lieu d'apprendre. D'où une première version étroite, utilisable dès le lendemain matin.

## 2. Buts, non-buts, anti-buts

**Buts de la première tranche (cette nuit)**
- Brian ouvre l'appli à 7 h sur son téléphone, se connecte, et fait une session utile de 15 minutes.
- Ses révisions sont planifiées par répétition espacée et synchronisées entre ses appareils.
- Il voit une progression réelle (mots retenus), pas seulement une présence.
- Le dépôt est propre : documentation, tests, feuille de route, pour itérer ensuite.

**Non-buts de la première tranche** (prévus plus tard, voir section 9)
- Voix et audio. Recettes et mode cuisine. Mini-jeux. Tracé au stylet. Personnages et histoire de l'univers. Thèmes multiples. Session de nuit automatique. Comptes pour les amis. IA dans l'appli. Préparation au JLPT.

**Anti-buts (échec même si ça marche techniquement)**
- Récompenser le fait d'ouvrir l'appli plutôt que ce qui est retenu. **[Brian, par son vécu de la série Duolingo]**
- Un rendu « généré par IA » : images génériques, dégradés partout, tirets cadratins dans les textes, ton creux. **[Brian]**
- Reprendre les personnages, les sons ou l'API de Duolingo.
- Une première version si large qu'elle n'est pas prête ou pas fiable le matin.
- Dépenser des crédits API pour faire tourner l'appli. **[Brian]**

## 3. Contraintes

- Temps de Brian : environ 2 h par semaine, surtout le matin, par sessions de 15 minutes. **[Brian]**
- Hébergement : la plateforme CNP de Brian (cluster sur site). Services gérés disponibles : PostgreSQL, stockage de fichiers type S3. Connexion par le SSO de la plateforme. **[Brian]**
- Pas d'appel à un modèle d'IA depuis l'appli. Le contenu est préparé hors ligne par des sessions Claude sur l'abonnement de Brian. **[Brian]**
- Interface et traductions en français. **[Choix Claude]**
- Contenu sous licence libre uniquement, avec attribution : JMdict (vocabulaire), Tatoeba (phrases), KanjiVG (tracés, plus tard). Les licences sont à vérifier et à citer dans le dépôt.
- La construction de nuit doit pouvoir avancer sans Brian : le projet CNP doit être d'un niveau qui autorise les mises en ligne sans confirmation.

## 4. Approches envisagées

1. **Vraie appli sur CNP dès le départ** (serveur, base, interface web installable). Synchronisation entre appareils, stats lisibles la nuit, comptes prévus. Plus long au départ. **Retenue. [Brian]**
2. **Page qui garde tout dans le navigateur.** En ligne en quelques minutes, mais pas de synchronisation et pas de stats lisibles : casse la boucle de préparation nocturne. Écartée.
3. **Anki comme moteur avec un habillage.** Réutilise l'existant, mais pas d'univers, pas de jeu, peu de liberté. Écartée.

## 5. Ce que fait la première tranche

### Les écrans

```
Accueil            Révision               Histoire             Progression
---------          ---------              ---------            -----------
Bonjour Brian      復習  7/18             Titre                Mots solides : 12
[Session du jour]  ▮▮▮▮▮▮▮▯▯▯▯▯          Texte japonais       En cours : 34
 18 révisions      食べる                 avec furigana        Semaine : ●●●○○○○
 1 histoire        (touche = réponse)     Touche un mot =      Révisions par jour
Semaine ●●●○○○○    たべる / manger         sa traduction        (petit graphique)
Mots solides 12    phrase d'exemple       [J'ai fini]
                   [À revoir][Difficile]
                   [Bien]    [Facile]
```

- **Accueil** : un bouton « Session du jour » qui enchaîne révisions puis thème du jour. Dans cette tranche, le thème du jour est toujours une histoire courte.
- **Révision** : recto = le mot en japonais, on touche pour voir lecture, sens et phrase d'exemple, puis on se note sur quatre niveaux. Chaque bouton affiche le prochain délai.
- **Histoire** : un texte court de niveau débutant, furigana au-dessus des kanji, traduction d'un mot au toucher, traduction complète masquée par défaut. Les mots nouveaux de l'histoire peuvent être ajoutés au paquet.
- **Progression** : mots solides, mots en cours, objectif de la semaine, révisions par jour.

### Le test de placement **[Brian a accepté le principe]**

Au premier lancement, cinq minutes : une cinquantaine de mots tirés du paquet de départ, du plus fréquent au moins fréquent, « je connais / je ne connais pas ». Les mots déclarés connus entrent dans le paquet avec un long délai initial (ils reviendront une fois pour vérification), les autres sont nouveaux. Le test peut être passé ou refait.

### La mécanique de jeu, version 1 **[Brian a accepté le principe]**

- **Mots solides** : un mot devient solide quand sa mémorisation estimée tient au moins 21 jours. Il reçoit un tampon rouge. C'est le compteur principal.
- **Objectif hebdomadaire** : 5 jours sur 7 avec une session terminée. Un jour manqué ne remet rien à zéro.
- Pas de série de jours consécutifs, pas de points d'expérience, pas de classement dans cette tranche.
- Un mot déclaré connu au test de placement ne compte pas comme solide tant qu'il n'a pas été réussi au moins une fois en révision. Le compteur ne monte que sur du vérifié. **[Choix Claude]**

### Le contenu de départ

- Environ 600 à 800 mots de niveau débutant (N5), avec lecture, sens en français, et une phrase d'exemple quand une phrase simple existe. Source : JMdict et Tatoeba. Le sens français et le choix des phrases sont préparés et relus par Claude pendant la construction.
- Cinq à dix histoires courtes originales écrites par Claude, vocabulaire N5, sur les goûts de Brian (cuisine, thé, vie d'étudiant, une époque historique).
- Nouveaux mots par jour : 8 par défaut, réglable.

## 6. Le look **[Brian, sur maquettes]**

Maquette de référence : « D » sur le canevas (https://claude.ai/artifact/RLaJYYMyzJywzKniT3N45B), fichier `Mix.dc.html`.

- Fond indigo profond, cartes couleur papier, accent vermillon, tampon rouge.
- Caractères japonais et titres en Shippori Mincho (style pinceau), texte courant en Zen Kaku Gothic New.
- Boutons et cartes avec contour sombre et ombre dure décalée (effet relief). Progression en segments.
- Pas de jaune moutarde. Pas de style néon ou pixel.
- Icônes en trait simple, aucune image générée, aucun emoji.
- Couleurs, polices, rayons et ombres définis à un seul endroit (variables), pour ajouter des thèmes plus tard.

## 7. Choix techniques **[Choix Claude, sauf mention]**

- **Projet CNP** : un nouveau projet de niveau « demo » : il autorise les mises en ligne sans confirmation, donc le travail de nuit, et permet plus tard de modifier les réglages de déploiement (accès public, stockage de fichiers), ce qu'un bac à sable refuse. La création du projet demande l'accord de Brian.
- **Socle** : le modèle « fullstack » de la plateforme (FastAPI, React avec Vite, PostgreSQL), sans changer son Dockerfile, sa CI ni son dossier de déploiement. Brian a précisé qu'on n'y est pas obligé, mais rien ici ne justifie d'en sortir.
- **Installable** : l'interface est une application web progressive (icône sur l'écran d'accueil, plein écran). Mise en page pensée téléphone d'abord, correcte sur iPad et PC.
- **Connexion requise** : pas de mode hors ligne dans cette tranche. Chaque réponse est envoyée au serveur. Si le réseau manque, l'appli le dit et garde la carte en cours. Le hors-ligne pourra venir plus tard s'il manque à l'usage.
- **Maquette dans le dépôt** : le fichier de la maquette D est copié dans `docs/design/` pour que le look ne dépende pas d'un lien externe.
- **Comptes** : l'identité vient du SSO de la plateforme. Chaque donnée d'apprentissage est rattachée à un utilisateur dès maintenant, pour accueillir des amis plus tard sans migration lourde.
- **Répétition espacée** : algorithme FSRS, par la bibliothèque libre `py-fsrs`, côté serveur. Rétention visée 90 %. Raison : moins de révisions qu'avec l'ancien algorithme d'Anki pour la même mémorisation, et bonne tenue après une pause.
- **Données** : utilisateurs, éléments (mots), cartes (état FSRS par utilisateur et par élément), journal des révisions (une ligne par réponse, jamais effacée : c'est la matière des stats et des futurs réglages), histoires, lectures d'histoires, sessions terminées.
- **Contenu dans le dépôt** : paquets en fichiers JSON dans `content/`, chargés en base au démarrage de façon répétable. Ajouter du contenu = un commit et une mise en ligne. Versionné, relisible, simple à produire par une session Claude.
- **Évolutions de la base** : migrations Alembic compatibles avec la version précédente, comme l'exige la plateforme.
- **Tests** : un test par point d'entrée du serveur, des tests sur la planification (une carte notée « Bien » s'éloigne, « À revoir » revient vite), un test du chargement de contenu.
- **Documentation dans le dépôt** : `docs/` avec ce document, un journal des décisions (une page courte par décision : contexte, choix, raison), la feuille de route, et les sources de contenu avec leurs licences.

## 8. Laissé au constructeur

- Le découpage exact des routes et des composants.
- Le schéma détaillé des tables, dans le respect de la section 7.
- La méthode de sélection des 600 à 800 mots et des 50 mots du test.
- Le détail des animations (sobres : retournement de carte, tampon qui s'appose).
- La façon d'exposer un résumé quotidien des stats que la session de nuit pourra lire avec les outils de la plateforme. À explorer dans cette tranche, à décider dans la tranche 3. Solution de repli : une page de stats que Brian peut copier.

## 9. Feuille de route après cette tranche (ordre proposé, à rediscuter)

2. **Voix** : audio des mots et des phrases, généré à l'avance sur la machine de Brian par un script (moteur local de type VOICEVOX, voix choisie à l'oreille par Brian, conditions d'usage vérifiées), fichiers déposés dans le stockage de la plateforme.
3. **Boucle de nuit** : une session Claude planifiée lit les stats, prépare l'histoire et les mots du lendemain, et met en ligne.
4. **Semaine à thèmes** : culture le mercredi, « parler de soi » le vendredi, recette du week-end avec liste de courses et mode cuisine pour iPad.
5. **Mini-jeux kanji** et tracé au stylet avec vérification de l'ordre des traits.
6. **Univers** : personnages originaux, petite histoire qui avance avec la progression, thèmes supplémentaires.
7. **Amis** : ouverture de l'accès et vie à plusieurs.

## 10. Points ouverts pour Brian

- Le nom de l'appli (il devient son adresse). Voir la liste proposée dans la conversation.
- Accord pour créer le projet CNP.
- L'appli sera-t-elle joignable depuis le téléphone de Brian hors de chez lui (adresse publique derrière la connexion, ou réseau interne et VPN seulement) ? Si elle n'est pas joignable, il faut le traiter dans cette tranche.
