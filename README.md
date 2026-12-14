# palette-bot : carrousels « 4 Color Combos » automatiques pour Threads (@5okahh)

Chaque jour : 4 palettes harmonieuses de 4 couleurs → carrousel de 5 images (couverture + 4 slides,
1080×1350) dans la charte sokahh → publication sur Threads avec légende et texte alternatif.

## Comment ça marche

| Fichier | Rôle |
|---|---|
| `palettes.py` | Génère les palettes (recettes : earthy, complementary, analogous, soft pop, monochrome + accent, triad muted) en OKLCH, puis cale chaque couleur sur une vraie couleur nommée : le nom affiché correspond toujours au code HEX. Une couleur déjà publiée n'est jamais réutilisée (`history.json`). |
| `render.py` | Mise en page HTML → PNG. **Toute la charte est dans le bloc `BRAND`** en haut du fichier (fond, quadrillage, accent menthe, handle, titres). |
| `post.py` | Pipeline : génération, publication via l'API Threads (carrousel), renouvellement du jeton. |
| `.github/workflows/post.yml` | Tâche quotidienne (≈ 17h37, heure de Paris) sur GitHub Actions. |
| `.github/workflows/refresh-token.yml` | Renouvelle le jeton Threads le 1er et le 15 du mois (il expire au bout de 60 jours). |

## Tester en local

```bash
pip install -r requirements.txt && python -m playwright install chromium
python post.py --render-only        # → posts/part-XX/*.png
```

## Mise en route (une fois, ~20 min)

1. **Dépôt GitHub public** : crée un repo (ex. `palette-bot`) et pousse ce dossier.
   Public, car Threads va chercher les images sur une URL publique (`raw.githubusercontent.com`).
2. **App Meta Threads** : sur developers.facebook.com, crée une app avec le cas d'usage
   « Access the Threads API », permissions `threads_basic` + `threads_content_publish`.
   Ajoute ton compte @5okahh comme testeur (Rôles de l'app), accepte l'invitation dans
   Threads (Paramètres → Compte → Autorisations du site web).
3. **Jeton longue durée** : génère un jeton utilisateur (outil « Graph API Explorer » côté Threads
   ou flux OAuth), puis échange-le contre un jeton 60 jours :
   `GET https://graph.threads.net/access_token?grant_type=th_exchange_token&client_secret=APP_SECRET&access_token=JETON_COURT`
   Ton identifiant : `GET https://graph.threads.net/v1.0/me?fields=id,username&access_token=JETON`
4. **Secrets GitHub** (Settings → Secrets and variables → Actions) :
   - `THREADS_TOKEN` : le jeton longue durée
   - `THREADS_USER_ID` : ton identifiant Threads
   - `GH_PAT` : un token GitHub fine-grained avec droit « Secrets: read & write » sur ce repo
     (pour que le renouvellement automatique du jeton puisse se mettre à jour)
5. **Interrupteur** : dans *Variables*, crée `AUTO_PUBLISH` = `true`.
   Tant qu'il n'existe pas, le workflow génère et met les images en ligne **sans publier** :
   pratique pour valider le rendu quelques jours avant de lancer la publication auto.
6. Lance un premier essai : onglet *Actions* → « Palette du jour » → *Run workflow*.

## Personnaliser

- Couleurs, typo, textes : bloc `BRAND` dans `render.py` (polices dans `fonts/`).
- Légende du post : `CAPTION` dans `post.py`.
- Fréquence / heure : ligne `cron` dans `post.yml` (en UTC).
- Style des palettes : fonction `_recipe` dans `palettes.py`.

Noms de couleurs : liste open source *color-name-list* (licence MIT), filtrée pour garder des noms
lisibles du type « Adjectif + couleur ». Polices : Inter (licence SIL OFL).
