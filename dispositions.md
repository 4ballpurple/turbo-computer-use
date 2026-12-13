# Dispositions mémorisées

Coordonnées dans le repère des captures computer-use (1456×819 pour l'écran 1920×1080).
Valables seulement si la fenêtre est à la même place : vérifier d'abord avec une capture à `scale: 0.3`.

## Paint (Windows 11), PLEIN ÉCRAN, pixels écran physiques (1920×1080) — utilisés par dessine.ps1

Canevas neuf 1152×648 à 100 % : coin haut-gauche (384,242).
Seau (302,88) · Ovale (512,84) · Rectangle (534,84) · Triangle (600,84)
Contour de la forme (655,88) → Aucun contour (655,134) · Contour uni (655,180)
Remplissage de la forme (655,128) → Aucun remplissage (655,174) · Remplissage uni (655,220)
Couleur 1 (761,89) · Couleur 2 (761,127) · Modifier les couleurs (1053,108)
Boîte « Modifier les couleurs » : champ hexadécimal (1076,270) · OK (804,791) · Annuler (1116,791)
Pour convertir vers le repère des captures computer-use (1456×819), diviser par 1,3187.

## Paint (Windows 11), fenêtre non maximisée, x 151-1303, y 82-730 ; canevas 1152×648 px à 100 %

Canevas visible : x 291-1163, y 219-701.

Outils : seau de remplissage (380,153) · crayon (349,153) · texte (410,153)
Formes : ligne (505,151) · ellipse (539,151) · rectangle (556,151) · rectangle arrondi (573,151) · triangle (606,151)
Remplissage des formes : menu (656,184) → « Aucun remplissage » (600,220) · « Remplissage uni » (594,255)
Emplacements couleur : couleur 1 / contour (727,155) · couleur 2 / remplissage (727,183)
Palette, rangée 1 (y 151) : noir 755 · gris 773 · bordeaux 791 · rouge 809 · orange 827 · jaune 846 · vert 864 · bleu 882 · indigo 900 · violet 918
Palette, rangée 2 (y 168) : blanc 755 · gris clair 773 · marron clair 791 · rose 809 · or 827 · jaune pâle 846 · vert clair 864 · bleu ciel 882 · bleu-gris 900 · lavande 918

Pièges de Paint :
- Une forme qu'on vient de tracer reste sélectionnée : changer de couleur la recolore. Cliquer d'abord sur un autre outil (le seau, par exemple) pour la valider.
- Ne pas commencer un glisser près de la poignée de rotation d'une forme encore sélectionnée (environ 20 px au-dessus de son cadre) : ça la déplace au lieu de tracer.
- Le choix « Remplissage uni » utilise la couleur 2 : régler les deux emplacements, puis recliquer sur la couleur 1.
- Méthode fiable pour les rectangles et triangles : tracer le contour, puis remplir l'intérieur au seau.
- Boîte « Enregistrer sous » : le champ du nom a déjà le focus → `ctrl+a`, taper le chemin complet, `Entrée`. Le dossier doit exister (le créer en PowerShell avant).
- Le bouton Fermer de Paint n'est pas exposé à `uia.ps1` : fermer avec `(Get-Process mspaint).CloseMainWindow()` une fois le fichier sauvegardé.

## Gemini (gemini.google.com), onglet Claude in Chrome, repère des captures Claude in Chrome 1568×746

Nouvelle discussion : champ de saisie (850,373).
Après la réponse et 3 crans de défilement vers le bas : image générée (612,39)-(1178,605), bouton « Modifier » en haut à droite de l'image.
Relevé le 13/12/2026 ; réutilisé tel quel au second essai.

## Calculatrice (Windows 11) : identifiants UI Automation (indépendants de la langue et de la position)

À utiliser avec `uia.ps1 -Process CalculatorApp -Steps "..." -Lire affichage -Delay 30` (`-Lancer calc` si elle est fermée).
Chiffres `num0Button` à `num9Button` · virgule `decimalSeparatorButton` · `plusButton` `minusButton` `multiplyButton` `divideButton` `equalButton`
`clearButton` (C) · `backSpaceButton` · `negateButton` · parenthèses `openParenthesisButton` `closeParenthesisButton` (mode scientifique seulement)
Calcul en chaîne valable dans les deux modes : `a + b = × c =` (le `=` intermédiaire évite la priorité des opérations du mode scientifique).
Résultat : `-Lire affichage` → « L’affichage est 222,588 ». 21 boutons + lecture en un appel (mesuré : 5 boutons en 0,3 s).
