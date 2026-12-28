<p align="center"><img src="icon.png" width="128" alt="Nomia"></p>

# Nomia

**🇫🇷 Français** · [🇬🇧 English](#english)

Nomia renomme et range automatiquement vos **films** et vos **séries** à partir de **TMDB**, **TVDB** et **OMDb**. Gratuit, pour Windows, interface en 5 langues (français, anglais, allemand, espagnol, portugais).

## Fonctionnalités

- Identification automatique à partir du nom de fichier (`S01E05`, `1x05`, année du film, étiquettes de release comme `1080p`, `WEB-DL`…)
- Sources : TMDB, TVDB (séries) et OMDb (films)
- Modèles de nommage personnalisables avec éditeur visuel et aperçu en direct : `{titre}`, `{annee}`, `{code_episode}`, `{resolution}`, `{hdr}`, `{audio}`…, parties optionnelles `< … >` et modificateurs (`|points`, `|2`…)
- Création automatique des dossiers (`Série (année)/Saison 01/…`)
- Résolution, HDR / Dolby Vision, codec audio et canaux lus dans le fichier (nécessite `ffprobe`, facultatif)
- Glisser-déposer, onglet de recherche manuelle, choix en cas de doute
- **Annulation du dernier lot** renommé

## Installation

1. Ouvrez la page [**Releases**](../../releases/latest) et téléchargez `Nomia-Setup-x.xx.exe`.
2. Lancez-le (Windows demande les droits administrateur : Nomia s'installe dans `Program Files`).
3. Si Windows SmartScreen affiche « Windows a protégé votre ordinateur », cliquez sur **Informations complémentaires** puis **Exécuter quand même**. L'installateur n'est simplement pas signé numériquement.

## Clés API (gratuites)

Nomia n'embarque **aucune clé**. Créez les vôtres et collez-les dans **Options → Clés API** :

- **TMDB** : compte gratuit sur [themoviedb.org](https://www.themoviedb.org), puis *Paramètres → API*. Source recommandée.
- **TVDB** : [thetvdb.com](https://thetvdb.com) *(facultatif ; ses conditions d'accès à l'API s'appliquent)*.
- **OMDb** : [omdbapi.com](https://www.omdbapi.com/apikey.aspx) *(facultatif, films uniquement)*.

Vos clés sont enregistrées uniquement sur votre ordinateur, dans `%APPDATA%\Nomia\config.json`.

## Lancer depuis le code source

```
pip install requests pillow tkinterdnd2 customtkinter
python nomia.pyw
```

Pour fabriquer l'exe et l'installateur : installez [Inno Setup](https://jrsoftware.org/isdl.php) puis lancez `build.bat`.

## Soutenir le projet

Nomia est et restera gratuit. S'il vous est utile, vous pouvez me soutenir via le bouton **Sponsor** de ce dépôt. C'est entièrement facultatif et ne débloque rien.

## Crédits et mentions

- Ce produit utilise l'API TMDB mais n'est ni approuvé ni certifié par TMDB. Données et images : [The Movie Database](https://www.themoviedb.org).
- Métadonnées fournies par [TheTVDB](https://thetvdb.com).
- Ce produit utilise l'API OMDb mais n'est ni approuvé ni certifié par OMDb. [omdbapi.com](https://www.omdbapi.com)
- Les noms de services appartiennent à leurs propriétaires respectifs.

## Licence

[MIT](LICENSE)

---

<a name="english"></a>
# Nomia (English)

Nomia automatically renames and organizes your **movies** and **TV series** using **TMDB**, **TVDB** and **OMDb**. Free, for Windows, available in 5 languages (French, English, German, Spanish, Portuguese).

## Features

- Automatic identification from file names (`S01E05`, `1x05`, movie year, release tags such as `1080p`, `WEB-DL`…)
- Sources: TMDB, TVDB (series) and OMDb (movies)
- Customizable naming templates with a visual editor and live preview: `{titre}`, `{annee}`, `{code_episode}`, `{resolution}`, `{hdr}`, `{audio}`…, optional parts `< … >` and modifiers (`|points`, `|2`…)
- Automatic folder creation (`Show (year)/Season 01/…`)
- Resolution, HDR / Dolby Vision, audio codec and channels read from the file (needs `ffprobe`, optional)
- Drag and drop, manual search tab, choice prompt when a match is uncertain
- **Undo the last renamed batch**

## Installation

1. Open the [**Releases**](../../releases/latest) page and download `Nomia-Setup-x.xx.exe`.
2. Run it (Windows asks for administrator rights: Nomia installs into `Program Files`).
3. If Windows SmartScreen shows "Windows protected your PC", click **More info** then **Run anyway**. The installer is simply not code-signed.

## API keys (free)

Nomia ships with **no keys**. Create your own and paste them in **Options → API keys**:

- **TMDB**: free account at [themoviedb.org](https://www.themoviedb.org), then *Settings → API*. Recommended source.
- **TVDB**: [thetvdb.com](https://thetvdb.com) *(optional; its API access terms apply)*.
- **OMDb**: [omdbapi.com](https://www.omdbapi.com/apikey.aspx) *(optional, movies only)*.

Your keys are stored only on your computer, in `%APPDATA%\Nomia\config.json`.

## Run from source

```
pip install requests pillow tkinterdnd2 customtkinter
python nomia.pyw
```

To build the exe and installer: install [Inno Setup](https://jrsoftware.org/isdl.php) and run `build.bat`.

## Support the project

Nomia is and will stay free. If you find it useful, you can support me with the **Sponsor** button on this repository. It is entirely optional and unlocks nothing.

## Credits

- This product uses the TMDB API but is not endorsed or certified by TMDB. Data and images: [The Movie Database](https://www.themoviedb.org).
- Metadata provided by [TheTVDB](https://thetvdb.com).
- This product uses the OMDb API but is not endorsed or certified by OMDb. [omdbapi.com](https://www.omdbapi.com)
- Service names belong to their respective owners.

## License

[MIT](LICENSE)
