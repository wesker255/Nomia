"""Traductions de Nomia : français (langue d'origine), anglais, allemand, espagnol, portugais.

tr("texte français") renvoie le texte dans la langue choisie ; un texte inconnu est renvoyé tel quel.
tr("... {n} ...", n=3) remplit aussi les champs {n}.
Pour ajouter une langue : ajoute-la dans LANGS, META, SEASON et ajoute une colonne à chaque ligne de TR.
"""
import json, os
from pathlib import Path

LANGS = {"fr": "Français", "en": "English", "de": "Deutsch", "es": "Español", "pt": "Português"}
META = {"fr": "fr-FR", "en": "en-US", "de": "de-DE", "es": "es-ES", "pt": "pt-PT"}  # langue des fiches TMDB / TVDB
SEASON = {"fr": "Saison", "en": "Season", "de": "Staffel", "es": "Temporada", "pt": "Temporada"}
ORDER = ("en", "de", "es", "pt")  # ordre des colonnes de TR (le français est la clé)

# français : (anglais, allemand, espagnol, portugais)
TR = {
    # --- démarrage / erreurs
    "Modules manquants : ": ("Missing modules: ", "Fehlende Module: ", "Módulos que faltan: ", "Módulos em falta: "),
    "\n\nOuvre l'invite de commandes et tape :\npip install ": (
        "\n\nOpen the command prompt and type:\npip install ", "\n\nÖffne die Eingabeaufforderung und gib ein:\npip install ",
        "\n\nAbre el símbolo del sistema y escribe:\npip install ", "\n\nAbra a linha de comandos e escreva:\npip install "),
    "Erreur dans Nomia :\n\n": ("Error in Nomia:\n\n", "Fehler in Nomia:\n\n", "Error en Nomia:\n\n", "Erro no Nomia:\n\n"),
    "Nomia n'a pas pu démarrer :\n\n": ("Nomia could not start:\n\n", "Nomia konnte nicht gestartet werden:\n\n",
                                        "Nomia no pudo iniciarse:\n\n", "O Nomia não conseguiu arrancar:\n\n"),
    "SxxExx introuvable": ("SxxExx not found", "SxxExx nicht gefunden", "SxxExx no encontrado", "SxxExx não encontrado"),
    "clé TMDB manquante (Options)": ("TMDB key missing (Options)", "TMDB-Schlüssel fehlt (Optionen)", "falta la clave TMDB (Opciones)", "chave TMDB em falta (Opções)"),
    "clé TVDB manquante (Options)": ("TVDB key missing (Options)", "TVDB-Schlüssel fehlt (Optionen)", "falta la clave TVDB (Opciones)", "chave TVDB em falta (Opções)"),
    "clé OMDB manquante (Options)": ("OMDB key missing (Options)", "OMDB-Schlüssel fehlt (Optionen)", "falta la clave OMDB (Opciones)", "chave OMDB em falta (Opções)"),
    "série introuvable": ("series not found", "Serie nicht gefunden", "serie no encontrada", "série não encontrada"),
    "épisode introuvable": ("episode not found", "Folge nicht gefunden", "episodio no encontrado", "episódio não encontrado"),
    "film introuvable": ("movie not found", "Film nicht gefunden", "película no encontrada", "filme não encontrado"),
    "AniDB arrive dans une prochaine version": ("AniDB is coming in a future version", "AniDB kommt in einer späteren Version",
                                                "AniDB llegará en una próxima versión", "O AniDB chegará numa próxima versão"),
    "source inconnue": ("unknown source", "unbekannte Quelle", "fuente desconocida", "fonte desconhecida"),
    "source non prise en charge": ("unsupported source", "nicht unterstützte Quelle", "fuente no compatible", "fonte não suportada"),
    "aucun résultat": ("no results", "keine Ergebnisse", "sin resultados", "sem resultados"),
    "format vide": ("empty format", "leeres Format", "formato vacío", "formato vazio"),
    # --- onglets
    "📺 Séries": ("📺 Series", "📺 Serien", "📺 Series", "📺 Séries"),
    "🎬 Films": ("🎬 Movies", "🎬 Filme", "🎬 Películas", "🎬 Filmes"),
    "✋ Manuel": ("✋ Manual", "✋ Manuell", "✋ Manual", "✋ Manual"),
    "⚙ Options": ("⚙ Options", "⚙ Optionen", "⚙ Opciones", "⚙ Opções"),
    # --- barre du haut et du bas
    "＋ Fichiers": ("＋ Files", "＋ Dateien", "＋ Archivos", "＋ Ficheiros"),
    "＋ Dossier": ("＋ Folder", "＋ Ordner", "＋ Carpeta", "＋ Pasta"),
    "Vider": ("Clear all", "Leeren", "Vaciar", "Limpar"),
    "⇄ Disposition": ("⇄ Layout", "⇄ Anordnung", "⇄ Disposición", "⇄ Disposição"),
    "Source": ("Source", "Quelle", "Fuente", "Fonte"),
    "Titre forcé (optionnel)": ("Forced title (optional)", "Erzwungener Titel (optional)", "Título forzado (opcional)", "Título forçado (opcional)"),
    "🔍 Identifier": ("🔍 Identify", "🔍 Identifizieren", "🔍 Identificar", "🔍 Identificar"),
    "🗄 Base de données…": ("🗄 Database…", "🗄 Datenbank…", "🗄 Base de datos…", "🗄 Base de dados…"),
    "✔ Renommer": ("✔ Rename", "✔ Umbenennen", "✔ Renombrar", "✔ Renomear"),
    "🧹 Vider la sélection": ("🧹 Clear selection", "🧹 Auswahl leeren", "🧹 Vaciar la selección", "🧹 Limpar a seleção"),
    "↩ Annuler le lot": ("↩ Undo batch", "↩ Stapel zurück", "↩ Deshacer lote", "↩ Anular lote"),
    "Glissez-déposez vos fichiers ou dossiers · clic droit pour plus d'actions": (
        "Drag and drop your files or folders · right-click for more actions",
        "Dateien oder Ordner hierher ziehen · Rechtsklick für weitere Aktionen",
        "Arrastra tus archivos o carpetas · clic derecho para más acciones",
        "Arraste os seus ficheiros ou pastas · clique direito para mais ações"),
    "Glisser-déposer inactif : pip install tkinterdnd2 · clic droit pour plus d'actions": (
        "Drag and drop disabled: pip install tkinterdnd2 · right-click for more actions",
        "Drag & Drop inaktiv: pip install tkinterdnd2 · Rechtsklick für weitere Aktionen",
        "Arrastrar y soltar inactivo: pip install tkinterdnd2 · clic derecho para más acciones",
        "Arrastar e largar inativo: pip install tkinterdnd2 · clique direito para mais ações"),
    "FICHIERS ACTUELS": ("CURRENT FILES", "AKTUELLE DATEIEN", "ARCHIVOS ACTUALES", "FICHEIROS ATUAIS"),
    "NOUVEAUX NOMS": ("NEW NAMES", "NEUE NAMEN", "NUEVOS NOMBRES", "NOVOS NOMES"),
    "Nom du fichier": ("File name", "Dateiname", "Nombre del archivo", "Nome do ficheiro"),
    "Affiche": ("Poster", "Poster", "Póster", "Poster"),
    "Nouveau nom": ("New name", "Neuer Name", "Nuevo nombre", "Novo nome"),
    "Statut": ("Status", "Status", "Estado", "Estado"),
    "Vidéos": ("Videos", "Videos", "Vídeos", "Vídeos"),
    # --- menu clic droit
    "🗄 Rechercher dans la base de données…": ("🗄 Search the database…", "🗄 In der Datenbank suchen…", "🗄 Buscar en la base de datos…", "🗄 Pesquisar na base de dados…"),
    "✏ Éditer le nom à la main…": ("✏ Edit the name manually…", "✏ Namen manuell bearbeiten…", "✏ Editar el nombre a mano…", "✏ Editar o nome manualmente…"),
    "✔ Valider malgré l'alerte": ("✔ Accept despite the warning", "✔ Trotz Warnung bestätigen", "✔ Validar pese a la alerta", "✔ Validar apesar do aviso"),
    "↩ Annuler l'association": ("↩ Cancel the match", "↩ Zuordnung aufheben", "↩ Cancelar la asociación", "↩ Anular a associação"),
    "☑ Tout sélectionner": ("☑ Select all", "☑ Alles auswählen", "☑ Seleccionar todo", "☑ Selecionar tudo"),
    "📂 Ouvrir le dossier": ("📂 Open folder", "📂 Ordner öffnen", "📂 Abrir la carpeta", "📂 Abrir a pasta"),
    "✖ Retirer de la liste": ("✖ Remove from list", "✖ Aus der Liste entfernen", "✖ Quitar de la lista", "✖ Remover da lista"),
    "↩ Annuler le dernier lot renommé": ("↩ Undo the last renamed batch", "↩ Letzten umbenannten Stapel zurücknehmen",
                                         "↩ Deshacer el último lote renombrado", "↩ Anular o último lote renomeado"),
    "Couper": ("Cut", "Ausschneiden", "Cortar", "Cortar"),
    "Copier": ("Copy", "Kopieren", "Copiar", "Copiar"),
    "Coller": ("Paste", "Einfügen", "Pegar", "Colar"),
    "Tout sélectionner": ("Select all", "Alles auswählen", "Seleccionar todo", "Selecionar tudo"),
    # --- statuts
    "Recherche…": ("Searching…", "Suche…", "Buscando…", "A pesquisar…"),
    "⚠ Année différente": ("⚠ Different year", "⚠ Anderes Jahr", "⚠ Año distinto", "⚠ Ano diferente"),
    "⚠ Titre différent": ("⚠ Different title", "⚠ Anderer Titel", "⚠ Título distinto", "⚠ Título diferente"),
    "Manuel": ("Manual", "Manuell", "Manual", "Manual"),
    "Prêt": ("Ready", "Bereit", "Listo", "Pronto"),
    "❓ Plusieurs possibilités": ("❓ Several possibilities", "❓ Mehrere Möglichkeiten", "❓ Varias posibilidades", "❓ Várias possibilidades"),
    "⚠ Doublon": ("⚠ Duplicate", "⚠ Duplikat", "⚠ Duplicado", "⚠ Duplicado"),
    "⚠ Existe déjà": ("⚠ Already exists", "⚠ Existiert bereits", "⚠ Ya existe", "⚠ Já existe"),
    "Prêt (dossier existant)": ("Ready (existing folder)", "Bereit (Ordner vorhanden)", "Listo (carpeta existente)", "Pronto (pasta existente)"),
    "Prêt (validé)": ("Ready (accepted)", "Bereit (bestätigt)", "Listo (validado)", "Pronto (validado)"),
    "Renommé ✔": ("Renamed ✔", "Umbenannt ✔", "Renombrado ✔", "Renomeado ✔"),
    "Nom à la main": ("Manual name", "Namen manuell", "Nombre a mano", "Nome manual"),
    "Nouveau nom (sous-dossiers avec /, sans extension) :": (
        "New name (subfolders with /, no extension):", "Neuer Name (Unterordner mit /, ohne Endung):",
        "Nuevo nombre (subcarpetas con /, sin extensión):", "Novo nome (subpastas com /, sem extensão):"),
    "Annuler": ("Cancel", "Abbrechen", "Cancelar", "Cancelar"),
    "Dernier lot annulé. Relance l'identification pour rafraîchir la liste.": (
        "Last batch undone. Run the identification again to refresh the list.",
        "Letzter Stapel rückgängig gemacht. Starte die Erkennung erneut, um die Liste zu aktualisieren.",
        "Último lote deshecho. Vuelve a identificar para actualizar la lista.",
        "Último lote anulado. Volte a identificar para atualizar a lista."),
    # --- fenêtre « base de données »
    "Base de données — recherche manuelle": ("Database — manual search", "Datenbank — manuelle Suche",
                                             "Base de datos — búsqueda manual", "Base de dados — pesquisa manual"),
    "  (+ {n} autre(s) de la même série)": ("  (+ {n} more from the same series)", "  (+ {n} weitere derselben Serie)",
                                            "  (+ {n} más de la misma serie)", "  (+ {n} mais da mesma série)"),
    "❓ Doute sur l'identification · ": ("❓ Unsure about the match · ", "❓ Zweifel bei der Erkennung · ",
                                         "❓ Duda en la identificación · ", "❓ Dúvida na identificação · "),
    "Rechercher": ("Search", "Suchen", "Buscar", "Pesquisar"),
    "Année": ("Year", "Jahr", "Año", "Ano"),
    "Titre": ("Title", "Titel", "Título", "Título"),
    "Utiliser pour {n} fichier(s)": ("Use for {n} file(s)", "Für {n} Datei(en) verwenden", "Usar para {n} archivo(s)", "Usar para {n} ficheiro(s)"),
    "Utiliser pour {n} fichier(s) → suivant": ("Use for {n} file(s) → next", "Für {n} Datei(en) verwenden → weiter",
                                               "Usar para {n} archivo(s) → siguiente", "Usar para {n} ficheiro(s) → seguinte"),
    "Passer": ("Skip", "Überspringen", "Omitir", "Saltar"),
    "Tout annuler": ("Cancel all", "Alles abbrechen", "Cancelar todo", "Cancelar tudo"),
    "{n} résultat(s).": ("{n} result(s).", "{n} Ergebnis(se).", "{n} resultado(s).", "{n} resultado(s)."),
    "Aucun résultat.": ("No results.", "Keine Ergebnisse.", "Sin resultados.", "Sem resultados."),
    "Erreur : {e}": ("Error: {e}", "Fehler: {e}", "Error: {e}", "Erro: {e}"),
    "(pas de résumé)": ("(no summary)", "(keine Zusammenfassung)", "(sin resumen)", "(sem sinopse)"),
    # --- options
    "Côte à côte": ("Side by side", "Nebeneinander", "Lado a lado", "Lado a lado"),
    "Empilé (haut / bas)": ("Stacked (top / bottom)", "Übereinander (oben / unten)", "Apilado (arriba / abajo)", "Empilhado (cima / baixo)"),
    "Identifier avec :": ("Identify with:", "Erkennen mit:", "Identificar con:", "Identificar com:"),
    "Titre en :": ("Title in:", "Titel auf:", "Título en:", "Título em:"),
    "Auto (tous les noms)": ("Auto (all titles)", "Auto (alle Titel)", "Auto (todos los títulos)", "Auto (todos os títulos)"),
    "Auto (langue des fiches)": ("Auto (metadata language)", "Auto (Sprache der Datenbank)", "Auto (idioma de las fichas)", "Auto (idioma das fichas)"),
    "Piste audio utilisée pour le nom": ("Audio track used for the name", "Für den Namen verwendete Tonspur", "Pista de audio usada para el nombre", "Faixa de áudio usada no nome"),
    "Auto : piste par défaut (+ Atmos si présent)": ("Auto: default track (+ Atmos if present)", "Auto: Standardspur (+ Atmos, falls vorhanden)", "Auto: pista predeterminada (+ Atmos si existe)", "Auto: faixa predefinida (+ Atmos se existir)"),
    "Atmos en priorité": ("Atmos first", "Atmos zuerst", "Atmos primero", "Atmos primeiro"),
    "Première piste du fichier": ("First track in the file", "Erste Spur der Datei", "Primera pista del archivo", "Primeira faixa do ficheiro"),
    "Piste avec le plus de canaux": ("Track with the most channels", "Spur mit den meisten Kanälen", "Pista con más canales", "Faixa com mais canais"),
    "Auto (selon l'écran)": ("Auto (by screen)", "Auto (je nach Bildschirm)", "Auto (según la pantalla)", "Auto (conforme o ecrã)"),
    "CLÉS API (copier-coller possible)": ("API KEYS (copy-paste allowed)", "API-SCHLÜSSEL (Einfügen möglich)",
                                          "CLAVES API (se puede copiar y pegar)", "CHAVES API (copiar e colar permitido)"),
    "PRÉFÉRENCES": ("PREFERENCES", "EINSTELLUNGEN", "PREFERENCIAS", "PREFERÊNCIAS"),
    "Langue des fiches (ex. fr-FR)": ("Data language (e.g. en-US)", "Sprache der Infos (z. B. de-DE)",
                                      "Idioma de los datos (p. ej. es-ES)", "Idioma dos dados (ex. pt-PT)"),
    "Dossier séries (vide = sur place)": ("Series folder (empty = in place)", "Serienordner (leer = am Ort)",
                                          "Carpeta de series (vacío = en su sitio)", "Pasta das séries (vazio = no local)"),
    "Dossier films (vide = sur place)": ("Movies folder (empty = in place)", "Filmordner (leer = am Ort)",
                                         "Carpeta de películas (vacío = en su sitio)", "Pasta dos filmes (vazio = no local)"),
    "Disposition des listes": ("List layout", "Anordnung der Listen", "Disposición de las listas", "Disposição das listas"),
    "Taille du texte et des listes": ("Text and list size", "Text- und Listengröße", "Tamaño del texto y de las listas", "Tamanho do texto e das listas"),
    "FORMATS DE NOMMAGE": ("NAMING FORMATS", "BENENNUNGSFORMATE", "FORMATOS DE NOMBRE", "FORMATOS DE NOMEAÇÃO"),
    "Format séries": ("Series format", "Serienformat", "Formato de series", "Formato das séries"),
    "Format films": ("Movie format", "Filmformat", "Formato de películas", "Formato dos filmes"),
    "Éditer…": ("Edit…", "Bearbeiten…", "Editar…", "Editar…"),
    "Clique sur « Éditer… » pour composer le format avec des pastilles et un aperçu en direct.": (
        "Click “Edit…” to build the format with chips and a live preview.",
        "Klicke auf „Bearbeiten…“, um das Format mit Bausteinen und Live-Vorschau zusammenzustellen.",
        "Haz clic en «Editar…» para componer el formato con fichas y una vista previa en directo.",
        "Clique em «Editar…» para compor o formato com peças e uma pré-visualização em direto."),
    "En cas de doute (plusieurs films / séries possibles), me proposer de choisir": (
        "When unsure (several possible movies / series), let me choose",
        "Bei Zweifel (mehrere Filme / Serien möglich) Auswahl anbieten",
        "En caso de duda (varias películas / series posibles), proponerme elegir",
        "Em caso de dúvida (vários filmes / séries possíveis), propor-me escolher"),
    "Ajouter la résolution au dossier de saison (Saison 01 1080p) — variable {dossier_saison}": (
        "Add the resolution to the season folder (Season 01 1080p) — variable {dossier_saison}",
        "Auflösung zum Staffelordner hinzufügen (Staffel 01 1080p) — Variable {dossier_saison}",
        "Añadir la resolución a la carpeta de temporada (Temporada 01 1080p) — variable {dossier_saison}",
        "Adicionar a resolução à pasta da temporada (Temporada 01 1080p) — variável {dossier_saison}"),
    "Créer les dossiers à côté du dossier d'origine (ajouté ou glissé), pas à l'intérieur": (
        "Create the folders next to the original (added or dropped) folder, not inside it",
        "Ordner neben dem ursprünglichen (hinzugefügten oder gezogenen) Ordner anlegen, nicht darin",
        "Crear las carpetas junto a la carpeta de origen (añadida o arrastrada), no dentro de ella",
        "Criar as pastas ao lado da pasta de origem (adicionada ou arrastada), não dentro dela"),
    "LANGUE DU LOGICIEL": ("SOFTWARE LANGUAGE", "SPRACHE DER SOFTWARE", "IDIOMA DEL PROGRAMA", "IDIOMA DO PROGRAMA"),
    "Langue de l'interface": ("Interface language", "Sprache der Oberfläche", "Idioma de la interfaz", "Idioma da interface"),
    "Mot pour « Saison » (vide = auto)": ("Word for “Season” (empty = auto)", "Wort für „Staffel“ (leer = auto)",
                                          "Palabra para «Temporada» (vacío = auto)", "Palavra para «Temporada» (vazio = auto)"),
    "Redémarrer Nomia maintenant pour appliquer la nouvelle langue ?": (
        "Restart Nomia now to apply the new language?", "Nomia jetzt neu starten, um die neue Sprache anzuwenden?",
        "¿Reiniciar Nomia ahora para aplicar el nuevo idioma?", "Reiniciar o Nomia agora para aplicar o novo idioma?"),
    "À PROPOS": ("ABOUT", "ÜBER", "ACERCA DE", "SOBRE"),
    "Renommage de films et de séries à partir de TMDB, TVDB et OMDB.": (
        "Renames movies and series using TMDB, TVDB and OMDB.", "Benennt Filme und Serien anhand von TMDB, TVDB und OMDB um.",
        "Renombra películas y series a partir de TMDB, TVDB y OMDB.", "Renomeia filmes e séries a partir do TMDB, TVDB e OMDB."),
    "Ce logiciel utilise l'API TMDB mais n'est ni approuvé ni certifié par TMDB.": (
        "This product uses the TMDB API but is not endorsed or certified by TMDB.",
        "Dieses Produkt verwendet die TMDB-API, wird von TMDB jedoch weder unterstützt noch zertifiziert.",
        "Este producto utiliza la API de TMDB pero no está respaldado ni certificado por TMDB.",
        "Este produto utiliza a API do TMDB mas não é apoiado nem certificado pelo TMDB."),
    "Métadonnées fournies par TheTVDB — https://thetvdb.com": (
        "Metadata provided by TheTVDB — https://thetvdb.com", "Metadaten von TheTVDB — https://thetvdb.com",
        "Metadatos proporcionados por TheTVDB — https://thetvdb.com", "Metadados fornecidos pelo TheTVDB — https://thetvdb.com"),
    "Ce logiciel utilise l'API OMDb mais n'est ni approuvé ni certifié par OMDb.": (
        "This product uses the OMDb API but is not endorsed or certified by OMDb.",
        "Dieses Produkt verwendet die OMDb-API, wird von OMDb jedoch weder unterstützt noch zertifiziert.",
        "Este producto utiliza la API de OMDb pero no está respaldado ni certificado por OMDb.",
        "Este produto utiliza a API do OMDb mas não é apoiado nem certificado pelo OMDb."),
    "Enregistrer": ("Save", "Speichern", "Guardar", "Guardar"),
    "Options": ("Options", "Optionen", "Opciones", "Opções"),
    "Options enregistrées.": ("Options saved.", "Einstellungen gespeichert.", "Opciones guardadas.", "Opções guardadas."),
    # --- onglet Manuel
    "🎬 Film": ("🎬 Movie", "🎬 Film", "🎬 Película", "🎬 Filme"),
    "📺 Série": ("📺 Series", "📺 Serie", "📺 Serie", "📺 Série"),
    "Nom de la série ou du film…": ("Series or movie name…", "Name der Serie oder des Films…", "Nombre de la serie o película…", "Nome da série ou do filme…"),
    "RÉSULTATS DE LA BASE": ("DATABASE RESULTS", "DATENBANK-ERGEBNISSE", "RESULTADOS DE LA BASE", "RESULTADOS DA BASE"),
    "ÉPISODES (clique un épisode pour partir de celui-ci)": (
        "EPISODES (click an episode to start from it)", "FOLGEN (Folge anklicken, um dort zu beginnen)",
        "EPISODIOS (haz clic en un episodio para empezar desde él)", "EPISÓDIOS (clique num episódio para começar a partir dele)"),
    "Diffusion": ("Aired", "Ausstrahlung", "Emisión", "Emissão"),
    "Saison": ("Season", "Staffel", "Temporada", "Temporada"),
    "Ép.": ("Ep.", "Folge", "Ep.", "Ep."),
    "Titre de l'épisode": ("Episode title", "Folgentitel", "Título del episodio", "Título do episódio"),
    "SAISIE LIBRE (si la base ne trouve rien)": ("FREE ENTRY (if the database finds nothing)", "FREIE EINGABE (wenn die Datenbank nichts findet)",
                                                 "ENTRADA LIBRE (si la base no encuentra nada)", "ENTRADA LIVRE (se a base não encontrar nada)"),
    "Nom": ("Name", "Name", "Nombre", "Nome"),
    "Ép. départ": ("Start ep.", "Start-Folge", "Ep. inicial", "Ep. inicial"),
    "Appliquer aux fichiers sélectionnés": ("Apply to selected files", "Auf ausgewählte Dateien anwenden",
                                            "Aplicar a los archivos seleccionados", "Aplicar aos ficheiros selecionados"),
    "FICHIERS DE DESTINATION": ("TARGET FILES", "ZIELDATEIEN", "ARCHIVOS DE DESTINO", "FICHEIROS DE DESTINO"),
    "Fichier": ("File", "Datei", "Archivo", "Ficheiro"),
    "→ Envoyer sur les fichiers sélectionnés": ("→ Send to selected files", "→ An ausgewählte Dateien senden",
                                                "→ Enviar a los archivos seleccionados", "→ Enviar para os ficheiros selecionados"),
    "  ou glisse un résultat / épisode sur un fichier  ·  Ctrl+C sur le résultat, Ctrl+V sur le fichier": (
        "  or drag a result / episode onto a file  ·  Ctrl+C on the result, Ctrl+V on the file",
        "  oder ein Ergebnis / eine Folge auf eine Datei ziehen  ·  Strg+C auf dem Ergebnis, Strg+V auf der Datei",
        "  o arrastra un resultado / episodio sobre un archivo  ·  Ctrl+C en el resultado, Ctrl+V en el archivo",
        "  ou arraste um resultado / episódio para um ficheiro  ·  Ctrl+C no resultado, Ctrl+V no ficheiro"),
    "Recherche": ("Search", "Suche", "Búsqueda", "Pesquisa"),
    "Saisie libre": ("Free entry", "Freie Eingabe", "Entrada libre", "Entrada livre"),
    "Saisis un nom et sélectionne des fichiers à droite.": ("Enter a name and select files on the right.", "Gib einen Namen ein und wähle rechts Dateien aus.",
                                                            "Escribe un nombre y selecciona archivos a la derecha.", "Introduza um nome e selecione ficheiros à direita."),
    "Saison et épisode doivent être des nombres.": ("Season and episode must be numbers.", "Staffel und Folge müssen Zahlen sein.",
                                                    "La temporada y el episodio deben ser números.", "A temporada e o episódio têm de ser números."),
    # --- éditeur de format (formats.py)
    "Général": ("General", "Allgemein", "General", "Geral"),
    "Films": ("Movies", "Filme", "Películas", "Filmes"),
    "Séries": ("Series", "Serien", "Series", "Séries"),
    "Titre du film ou de la série": ("Movie or series title", "Titel des Films oder der Serie", "Título de la película o serie", "Título do filme ou da série"),
    "Année de sortie": ("Release year", "Erscheinungsjahr", "Año de estreno", "Ano de estreia"),
    "Titre suivi de (année)": ("Title followed by (year)", "Titel gefolgt von (Jahr)", "Título seguido de (año)", "Título seguido de (ano)"),
    "Genre principal": ("Main genre", "Hauptgenre", "Género principal", "Género principal"),
    "Réalisateur": ("Director", "Regisseur", "Director", "Realizador"),
    "Numéro de saison": ("Season number", "Staffelnummer", "Número de temporada", "Número da temporada"),
    "Numéro d'épisode": ("Episode number", "Folgennummer", "Número de episodio", "Número do episódio"),
    "Code du type S01E05": ("Code like S01E05", "Code wie S01E05", "Código del tipo S01E05", "Código do tipo S01E05"),
    "Code du type 1x05": ("Code like 1x05", "Code wie 1x05", "Código del tipo 1x05", "Código do tipo 1x05"),
    "Date de diffusion": ("Air date", "Ausstrahlungsdatum", "Fecha de emisión", "Data de emissão"),
    "Dossier de saison : Saison 01 (+ résolution si l'option des Paramètres est activée)": (
        "Season folder: Season 01 (+ resolution if the Options setting is on)",
        "Staffelordner: Staffel 01 (+ Auflösung, wenn die Option aktiviert ist)",
        "Carpeta de temporada: Temporada 01 (+ resolución si la opción está activada)",
        "Pasta da temporada: Temporada 01 (+ resolução se a opção estiver ativada)"),
    "Résolution (1080p, 2160p…)": ("Resolution (1080p, 2160p…)", "Auflösung (1080p, 2160p…)", "Resolución (1080p, 2160p…)", "Resolução (1080p, 2160p…)"),
    "HDR10, HLG… (vide si SDR)": ("HDR10, HLG… (empty if SDR)", "HDR10, HLG… (leer bei SDR)", "HDR10, HLG… (vacío si es SDR)", "HDR10, HLG… (vazio se for SDR)"),
    "Codec audio (DD, DTS-HD MA…)": ("Audio codec (DD, DTS-HD MA…)", "Audio-Codec (DD, DTS-HD MA…)", "Códec de audio (DD, DTS-HD MA…)", "Codec de áudio (DD, DTS-HD MA…)"),
    "Canaux audio (5.1…)": ("Audio channels (5.1…)", "Audiokanäle (5.1…)", "Canales de audio (5.1…)", "Canais de áudio (5.1…)"),
    "espaces → points": ("spaces → dots", "Leerzeichen → Punkte", "espacios → puntos", "espaços → pontos"),
    "espaces → tirets": ("spaces → hyphens", "Leerzeichen → Bindestriche", "espacios → guiones", "espaços → hífenes"),
    "tout en majuscules": ("all uppercase", "alles in Großbuchstaben", "todo en mayúsculas", "tudo em maiúsculas"),
    "tout en minuscules": ("all lowercase", "alles in Kleinbuchstaben", "todo en minúsculas", "tudo em minúsculas"),
    "complète à 2 chiffres (1 → 01)": ("pad to 2 digits (1 → 01)", "auf 2 Stellen auffüllen (1 → 01)", "completa a 2 cifras (1 → 01)", "completa a 2 dígitos (1 → 01)"),
    "complète à 3 chiffres (1 → 001)": ("pad to 3 digits (1 → 001)", "auf 3 Stellen auffüllen (1 → 001)", "completa a 3 cifras (1 → 001)", "completa a 3 dígitos (1 → 001)"),
    "variable inconnue :": ("unknown variable:", "unbekannte Variable:", "variable desconocida:", "variável desconhecida:"),
    "modificateur inconnu :": ("unknown modifier:", "unbekannter Modifikator:", "modificador desconocido:", "modificador desconhecido:"),
    "accolade ou chevron mal fermé": ("unclosed brace or angle bracket", "nicht geschlossene Klammer", "llave o paréntesis angular sin cerrar", "chaveta ou ângulo por fechar"),
    "Éditeur de format": ("Format editor", "Format-Editor", "Editor de formato", "Editor de formato"),
    "Modèle de nom": ("Name template", "Namensvorlage", "Plantilla de nombre", "Modelo de nome"),
    "Cliquez sur une pastille pour l'insérer à la position du curseur.": (
        "Click a chip to insert it at the cursor position.", "Klicke auf einen Baustein, um ihn an der Cursorposition einzufügen.",
        "Haz clic en una ficha para insertarla en la posición del cursor.", "Clique numa peça para a inserir na posição do cursor."),
    "exemple": ("example", "Beispiel", "ejemplo", "exemplo"),
    "Outils": ("Tools", "Werkzeuge", "Herramientas", "Ferramentas"),
    "‹ partie optionnelle ›": ("‹ optional part ›", "‹ optionaler Teil ›", "‹ parte opcional ›", "‹ parte opcional ›"),
    "Le texte entre < > n'apparaît que si toutes les variables qu'il contient ont une valeur.": (
        "The text between < > only appears if all the variables it contains have a value.",
        "Der Text zwischen < > erscheint nur, wenn alle darin enthaltenen Variablen einen Wert haben.",
        "El texto entre < > solo aparece si todas las variables que contiene tienen valor.",
        "O texto entre < > só aparece se todas as variáveis que contém tiverem valor."),
    "À placer avant « } » :": ("Place before “}”:", "Vor „}“ einfügen:", "Colócalo antes de «}»:", "Coloque antes de «}»:"),
    "Le « / » crée un sous-dossier. Une partie optionnelle disparaît entièrement si une de ses variables est vide, par exemple < [{audio}]>.": (
        "The “/” creates a subfolder. An optional part disappears entirely if one of its variables is empty, for example < [{audio}]>.",
        "Das „/“ erzeugt einen Unterordner. Ein optionaler Teil verschwindet komplett, wenn eine seiner Variablen leer ist, z. B. < [{audio}]>.",
        "La «/» crea una subcarpeta. Una parte opcional desaparece por completo si una de sus variables está vacía, por ejemplo < [{audio}]>.",
        "A «/» cria uma subpasta. Uma parte opcional desaparece por completo se uma das suas variáveis estiver vazia, por exemplo < [{audio}]>."),
    "Exemples (double-clic pour utiliser)": ("Examples (double-click to use)", "Beispiele (Doppelklick zum Verwenden)",
                                             "Ejemplos (doble clic para usar)", "Exemplos (duplo clique para usar)"),
    "Utiliser ce format": ("Use this format", "Dieses Format verwenden", "Usar este formato", "Usar este formato"),
}

TABLE = {code: {fr: cols[i] for fr, cols in TR.items()} for i, code in enumerate(ORDER)}
cur = "fr"


def _saved():
    """Langue enregistrée dans la configuration ; None s'il n'y a pas de configuration (première utilisation)."""
    try:
        f = Path(os.getenv("APPDATA", Path.home())) / "Nomia" / "config.json"
        if not f.exists():
            return None
        return json.loads(f.read_text(encoding="utf-8")).get("interface") or "fr"  # config ancienne sans langue → français
    except (OSError, ValueError):
        return "fr"


def _system():
    """Langue du système si Nomia la connaît, sinon l'anglais."""
    code = ""
    try:
        if os.name == "nt":
            import ctypes
            buf = ctypes.create_unicode_buffer(85)
            ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85)
            code = buf.value
        else:
            code = os.environ.get("LANG", "")
    except Exception:
        pass
    return code[:2].lower() if code[:2].lower() in LANGS else "en"


def set_lang(code):
    global cur
    cur = code if code in LANGS else "fr"


def tr(text, **kw):
    out = TABLE.get(cur, {}).get(text, text)
    return out.format(**kw) if kw else out


def season_word():
    return SEASON.get(cur, "Saison")


set_lang(_saved() or _system())
