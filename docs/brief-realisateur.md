# Brief du réalisateur — « Lisible par l'IA »

Écrit le 28/10/2026, AVANT tout objet 3D.

## Intention
12 secondes, personal branding Xipirons. Une idée : une boutique en désordre est illisible pour un agent IA ; Xipirons la range, l'agent achète.
Format repris des shorts 3D viraux (structure seulement, contenu 100 % à nous) : accroche dès la 1re seconde,
une coupe toutes les 1,5 à 2,5 s, chute vers 10 s, carton final. Pas de dialogue : tout se lit sans le son.

## Personnages
- **Bertrand (avatar caricature)** : grosse tête (×1,6), petit corps, sourire en coin. Chemise bleu nuit Xipirons (#141a4a).
  Traits à caler sur ses photos (`refs/photos/`) : peau, cheveux, barbe, lunettes → paramètres `AVATAR` dans `scripts/build_scene.py`.
- **Agent IA (robot)** : sphère blanche sur deux petites pattes, visière noire avec un écran-œil vert (#06f274),
  antenne. Expressions = ce qu'affiche l'écran : `?` (perdu), `✓` (compris).

## Décor
Épicerie fine stylisée, sans aucune marque : une étagère murale 3 niveaux, bocaux colorés, un comptoir.
Sol bois clair, mur gris très clair (#f4f4f4). Éclairage doux de studio (HDRI Poly Haven CC0) + une lumière de découpe.

## La blague visuelle
L'antenne du robot tourne comme une icône de chargement quand il ne comprend pas. Quand la boutique se range,
l'antenne s'arrête net, l'écran passe à ✓ et le robot sautille.

## Plans (30 i/s, 360 images)
| # | Images | Durée | Plan | Action | Caméra |
|---|--------|-------|------|--------|--------|
| 1 | 1–45 | 1,5 s | Gros plan robot | Écran `?` qui clignote, antenne qui tourne — accroche | Léger travelling avant |
| 2 | 46–120 | 2,5 s | Plan large boutique | Bocaux de travers, étiquettes en vrac ; le robot regarde à gauche, à droite | Fixe, légère dérive latérale |
| 3 | 121–165 | 1,5 s | Plan taille avatar | Bertrand derrière le comptoir lève la main, claquement de doigts, sourcils levés | Fixe |
| 4 | 166–255 | 3 s | Plan large | Les bocaux sautent en rangées alignées, chacun reçoit une étiquette verte | Travelling avant lent |
| 5 | 256–300 | 1,5 s | Plan moyen robot | Antenne stoppe, écran `✓`, saut de joie, il prend un bocal | Fixe, contre-plongée légère |
| 6 | 301–360 | 2 s | Gros plan avatar | Clin d'œil caméra — pose finale. Titre par-dessus (Remotion) | Léger zoom avant |

## Pose finale
Avatar de trois quarts, clin d'œil, pouce levé ; robot flou en arrière-plan avec son bocal.

## Titres (Remotion, charte Xipirons)
- Plan 1–2 : sur-titre mono « 1 agent IA sur 2 ne trouve pas vos produits » → **retiré** (chiffre non sourcé). Remplacé par « Votre boutique, vue par une IA » (JetBrains Mono, petit).
- Plan 6 : « Votre boutique est-elle lisible par l'IA ? » (Mona Sans, gras) + wordmark Xipirons.
- Couleurs : bleu nuit #141a4a, vert #06f274, blanc, noir #000.

## Son (fabriqué par script, aucun fichier tiers)
Bips de robot (plans 1–2), claquement de doigts (plan 3), « pop » à chaque bocal (plan 4), jingle montant + bip joyeux (plan 5), petit accord final (plan 6). Fond musical léger synthétisé.

## Formats
Vertical 1080×1920 (Reels, LinkedIn, WhatsApp) et horizontal 1920×1080 (site). Deux caméras par plan, même animation.
