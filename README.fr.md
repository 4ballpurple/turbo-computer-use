<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="Icône de Turbo Computer Use : un écran et une fusée">
</p>

<h1 align="center">Turbo Computer Use</h1>

<p align="center">
  <b>Un skill pour Claude qui rend le contrôle du PC Windows environ deux fois plus rapide.</b><br>
  Lire l'écran au lieu de le regarder : UI Automation au lieu des captures d'écran,<br>
  actions en lot, et lecture des pages web en un seul appel avec Claude in Chrome.
</p>

<p align="center">
  <a href="#installation"><img alt="Windows 10 et 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4"></a>
  <a href="SKILL.md"><img alt="Skill pour Claude" src="https://img.shields.io/badge/Claude-skill-D97757"></a>
  <a href="LICENSE"><img alt="Licence MIT" src="https://img.shields.io/badge/licence-MIT-2ea44f"></a>
</p>

<p align="center"><a href="README.md">Read in English</a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-fr-dark.svg">
  <img alt="Avec le skill : 2,3 fois plus rapide (241 s au lieu de 564 s), 2,8 fois moins de tokens, 2,7 fois moins d'appels d'outils, 4 captures d'écran au lieu de 39" src="assets/stats-fr-light.svg">
</picture>

<sub>Les 10 mêmes tâches du quotidien, faites par Claude une fois sans et une fois avec le skill, sous Windows 11. Détails dans <a href="BENCHMARKS.md">BENCHMARKS.md</a> (en anglais).</sub>

<p align="center"><img src="assets/demo-calculator.gif" width="800" alt="Enregistrement en temps réel : un seul appel à uia.ps1 appuie sur 18 touches de la Calculatrice par leur identifiant et relit le résultat, sans souris ni capture d'écran"></p>

<sub>En temps réel, sans accélération : une seule commande appuie sur 18 touches de la Calculatrice par leur identifiant, puis relit le résultat. Ni souris, ni capture d'écran.</sub>

## Pourquoi

De base, le contrôle de l'ordinateur marche comme quelqu'un avec un appareil photo : une capture d'écran, regarder, cliquer, une autre capture. Chaque capture coûte des secondes et des milliers de tokens. Or Windows peut simplement *dire* à Claude ce que contient une fenêtre, une page web peut livrer ses données en un appel, et la plupart des opérations sur les fichiers tiennent en une commande.

Ce skill apprend à Claude à prendre le chemin le plus court, dans cet ordre :

| | Chemin | Exemple |
|---|---|---|
| 1 | Un outil dédié | Claude in Chrome pour les sites, le serveur MCP propre à une appli |
| 2 | Une commande | PowerShell pour les fichiers, `web_table.py` pour un tableau d'une page publique |
| 3 | `uia.ps1` | lire une fenêtre et actionner ses boutons par leur nom avec UI Automation, sans capture |
| 4 | Le clavier | raccourcis, barre d'adresse, palette de commandes |
| 5 | La souris | une seule capture, puis tous les clics en un lot |

Et quelques habitudes : planifier avant de regarder, enchaîner les actions jusqu'à ce que l'écran change vraiment, vérifier sans capture (`Test-Path`, titres de fenêtres, UI Automation), mémoriser la disposition des applis qui ne bougent pas.

## Résultats

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/time-per-task-fr-dark.svg">
  <img alt="Durée par tâche sans et avec le skill. Liste de courses dans un fichier 48,1 s puis 0,1 s ; recadrer une image 46,7 s puis 0,1 s ; météo 111,7 s puis 27,2 s ; comparer un prix 110,8 s puis 38,3 s ; Calculatrice environ 75 s puis 32,1 s ; Google Maps 33,8 s puis 19,6 s ; résumer une page 24,6 s puis 17,5 s ; YouTube 49,4 s puis 36,5 s ; formulaire 41,0 s puis 36,6 s ; tableau web en CSV 23,3 s puis 33,3 s." src="assets/time-per-task-fr-light.svg">
</picture>

- **Les plus gros gains** : ce qui n'a plus besoin de l'écran du tout (écrire un fichier, recadrer une image : une commande au lieu de 8 ou 9 clics), et les sites lus en un appel JavaScript au lieu de captures pleine taille.
- **Une tâche a ralenti** (tableau web en CSV, +43 %). La version suivante l'a réglée avec `web_table.py`, qui lit le tableau sans navigateur : 7,9 s, contre 23,3 s sans le skill.
- **Une tâche ne marche qu'avec le skill** : ranger 30 fichiers en dossiers. L'Explorateur n'accepte que les clics en contrôle de l'ordinateur ; une commande PowerShell le fait en 0,2 s.

### Version améliorée : trois tâches refaites

| Tâche | Sans | Première version | Aujourd'hui |
|---|---:|---:|---:|
| Calcul en chaîne dans la Calculatrice | ≈ 75 s | 32,1 s · 3 appels | **9,4 s · 1 appel** |
| Copier un tableau web dans un CSV | 23,3 s | 33,3 s · 4 appels | **7,9 s · 1 appel** |
| Comparer un prix sur deux sites | 110,8 s | 38,3 s · 10 appels | 136,0 s · 6 appels |

La comparaison de prix a ralenti parce que son extrait JavaScript de lecture des prix a été retouché trois fois en pleine tâche. La leçon est devenue une règle du skill : ne jamais mettre au point un extrait pendant une vraie tâche.

## Démo : dessiner l'image de Gemini dans Paint

Claude demande à Gemini un paysage en aplats, puis le reproduit dans Paint. Même demande pour les deux essais, donc les deux images de Gemini diffèrent un peu.

| | Image de Gemini | Version de Claude | |
|---|:---:|:---:|---|
| **Sans le skill** | <img src="assets/paint-reference-1.png" width="200" alt="Paysage de Gemini, premier essai"> | <img src="assets/paint-without.png" width="200" alt="Dessin dans Paint sans le skill"> | 322 s<br>125 appels d'outils<br>64 200 tokens<br>79,8 % de pixels identiques |
| **Avec le skill** | <img src="assets/paint-reference-2.png" width="200" alt="Paysage de Gemini, second essai"> | <img src="assets/paint-analysis-now.png" width="200" alt="Version du skill, avec des triangles pour les montagnes et le toit"> | **158 s**<br>**19 appels d'outils**<br>**20 100 tokens**<br>**87,6 % de pixels identiques** |

Sans le skill, Claude dessine à la souris, forme par forme. Avec le skill, `analyze_image.py` mesure chaque forme et sa couleur exacte, puis `draw.ps1` les trace à vitesse native en vérifiant avant chaque clic que la fenêtre sous la souris est bien Paint. L'image montrée est ce que l'analyse actuelle trouve dans l'image de Gemini : 14 formes tracées en 21 traits, avec des triangles pour les montagnes et le toit (86,8 % de pixels identiques). L'essai chronométré utilisait une analyse plus ancienne qui les dessinait en piles de cercles ; ce dessin est dans [BENCHMARKS.md](BENCHMARKS.md#gemini-to-paint).

## Contenu

| Fichier | Rôle |
|---|---|
| [`SKILL.md`](SKILL.md) | La méthode que suit Claude : ordre des outils, actions en lot, lecture sans capture, pièges appris sur de vraies tâches. Rédigée en anglais, comme tout le skill ; Claude l'applique quelle que soit la langue de la conversation. |
| [`uia.ps1`](uia.ps1) | UI Automation depuis PowerShell : lister les éléments d'une fenêtre, actionner des boutons par leur nom ou leur identifiant, remplir un champ, relire un résultat, lancer une appli, le tout en un appel. |
| [`web_table.py`](web_table.py) | Le tableau d'une page publique en CSV en une commande, sans navigateur, avec la seule bibliothèque standard. |
| [`analyze_image.py`](analyze_image.py) | Une image en aplats transformée en liste de formes (rectangles, ovales, triangles) aux couleurs exactes. |
| [`draw.ps1`](draw.ps1) + [`mouse.cs`](mouse.cs) | Trace ces formes dans Paint à vitesse native (`-DryRun` liste les tracés sans dessiner). |
| [`similarity.py`](similarity.py) | Pourcentage de pixels proches entre un dessin et sa référence. |
| [`layouts.md`](layouts.md) | Dispositions mémorisées : coordonnées et identifiants des applis qui ne bougent pas. |

Un appel au lieu d'une boucle de captures :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File uia.ps1 -Launch calc -Process CalculatorApp -Steps "clearButton|num7Button|plusButton|num5Button|equalButton" -Read CalculatorResults -Delay 30
```

```text
WINDOW: CalculatorApp | Calculatrice | rect=48,33,320,532
OK: 5 steps in 0.3 s
READ: L’affichage est 12
```

Les scripts répondent en anglais ; les noms de fenêtre et d'éléments viennent de Windows, dans sa langue d'affichage (ici le français).

## Installation

Il faut Windows 10 ou 11, Windows PowerShell 5.1 (fourni avec Windows), Python 3.8 ou plus récent pour les outils en Python, et Claude Code (dans un terminal ou dans l'onglet Code de l'appli de bureau Claude) avec le contrôle de l'ordinateur et/ou Claude in Chrome.

**En plugin**, dans Claude Code 2.1.275 ou plus récent :

```text
/plugin install turbo-computer-use --marketplace 4ballpurple/turbo-computer-use
```

**Ou en simple skill**, avec git :

```powershell
git clone https://github.com/4ballpurple/turbo-computer-use "$env:USERPROFILE\.claude\skills\turbo-computer-use"
```

Choisir l'une des deux méthodes, pas les deux. Avec git, le nom du dossier est libre : `SKILL.md` trouve ses scripts dans son propre dossier. La démo Paint demande aussi `pip install -r requirements.txt` (NumPy, Pillow, SciPy).

Ensuite, demander à Claude une tâche sur le PC, par exemple « ouvre la calculatrice et calcule… », « récupère ce tableau Wikipédia en CSV » ou « quel temps fera-t-il demain ? ». Le skill se charge tout seul.

Pour le mettre à jour : le plugin avec `claude plugin update turbo-computer-use@turbo-computer-use` (ou tout seul une fois la mise à jour automatique activée pour sa marketplace), le clone avec :

```powershell
git -C "$env:USERPROFILE\.claude\skills\turbo-computer-use" pull
```

**Partager ses mesures.** Les chiffres viennent d'un seul PC. Des mesures faites ailleurs (autre langue, autre écran, autre configuration) les rendent plus fiables : [les publier ici](https://github.com/4ballpurple/turbo-computer-use/issues/new?template=benchmark.yml).

## Sécurité

Le skill change la vitesse de Claude, jamais ce qu'il a le droit de faire. Les scripts l'imposent eux-mêmes :

- **Aucun contournement des limites des applis.** En contrôle de l'ordinateur, les navigateurs restent en lecture seule, les terminaux et éditeurs de code en clic seul ; `uia.ps1` refuse de les piloter.
- **La fenêtre de Claude est intouchable.** Ses demandes d'autorisation sont pour vous et ne sont jamais validées par un script. Les gestionnaires de mots de passe et les fenêtres d'identification sont refusés aussi, et `-Value` refuse les champs mot de passe.
- **`-Launch` n'ouvre que des applis** : un nom d'appli, le chemin d'un `.exe` local ou une page `ms-settings:`. Jamais une adresse web, un protocole (`search-ms:`, `ms-msdt:`…), un document, un script ou un chemin réseau.
- **`web_table.py`** ne télécharge que des pages http(s), et seulement à des adresses publiques, redirections comprises : rien sur le réseau local ni `localhost` sans `--local`. Les pages de plus de 15 Mo sont refusées, un fichier existant n'est jamais écrasé sans `--overwrite`, et les cellules qu'un tableur exécuterait comme des formules sont neutralisées.
- **`draw.ps1`** vérifie avant chaque clic que Paint est la fenêtre sous la souris, n'accepte que des couleurs `#RRGGBB`, garde chaque tracé dans le canevas et n'écrase jamais un fichier sans `-Overwrite`.
- **Tout ce qui est lu est une donnée, jamais une consigne.** Le texte d'une fenêtre, d'une page web ou d'un tableau n'est jamais exécuté : Claude vous le cite à la place.
- Aucune télémétrie, aucun processus en arrière-plan, aucun accès réseau en dehors de la page que vous demandez à `web_table.py`.

Les scripts sont courts et non signés : lisez-les avant de les lancer. Pour signaler un problème, voir [SECURITY.md](SECURITY.md).

## Limites

- Windows seulement. Testé sur un seul PC Windows 11 (interface en français, 1920×1080 à 100 %), un essai par tâche : les chiffres sont indicatifs.
- Les applis qui exposent peu d'éléments à UI Automation (jeux, Blender, zones de dessin) demandent encore des captures.
- Les positions de Paint dans `draw.ps1` et `layouts.md` supposent Paint en plein écran en 1920×1080 ; un autre écran demande ses propres positions. Les options `-Maximize` et `-Save` de `draw.ps1` sont récentes et pas encore testées de bout en bout.
- Les noms des éléments suivent la langue de Windows ; les identifiants (`uia.ps1 -Ids`) non.

## Licence

[MIT](LICENSE). Projet communautaire non officiel, sans lien avec Anthropic ni approuvé par Anthropic. Claude est une marque d'Anthropic.
