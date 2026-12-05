# Musique de fond

Les morceaux que la musique de fond d'Akane peut jouer (`frontend/src/lib/music.js`). Tant que `index.json`
n'existe pas ou ne liste aucun morceau, l'appli dit que la musique arrive bientôt, et sa fiche du Labo reste
« bientôt ».

## Ajouter un morceau

1. Choisis un morceau sous licence libre qui permet la diffusion dans une appli : CC0, CC BY, CC BY-SA
   (pas de NC si l'usage risque de ne plus être strictement personnel, jamais de ND modifié). Bonnes sources :
   Free Music Archive, ccMixter, Pixabay Music (licence Pixabay), Incompetech (CC BY). Note la page du morceau.
2. Télécharge-le, de préférence en `.m4a` (AAC) ou `.mp3`, autour de 128 kbit/s : un morceau de 3 min pèse
   environ 3 Mo. Donne-lui un nom simple, sans espace ni accent : `pluie-sur-le-temple.m4a`.
3. Mets le fichier dans ce dossier, à côté de `index.json`.
4. Ajoute une entrée à `index.json` (crée le fichier s'il n'existe pas) :

```json
{
  "tracks": [
    {
      "id": "pluie-sur-le-temple",
      "title": "Pluie sur le temple",
      "artist": "Nom de l'artiste",
      "licence": "CC BY 4.0",
      "source": "https://exemple.org/page-du-morceau",
      "file": "pluie-sur-le-temple.m4a",
      "credit": "« Pluie sur le temple » par Nom de l'artiste, CC BY 4.0",
      "gain_db": -3
    }
  ]
}
```

5. Vérifie : `cd frontend && npx vitest run src/lib/music.test.js` (le test lit `index.json` et refuse un
   champ manquant, un id en double ou un fichier absent du dossier).

## Les champs

| Champ | Obligatoire | Ce qu'il contient |
|---|---|---|
| `id` | oui | minuscules, chiffres et tirets, unique (40 caractères au plus) |
| `title` | oui | le titre montré dans la liste |
| `artist` | oui | l'artiste |
| `licence` | oui | la licence, telle que la page du morceau la donne |
| `source` | oui | le lien `https://` vers la page du morceau |
| `file` | oui | le nom du fichier dans ce dossier (`.mp3`, `.m4a`, `.aac`, `.ogg`, `.opus`, `.webm`) |
| `credit` | oui | la ligne de crédit à afficher, comme la licence la demande (titre, auteur, licence) |
| `gain_db` | non | correction de volume en dB, de -20 à 6, pour qu'un morceau fort ne passe pas au-dessus des autres |

Le crédit du morceau en cours s'affiche toujours dans le panneau de la musique, avec le lien vers sa source.
Un morceau dont l'entrée est fausse est ignoré (jamais un bouton cassé) ; un fichier introuvable est sauté.

## Comment elle joue

- Éteinte par défaut ; les choix (allumée, morceau ou tous au hasard, volume) restent sur l'appareil.
- Elle ne démarre qu'après un toucher (règle d'iOS), en fondu, et enchaîne ou reboucle les morceaux par un
  fondu enchaîné de 3 s, sans trou.
- Elle se baisse doucement sous une voix japonaise (mots, exemples, phrases des histoires) et remonte ensuite ;
  elle se met en pause sur le dojo de l'oreille, le test JLPT et la dictée d'écriture, et quand la page est cachée.
- Elle passe par sa propre chaîne Web Audio : les petits sons (`lib/sfx.js`) gardent la leur.
