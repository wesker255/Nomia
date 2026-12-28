"""Nomia - renommage de films & séries (TMDB, TVDB, OMDB).  pip install requests pillow tkinterdnd2 customtkinter"""
import importlib.util, os, sys, traceback
from pathlib import Path as _P

_LOG = _P(os.getenv("APPDATA", _P.home())) / "Nomia" / "erreur.log"


def _fatal(msg):
    """Affiche l'erreur dans une fenêtre (pas de console avec .pyw) et l'écrit dans erreur.log."""
    try:
        _LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(_LOG, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except OSError:
        pass
    try:
        import tkinter as _tk
        from tkinter import messagebox as _mb
        r = _tk.Tk()
        r.withdraw()
        _mb.showerror("Nomia", msg[:1500])
        r.destroy()
    except Exception:
        pass


try:
    import lang
    from lang import tr, LANGS, META, season_word
except ImportError:
    _fatal("lang.py introuvable : place-le à côté de nomia.pyw. / lang.py not found: put it next to nomia.pyw.")
    sys.exit(1)

_missing = [m for m in ("requests", "customtkinter") if importlib.util.find_spec(m) is None]
if _missing:
    _fatal(tr("Modules manquants : ") + ", ".join(_missing) + tr("\n\nOuvre l'invite de commandes et tape :\npip install ") + " ".join(_missing))
    sys.exit(1)

import difflib, io, json, os, re, queue, shutil, subprocess, threading, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, simpledialog
import requests
try:
    from PIL import Image, ImageTk
except ImportError:
    Image = ImageTk = None
import customtkinter as ctk
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
except ImportError:  # pip install tkinterdnd2
    TkinterDnD = DND_FILES = None
ctk.set_appearance_mode("dark")
BASES = (ctk.CTk,) + ((TkinterDnD.DnDWrapper,) if TkinterDnD else ())
from formats import render, finish, make_env, probe, edit_format, FMT_FILM, FMT_SERIE, SAMPLES

CFG_DIR = Path(os.getenv("APPDATA", Path.home())) / "Nomia"
CFG_FILE, LOG_FILE = CFG_DIR / "config.json", CFG_DIR / "historique.json"
VIDEO = {".mkv", ".mp4", ".avi", ".m4v", ".mov", ".wmv", ".ts"}
LANG3 = {"fr": "fra", "en": "eng", "es": "spa", "de": "deu", "it": "ita", "pt": "por"}
DEFAULTS = {
    "tmdb_key": "", "tvdb_key": "", "omdb_key": "", "langue": "fr-FR",
    "fmt_serie": FMT_SERIE,
    "fmt_film": FMT_FILM,
    "dest_serie": "", "dest_film": "", "source_serie": "TMDB", "source_film": "TMDB", "disposition": "cote",
    "saison_resolution": True, "piste_audio": "auto", "choix_doute": True, "echelle": "auto", "mot_saison": "", "interface": lang.cur, "racine_source": True,
}
APP_VERSION = "1.00"
FMT_VERSION = 3  # v2 : dossiers Titre (année) / Saison ; v3 : dossier de saison avec option « résolution »
OLD_FMT = {"fmt_film": ["{titre} ({annee})< ({realisateur})> {resolution}< {hdr}>< [{audio}]>"],
           "fmt_serie": ["{titre_annee}/Saison {saison} {resolution}/{titre} - {code_episode}< - {titre_episode}>",
                         "{titre_annee}/Saison {saison|2}/{titre} - {code_episode}< - {titre_episode}>"]}


BG, PANEL, FG, MUTED, ACCENT, OK, ERR, DONE = "#0f111a", "#171a26", "#e8eaf0", "#8b90a0", "#7c6cf0", "#4ade80", "#f87171", "#60a5fa"
FIELD, HOVER = "#1f2333", "#9185ff"


SCALE, PX = 1.0, 1.0  # facteur de taille du texte / des lignes de liste (calculé par App.apply_scale)


def fs(n):
    """Taille de police mise à l'échelle."""
    return max(8, round(n * SCALE))


def screen_scale(root):
    """Échelle automatique selon la hauteur de l'écran : 1080p → 100 %, 1440p → 115 %, 4K → 130 %."""
    h = root.winfo_screenheight()
    return 1.3 if h >= 2000 else 1.15 if h >= 1300 else 1.0


def apply_theme(root):
    st = ttk.Style(root)
    st.theme_use("clam")
    root.configure(fg_color=BG)
    st.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, font=("Segoe UI", fs(10)), bordercolor=PANEL,
                 lightcolor=PANEL, darkcolor=PANEL, troughcolor=PANEL, focuscolor=ACCENT)
    st.configure("TLabelframe", background=BG, bordercolor="#2a2e3d")
    st.configure("TLabelframe.Label", background=BG, foreground=ACCENT, font=("Segoe UI", 10, "bold"))
    st.configure("TButton", background=PANEL, foreground=FG, padding=(12, 6), borderwidth=0)
    st.map("TButton", background=[("active", "#2a2e3d")])
    st.configure("Accent.TButton", background=ACCENT, foreground="white", font=("Segoe UI", 10, "bold"))
    st.map("Accent.TButton", background=[("active", "#9185ff")])
    st.configure("TEntry", fieldbackground=PANEL, foreground=FG, insertcolor=FG, padding=6)
    st.configure("TCombobox", fieldbackground=PANEL, background=PANEL, foreground=FG, arrowcolor=FG, padding=4)
    st.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", FG)])
    root.option_add("*TCombobox*Listbox.background", PANEL)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    st.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=int(68 * PX), borderwidth=0,
                 font=("Segoe UI", fs(11)))
    st.configure("Treeview.Heading", background="#232736", foreground=MUTED, padding=6, relief="flat", font=("Segoe UI", fs(10), "bold"))
    st.map("Treeview", background=[("selected", "#34325e")], foreground=[("selected", "white")])
    st.configure("Slim.Treeview", rowheight=int(26 * PX), font=("Segoe UI", fs(11)))
    st.configure("TRadiobutton", background=BG, foreground=FG)
    st.configure("TScrollbar", background="#2a2e3d", troughcolor=PANEL, arrowcolor=FG, borderwidth=0)
    st.configure("TSeparator", background=ACCENT)
    st.configure("TNotebook", background=BG, borderwidth=0)
    st.configure("TNotebook.Tab", background=BG, foreground=MUTED, padding=(18, 9), font=("Segoe UI", 11, "bold"), borderwidth=0)
    st.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", ACCENT)])


FONT, FONT_B, FONT_S = ("Segoe UI", 13), ("Segoe UI", 13, "bold"), ("Segoe UI", 11, "bold")


def card(parent, **kw):
    return ctk.CTkFrame(parent, corner_radius=14, fg_color=PANEL, **kw)


def flat(parent, **kw):
    return ctk.CTkFrame(parent, fg_color="transparent", **kw)


def btn(parent, text, cmd, accent=False, **kw):
    return ctk.CTkButton(parent, text=tr(text), command=cmd, corner_radius=10, height=34, font=FONT_B if accent else FONT,
                         fg_color=ACCENT if accent else FIELD, hover_color=HOVER if accent else "#2b3046",
                         text_color="white" if accent else FG, **kw)


def lbl(parent, text="", muted=False, small=False, **kw):
    return ctk.CTkLabel(parent, text=tr(text), font=FONT_S if small else FONT, text_color=MUTED if muted else FG, **kw)


def entry(parent, var, **kw):
    return ctk.CTkEntry(parent, textvariable=var, corner_radius=10, height=34, font=FONT, fg_color=FIELD,
                        border_width=0, text_color=FG, **kw)


def combo(parent, var, values, width=110, command=None):
    return ctk.CTkOptionMenu(parent, variable=var, values=list(values), width=width, height=34, corner_radius=10,
                             font=FONT, dropdown_font=FONT, fg_color=FIELD, button_color="#2b3046",
                             button_hover_color=ACCENT, dropdown_fg_color=PANEL, command=command)


def make_tree(parent, columns, show, selectmode, heads, slim=False, height=None):
    """Liste (Treeview) dans un conteneur, avec barre de défilement arrondie."""
    w = flat(parent)
    w.pack(fill="both", expand=True, padx=8, pady=8)
    t = ttk.Treeview(w, columns=columns, show=show, selectmode=selectmode, **({"style": "Slim.Treeview"} if slim else {}), **({"height": height} if height else {}))
    for c, (text, width) in zip(columns, heads):
        t.heading(c, text=tr(text))
        t.column(c, width=width)
    sb = ctk.CTkScrollbar(w, command=t.yview)
    sb.pack(side="right", fill="y", padx=(4, 0))
    t.configure(yscrollcommand=sb.set)
    t.pack(side="left", fill="both", expand=True)
    return t


def tmdb_img(path):
    return f"https://image.tmdb.org/t/p/w92{path}" if path else ""


class Images:
    """Charge les affiches en arrière-plan (téléchargement en thread, PhotoImage dans le thread Tk)."""
    SIZE = (44, 64)

    def __init__(self, root):
        self.root, self.cache, self.q, self.wait = root, {}, queue.Queue(), {}
        self.SIZE = (int(44 * PX), int(64 * PX))  # affiches à la taille de l'interface
        root.after(150, self.poll)

    def get(self, url, cb):
        if not (Image and url):
            return
        if url in self.cache:
            return cb(self.cache[url])
        if url in self.wait:
            return self.wait[url].append(cb)
        self.wait[url] = [cb]
        threading.Thread(target=self._dl, args=(url,), daemon=True).start()

    def _dl(self, url):
        try:
            im = Image.open(io.BytesIO(requests.get(url, timeout=15).content)).convert("RGB")
            im.thumbnail(self.SIZE)
            self.q.put((url, im))
        except Exception:
            self.q.put((url, None))

    def poll(self):
        try:
            while True:
                url, im = self.q.get_nowait()
                ph = ImageTk.PhotoImage(im) if im else None
                if ph:
                    self.cache[url] = ph
                for cb in self.wait.pop(url, []):
                    if ph:
                        cb(ph)
        except queue.Empty:
            pass
        self.root.after(150, self.poll)


def clean(s):
    return re.sub(r'[<>:"/\\|?*]', "", str(s)).strip(" .")


class Ask(Exception):
    """Identification douteuse (plusieurs possibilités) : l'utilisateur doit choisir."""


def tidy(s):
    return re.sub(r"\s+", " ", re.sub(r"[._]+", " ", s)).strip(" -")


def parse_serie(stem):
    m = re.search(r"[sS](\d{1,2})[ ._-]*[eE](\d{1,3})", stem) or re.search(r"\b(\d{1,2})x(\d{2,3})\b", stem)
    if not m:
        raise ValueError(tr("SxxExx introuvable"))
    return tidy(stem[:m.start()]), int(m.group(1)), int(m.group(2))


RELEASE_TAG = re.compile(r"[\s._\-\[\(](?:2160p|1080p|720p|576p|480p|4k|uhd|x26[45]|h[ .]?26[45]|hevc|avc|blu-?ray|bdrip|brrip|"
                         r"remux|web-?dl|webrip|hdtv|dvdrip|hdr10?|hdr|dv|dovi|dolby|atmos|truehd|dts|ddp?[ .]?\d|aac|multi|"
                         r"vff|vfq|vf2|vfi|vostfr|truefrench|french|subfrench|extended|unrated|imax|repack|proper)\b.*", re.I)


def parse_film(stem):
    stem = re.sub(r"[\s._\-]t\d{1,3}$", "", stem.strip(), flags=re.I)  # suffixe MakeMKV (-t00, _t02)
    m = re.search(r"[\.\s\(\[]((?:19|20)\d{2})(?=[\.\s\)\]]|$)", stem)
    if m:
        return tidy(stem[:m.start()]), m.group(1)
    return tidy(RELEASE_TAG.sub("", stem)), ""


class Api:
    def __init__(self, cfg):
        self.cfg, self._tvdb_token, self._cache = cfg, None, {}

    def _tmdb(self, path, **p):
        key = self.cfg["tmdb_key"]
        if not key:
            raise ValueError(tr("clé TMDB manquante (Options)"))
        params = {"language": self.cfg["langue"], **p}
        ck = (path, tuple(sorted((k, str(v)) for k, v in params.items())))
        if ck not in self._cache:  # mémoire de la session : évite de redemander la même fiche pour chaque épisode
            r = requests.get("https://api.themoviedb.org/3" + path, timeout=15, params={"api_key": key, **params})
            r.raise_for_status()
            self._cache[ck] = r.json()
        return self._cache[ck]

    def _lg(self, lang):
        """Langue demandée pour les titres : 'auto' / vide = langue des fiches des Options."""
        return self.cfg["langue"] if not lang or lang == "auto" else lang

    @staticmethod
    def _variants(q):
        """Formulations de plus en plus courtes d'un titre : « Hunger Game, La Révolte, part 2 » →
        titre entier, sans « part 2 », « Hunger Game La Révolte », « Hunger Game »…"""
        q = re.sub(r"\s+", " ", q).strip()
        nop = re.sub(r"[\s,:-]*\b(?:part|partie|pt|vol|volume|chapitre|chapter)\.?\s*\d+\b", "", q, flags=re.I).strip(" ,:-")
        segs = [x.strip() for x in re.split(r"\s*[,:;–—]\s*|\s+-\s+", nop) if x.strip()]
        out = [q, nop] + [" ".join(segs[:k]) for k in range(len(segs), 0, -1)]
        words = nop.split()
        out += [" ".join(words[:k]) for k in range(len(words) - 1, 1, -1)]
        return [v for v in dict.fromkeys(x.strip(" ,:-") for x in out) if v]

    @staticmethod
    def _score(query, r):
        """Ressemblance entre la recherche et une fiche (titre, titre original) ; bonus si le numéro (part 2) correspond."""
        norm = lambda x: re.sub(r"[^a-z0-9]", "", (x or "").lower())
        names = [r.get(k) for k in ("title", "original_title", "name", "original_name") if r.get(k)]
        if not names:
            return 0
        sc = max(difflib.SequenceMatcher(None, norm(query), norm(n)).ratio() for n in names)
        nums = set(re.findall(r"\b\d+\b", query)) - {"19", "20"}
        if nums and any(nums & set(re.findall(r"\b\d+\b", n)) for n in names):
            sc += 0.08
        return sc

    def _tmdb_search(self, kind, query, ident="auto", **p):
        """Recherche TMDB « intelligente » : essaie des formulations de plus en plus courtes du titre,
        cherche dans la langue des fiches ET en anglais (titres originaux compris), fusionne et classe
        les résultats selon leur ressemblance avec la recherche d'origine."""
        langs = list(dict.fromkeys([self._lg(None), "en-US"] if ident == "auto" else [ident]))
        seen, out = set(), []
        for n, v in enumerate(self._variants(query)):
            for lg in langs:
                for r in self._tmdb(f"/search/{kind}", query=v, language=lg, **p)["results"]:
                    if r["id"] not in seen:
                        seen.add(r["id"])
                        out.append(r)
            best = max((self._score(query, r) for r in out), default=0)
            if (out and best >= 0.75) or n >= 5:
                break
        out.sort(key=lambda r: -round(self._score(query, r), 2))  # tri stable : à égalité, l'ordre de TMDB est gardé
        return out

    def _loc_title(self, kind, d, lang):
        """Titre dans la langue demandée ; si la fiche n'est pas traduite, cherche la traduction TMDB."""
        field = "title" if kind == "movie" else "name"
        t, lg = d.get(field) or "", self._lg(lang)
        if d.get("original_language") == lg[:2] or t != d.get("original_" + field):
            return t
        try:
            trs = self._tmdb(f"/{kind}/{d['id']}/translations")["translations"]
        except Exception:
            return t
        cand = [x for x in trs if x.get("iso_639_1") == lg[:2] and (x.get("data") or {}).get(field)]
        best = next((x for x in cand if x.get("iso_3166_1") == lg[-2:]), cand[0] if cand else None)
        return best["data"][field] if best else t

    def _tvdb(self, path, **p):
        if not self.cfg["tvdb_key"]:
            raise ValueError(tr("clé TVDB manquante (Options)"))
        if not self._tvdb_token:
            r = requests.post("https://api4.thetvdb.com/v4/login", json={"apikey": self.cfg["tvdb_key"]}, timeout=15)
            r.raise_for_status()
            self._tvdb_token = r.json()["data"]["token"]
        r = requests.get("https://api4.thetvdb.com/v4" + path, params=p, timeout=15,
                         headers={"Authorization": f"Bearer {self._tvdb_token}"})
        r.raise_for_status()
        return r.json()["data"]

    def serie(self, src, title, s, e, pick=None, lang=None, ident="auto"):
        """Retourne un dict : n, y, t, airdate."""
        if pick and pick.get("src") == "manuel":
            return dict(n=pick["n"], y=pick.get("y", ""), t="", airdate="", poster="")
        if src == "TMDB":
            res = [dict(id=pick["id"], name=pick["n"], first_air_date=pick["y"])] if pick else self._tmdb_search("tv", title, ident)
            if not res:
                raise ValueError(tr("série introuvable"))
            lg = self._lg(lang)
            det = self._tmdb(f"/tv/{res[0]['id']}", language=lg)
            eps = self._tmdb(f"/tv/{res[0]['id']}/season/{s}", language=lg)["episodes"]
            ep = next((x for x in eps if x["episode_number"] == e), None)
            if ep is None:
                raise ValueError(tr("épisode introuvable"))
            return dict(n=self._loc_title("tv", det, lg) or res[0]["name"], orig=det.get("original_name", ""),
                        y=(det.get("first_air_date") or res[0].get("first_air_date") or "")[:4], t=ep["name"],
                        airdate=ep.get("air_date") or "",
                        poster=(pick or {}).get("poster") or tmdb_img(det.get("poster_path") or res[0].get("poster_path")))
        if src == "TVDB":
            res = [dict(tvdb_id=pick["id"], name=pick["n"], year=pick["y"])] if pick else self._tvdb("/search", query=title, type="series")
            if not res:
                raise ValueError(tr("série introuvable"))
            lang = LANG3.get(self._lg(lang)[:2], "eng")
            d = self._tvdb(f"/series/{res[0]['tvdb_id']}/episodes/default/{lang}", season=s, page=0)
            ep = next((x for x in d["episodes"] if x["number"] == e and x.get("seasonNumber", s) == s), None)
            if ep is None:
                raise ValueError(tr("épisode introuvable"))
            return dict(n=(d.get("series") or {}).get("name") or res[0]["name"], y=res[0].get("year", ""),
                        t=ep["name"], airdate=ep.get("aired") or "",
                        poster=(pick or {}).get("poster") or res[0].get("image_url", ""))
        raise ValueError(tr("AniDB arrive dans une prochaine version"))

    def film(self, src, title, year, pick=None, lang=None, ident="auto"):
        """Retourne un dict : n, y, director, genre."""
        if pick and pick.get("src") == "manuel":
            return dict(n=pick["n"], y=pick.get("y", ""), director="", genre="", poster="")
        if src == "TMDB":
            p = {"query": title, **({"year": year} if year else {})}  # noqa
            res = [{"id": pick["id"]}] if pick else self._tmdb_search("movie", **p, ident=ident)
            if not res and year and not pick:  # année erronée dans le nom du fichier : on réessaie sans
                res = self._tmdb_search("movie", title, ident)
            if not res:
                raise ValueError(tr("film introuvable"))
            d = self._tmdb(f"/movie/{res[0]['id']}", append_to_response="credits", language=self._lg(lang))
            crew = d.get("credits", {}).get("crew", [])
            return dict(n=self._loc_title("movie", d, lang), orig=d.get("original_title", ""), y=(d.get("release_date") or year)[:4],
                        director=next((c["name"] for c in crew if c["job"] == "Director"), ""),
                        genre=(d.get("genres") or [{}])[0].get("name", ""), poster=tmdb_img(d.get("poster_path")))
        if src == "OMDB":
            if not self.cfg["omdb_key"]:
                raise ValueError(tr("clé OMDB manquante (Options)"))
            omdb = lambda q: requests.get("https://www.omdbapi.com/", timeout=15, params=q | {"apikey": self.cfg["omdb_key"]}).json()
            r = omdb({"i": pick["id"]} if pick else {"t": title, "y": year})
            if r.get("Response") != "True" and not pick and self.cfg.get("tmdb_key"):
                # OMDB ne connaît que les titres anglais : on retrouve le titre original / anglais via TMDB
                try:
                    hit = self._tmdb_search("movie", title, ident, **({"year": year} if year else {}))[0]
                    en = self._tmdb(f"/movie/{hit['id']}", language="en-US")
                    r = omdb({"t": en.get("title") or hit.get("original_title"), "y": (en.get("release_date") or "")[:4]})
                except Exception:
                    pass
            if r.get("Response") != "True":
                raise ValueError(r.get("Error", tr("film introuvable")))
            return dict(n=r["Title"], y=r["Year"][:4], director=r.get("Director", "").split(",")[0].replace("N/A", ""),
                        genre=r.get("Genre", "").split(",")[0].replace("N/A", ""),
                        poster=r.get("Poster", "") if r.get("Poster", "").startswith("http") else "")
        raise ValueError(tr("source inconnue"))

    def episodes(self, src, pick):
        """Épisodes d'une série : liste de dict(s, e, t, airdate)."""
        if src == "TMDB":
            out = []
            for sn in range(1, self._tmdb(f"/tv/{pick['id']}").get("number_of_seasons", 0) + 1):
                for x in self._tmdb(f"/tv/{pick['id']}/season/{sn}").get("episodes", []):
                    out.append(dict(s=sn, e=x["episode_number"], t=x["name"], airdate=x.get("air_date") or ""))
            return out
        if src == "TVDB":
            lang = LANG3.get(self.cfg["langue"][:2], "eng")
            d = self._tvdb(f"/series/{pick['id']}/episodes/default/{lang}", page=0)
            return [dict(s=x["seasonNumber"], e=x.get("number", 0), t=x.get("name") or "", airdate=x.get("aired") or "")
                    for x in d["episodes"] if x.get("seasonNumber")]
        raise ValueError(tr("source non prise en charge"))

    def search(self, mode, src, query, year="", ident="auto"):
        """Recherche manuelle : liste de dict(id, n, y, info)."""
        if mode == "serie":
            if src == "TMDB":
                return [dict(id=r["id"], n=r["name"], y=(r.get("first_air_date") or "")[:4], info=r.get("overview", ""),
                             poster=tmdb_img(r.get("poster_path")))
                        for r in self._tmdb_search("tv", query, ident)]
            if src == "TVDB":
                return [dict(id=r["tvdb_id"], n=r["name"], y=r.get("year", ""), info=r.get("overview", ""),
                             poster=r.get("image_url") or r.get("thumbnail") or "")
                        for r in self._tvdb("/search", query=query, type="series")]
            raise ValueError(tr("AniDB arrive dans une prochaine version"))
        if src == "TMDB":
            return [dict(id=r["id"], n=r["title"], y=(r.get("release_date") or "")[:4], info=r.get("overview", ""),
                         poster=tmdb_img(r.get("poster_path")))
                    for r in self._tmdb_search("movie", query, ident, **({"year": year} if year else {}))]
        if not self.cfg["omdb_key"]:
            raise ValueError(tr("clé OMDB manquante (Options)"))
        r = requests.get("https://www.omdbapi.com/", timeout=15,
                         params={"s": query, "type": "movie", "apikey": self.cfg["omdb_key"], **({"y": year} if year else {})}).json()
        if r.get("Response") != "True":
            raise ValueError(r.get("Error", tr("aucun résultat")))
        return [dict(id=x["imdbID"], n=x["Title"], y=x["Year"][:4], info="",
                     poster=x["Poster"] if x.get("Poster", "").startswith("http") else "") for x in r["Search"]]


class Panel(ctk.CTkFrame):
    KIND_TAG = {"ok": "ok", "manuel": "manuel", "err": "err", "warn": "err", "ask": "ask", "done": "done"}

    def __init__(self, master, app, mode):
        super().__init__(master, fg_color="transparent")
        self.app, self.mode, self.files, self.q = app, mode, {}, queue.Queue()
        self.picks, self.res, self._busy, self._amb, self.roots = {}, {}, False, {}, {}
        self.srcs = ["TMDB", "TVDB", "AniDB"] if mode == "serie" else ["TMDB", "OMDB"]
        saved = app.cfg[f"source_{mode}"]
        self.src = tk.StringVar(value=self.srcs[0])  # TMDB par défaut à chaque lancement (source prioritaire)
        bar = flat(self)
        bar.pack(fill="x", pady=(4, 0))
        for text, cmd, w in (("＋ Fichiers", self.add_files, 110), ("＋ Dossier", self.add_dir, 105), ("Vider", self.clear, 70)):
            btn(bar, text, cmd, width=w).pack(side="left", padx=(0, 6))
        btn(bar, "⇄ Disposition", app.toggle_layout, width=125).pack(side="left", padx=6)
        combo(bar, self.src, self.srcs, width=100).pack(side="right")
        lbl(bar, "Source", muted=True).pack(side="right", padx=8)
        row = flat(self)
        row.pack(fill="x", pady=10)
        lbl(row, "Titre forcé (optionnel)", muted=True).pack(side="left", padx=(0, 10))
        self.forced = tk.StringVar()
        entry(row, self.forced).pack(side="left", fill="x", expand=True)
        # barre du bas packée AVANT la liste : elle reste toujours visible
        foot = flat(self)
        foot.pack(side="bottom", fill="x", pady=(10, 0))
        btn(foot, "🔍 Identifier", self.identify, width=120).pack(side="left")
        btn(foot, "🗄 Base de données…", self.open_db, width=170).pack(side="left", padx=6)
        btn(foot, "✔ Renommer", self.rename, accent=True, width=130).pack(side="left")
        btn(foot, "🧹 Vider la sélection", self.remove, width=190).pack(side="left", padx=6)
        btn(foot, "↩ Annuler le lot", app.undo, width=140).pack(side="right")
        hint = ("Glissez-déposez vos fichiers ou dossiers · clic droit pour plus d'actions" if DND_FILES
                else "Glisser-déposer inactif : pip install tkinterdnd2 · clic droit pour plus d'actions")
        lbl(self, hint, muted=True).pack(side="bottom", anchor="w", pady=(6, 0))
        self.body = flat(self)
        self.body.pack(fill="both", expand=True)
        self.fa, self.fb = card(self.body), card(self.body)
        for fr, title, key, opts, lab in ((self.fa, "FICHIERS ACTUELS", "ident", LANGOPT_ID, "Identifier avec :"),
                                          (self.fb, "NOUVEAUX NOMS", "titre", LANGOPT_TITLE, "Titre en :")):
            h = flat(fr)
            h.pack(fill="x", padx=16, pady=(10, 0))
            lbl(h, title, muted=True, small=True).pack(side="left")
            var = tk.StringVar(value=next((k for k, v in opts.items() if v == app.cfg.get(f"{key}_lang_{mode}", "auto")), next(iter(opts))))
            setattr(self, "lg_" + key, (var, opts))
            combo(h, var, list(opts), width=200, command=self._lang_changed).pack(side="right")
            lbl(h, lab, muted=True, small=True).pack(side="right", padx=(0, 8))
        wa, wb = flat(self.fa), flat(self.fb)
        wa.pack(fill="both", expand=True, padx=8, pady=8)
        wb.pack(fill="both", expand=True, padx=8, pady=8)
        self.old = ttk.Treeview(wa, columns=("old",), show="headings", selectmode="extended")
        self.old.heading("old", text=tr("Nom du fichier"))
        self.old.column("old", width=300)
        sb = ctk.CTkScrollbar(wb, command=lambda *a: self.new.yview(*a))
        self.new = ttk.Treeview(wb, columns=("new", "st"), show="tree headings", selectmode="extended")
        self.new.heading("#0", text=tr("Affiche"))
        self.new.column("#0", width=64, stretch=False)
        for c, t, w in (("new", "Nouveau nom", 520), ("st", "Statut", 130)):
            self.new.heading(c, text=tr(t))
            self.new.column(c, width=w)
        sb.pack(side="right", fill="y", padx=(4, 0))
        self.old.pack(fill="both", expand=True)
        self.new.pack(side="left", fill="both", expand=True)
        self.old.configure(yscrollcommand=self._yscroll(self.old, self.new))
        self.new.configure(yscrollcommand=self._yscroll(self.new, self.old, sb))
        self.old.bind("<<TreeviewSelect>>", self._sync(self.old, self.new))
        self.new.bind("<<TreeviewSelect>>", self._sync(self.new, self.old))
        for tag, col in (("ok", OK), ("err", ERR), ("done", DONE), ("manuel", "#c4b5fd"), ("ask", "#fbbf24")):
            self.new.tag_configure(tag, foreground=col)
        self.menu = tk.Menu(self, tearoff=0, bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground="white", bd=0)
        for label, cmd in (("🔍 Identifier", self.identify), ("🗄 Rechercher dans la base de données…", self.open_db),
                           ("✏ Éditer le nom à la main…", self.edit_name), ("✔ Valider malgré l'alerte", self.approve),
                           ("↩ Annuler l'association", self.reset_assoc), ("-", None),
                           ("☑ Tout sélectionner", self.select_all), ("📂 Ouvrir le dossier", self.open_folder),
                           ("✖ Retirer de la liste", self.remove), ("-", None),
                           ("↩ Annuler le dernier lot renommé", app.undo)):
            self.menu.add_separator() if cmd is None else self.menu.add_command(label=tr(label), command=cmd)
        for t in (self.old, self.new):
            t.bind("<Button-3>", self.popup)
            t.bind("<Button-1>", self._click_empty, add="+")  # clic dans le vide de la liste = tout sélectionner
            t.bind("<Control-a>", lambda _: (self.select_all(), "break")[1])
            t.bind("<Delete>", lambda _: self.remove())
            if DND_FILES:
                t.drop_target_register(DND_FILES)
                t.dnd_bind("<<Drop>>", lambda ev: self.add_paths(self.tk.splitlist(ev.data)))
        self.set_layout(app.cfg["disposition"])
        self.after(150, self.poll)

    def set_layout(self, layout):
        for w in (self.fa, self.fb):
            w.grid_forget()
        for i in range(2):
            self.body.rowconfigure(i, weight=0)
            self.body.columnconfigure(i, weight=0)
        if layout == "cote":
            self.fa.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
            self.fb.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
            self.body.rowconfigure(0, weight=1)
            self.body.columnconfigure(0, weight=2)
            self.body.columnconfigure(1, weight=3)
        else:
            self.fa.grid(row=0, column=0, sticky="nsew", pady=(0, 7))
            self.fb.grid(row=1, column=0, sticky="nsew", pady=(7, 0))
            self.body.columnconfigure(0, weight=1)
            self.body.rowconfigure(0, weight=1)
            self.body.rowconfigure(1, weight=1)

    def _yscroll(self, me, other, sb=None):
        def f(a, b):
            if sb:
                sb.set(a, b)
            if abs(other.yview()[0] - float(a)) > 1e-6:
                other.yview_moveto(a)
        return f

    def _sync(self, me, other):
        def f(_):
            if tuple(other.selection()) != tuple(me.selection()):  # évite une boucle infinie d'événements
                other.selection_set(me.selection())
        return f

    def sel(self):
        return self.new.selection()

    def target(self, iid, new):
        dest = self.app.cfg[f"dest_{self.mode}"]
        if dest:
            return Path(dest) / new
        # sur place : si le fichier est déjà dans le bon dossier (Film (année), Série/Saison…), on n'en recrée pas un autre
        base = self.roots.get(iid) if self.app.cfg["racine_source"] else None  # racine = à côté du dossier d'origine
        if self.mode == "serie" and base:  # séries : toujours Série/Saison/épisodes à la racine, même si un dossier existe déjà
            return base / new
        cur, dirs = self.files[iid].parent, new.split("/")[:-1]
        norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
        anc = [cur, *cur.parents]
        for m in range(len(dirs) - 1, -1, -1):  # on cherche d'abord la correspondance la plus profonde
            if len(anc) > m and all(norm(anc[i].name) == norm(dirs[m - i]) for i in range(m + 1)):
                return anc[m].parent / new
        return (base or cur) / new

    # --- ajout / retrait de fichiers
    def add_paths(self, paths):
        for p in map(Path, paths):
            for f in (sorted(p.rglob("*")) if p.is_dir() else [p]):
                if f.suffix.lower() in VIDEO and f not in self.files.values():
                    iid = self.new.insert("", "end", values=("", ""))
                    self.old.insert("", "end", iid=iid, values=(f.name,))
                    self.files[iid] = f
                    if p.is_dir():  # dossier ajouté : les nouveaux dossiers seront créés à côté de lui
                        self.roots[iid] = p.parent
        self.refresh()

    def add_files(self):
        self.add_paths(filedialog.askopenfilenames(filetypes=[(tr("Vidéos"), " ".join("*" + e for e in VIDEO))]))

    def add_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.add_paths([d])

    def clear(self):
        self.select_all()
        self.remove()

    def remove(self):
        for iid in self.sel():
            for d in (self.files, self.picks, self.res, self.roots):
                d.pop(iid, None)
            self.old.delete(iid)
            self.new.delete(iid)
        self.refresh()

    def _click_empty(self, ev):
        """Un clic dans la zone vide de la liste (sous les lignes) sélectionne tout."""
        if ev.widget.identify_region(ev.x, ev.y) == "nothing":
            self.select_all()
            return "break"

    def select_all(self):
        self.new.selection_set(self.new.get_children())

    def popup(self, ev):
        iid = ev.widget.identify_row(ev.y)
        if iid and iid not in self.sel():
            self.new.selection_set(iid)
        self.menu.configure(font=("Segoe UI", fs(12)))  # menu à la taille de l'interface
        self.menu.tk_popup(ev.x_root, ev.y_root)

    def open_folder(self):
        if self.sel():
            p = self.files[self.sel()[0]].parent
            os.startfile(p) if hasattr(os, "startfile") else subprocess.Popen(["xdg-open", str(p)])

    # --- identification
    def identify(self):
        self.identify_items(self.sel() or self.new.get_children())

    def lang_codes(self):
        """(langue d'identification, langue du titre) choisies dans les deux encadrés — 'auto' ou un code TMDB (fr-FR…)."""
        (v1, o1), (v2, o2) = self.lg_ident, self.lg_titre
        return o1[v1.get()], o2[v2.get()]

    def _lang_changed(self, _=None):
        ident, titre = self.lang_codes()
        self.app.cfg[f"ident_lang_{self.mode}"], self.app.cfg[f"titre_lang_{self.mode}"] = ident, titre
        self.app.save_cfg()
        self._amb.clear()
        if self.files:
            self.identify_items(self.new.get_children())

    def identify_items(self, items):
        items = list(items)
        for iid in items:
            self.res[iid] = dict(new="", st="Recherche…", kind="none")
        self.refresh()
        threading.Thread(target=self._work, args=(items, self.src.get(), self.forced.get().strip(), *self.lang_codes()),
                         daemon=True).start()

    def open_db(self):
        items = self.sel() or self.new.get_children()
        if items:
            DbDialog.start(self, items)

    def assign(self, picks):
        """Associe un choix manuel (dict iid -> pick) puis relance l'identification."""
        self.picks.update(picks)
        self.identify_items(picks)

    def _work(self, items, src, forced, ident="auto", titre="auto"):
        cfg = self.app.cfg
        norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
        doubts = []  # fichiers à faire choisir par l'utilisateur
        for iid in items:
            p, pk = self.files[iid], self.picks.get(iid)
            try:
                warn = ""
                if self.mode == "serie":
                    if pk and pk.get("ep"):
                        t, (s, e) = tidy(p.stem), pk["ep"]
                    else:
                        t, s, e = parse_serie(p.stem)
                    if cfg["choix_doute"] and not pk and not forced and self._ambiguous(src, t, "", ident):
                        raise Ask()
                    d = self.app.api.serie(pk["src"] if pk else src, forced or t, s, e, pk, titre, ident)
                    d.update(s=s, e=e)
                else:
                    t, y = parse_film(p.stem)
                    if cfg["choix_doute"] and not pk and not forced and self._ambiguous(src, t, y, ident):
                        raise Ask()
                    d = self.app.api.film(pk["src"] if pk else src, forced or t, y, pk, titre, ident)
                    if y and str(d.get("y", "")).isdigit() and abs(int(y) - int(d["y"])) > 1:
                        warn = "⚠ Année différente"
                if not pk and not forced and max(difflib.SequenceMatcher(None, norm(t), norm(x)).ratio()
                                                 for x in (d["n"], d.get("orig") or d["n"])) < 0.5:
                    warn = warn or "⚠ Titre différent"
                d.update(probe(p, cfg.get("piste_audio", "auto")))
                new = finish(render(cfg[f"fmt_{self.mode}"], make_env(d, cfg["saison_resolution"], cfg["mot_saison"] or season_word())))
                if not new:
                    raise ValueError(tr("format vide"))
                manual = bool(pk and pk["src"] == "manuel")
                if warn and not pk:
                    doubts.append(iid)
                self.q.put((iid, new + p.suffix.lower(), "Manuel" if manual else warn or "Prêt",
                            "manuel" if manual else "warn" if warn else "ok", d.get("poster", "")))
            except Ask:
                doubts.append(iid)
                self.q.put((iid, "", "❓ Plusieurs possibilités", "ask", ""))
            except Exception as ex:
                self.q.put((iid, "", f"⚠ {ex}", "err", ""))
        if doubts and cfg["choix_doute"]:
            self.q.put((None, doubts, "", "ask_batch", ""))

    def _ambiguous(self, src, title, year, ident="auto"):
        """Vrai si plusieurs résultats de la base portent (presque) le même titre : remakes, séries homonymes…"""
        norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
        key = (self.mode, src, norm(title), year, ident)
        if key not in self._amb:
            try:
                cands = self.app.api.search(self.mode, src, title, year, ident)
            except Exception:
                return False
            close = [c for c in cands if difflib.SequenceMatcher(None, norm(title), norm(c["n"])).ratio() >= 0.85
                     and not (year and str(c["y"]).isdigit() and abs(int(c["y"]) - int(year)) > 1)]
            self._amb[key] = len(close) > 1
        return self._amb[key]

    def poll(self):
        got, ask = False, []
        try:
            while True:
                iid, new, st, kind, poster = self.q.get_nowait()
                if kind == "ask_batch":
                    ask = [i for i in new if i in self.files]
                    continue
                if iid in self.files:
                    self.res[iid] = dict(new=new, st=st, kind=kind)
                    self.app.images.get(poster, lambda ph, i=iid: self.new.exists(i) and self.new.item(i, image=ph))
                    got = True
        except queue.Empty:
            pass
        if got:
            self.refresh()
        if ask:  # identification douteuse : on propose les possibilités, un choix à la fois
            DbDialog.start(self, ask)
        self.after(150, self.poll)

    def refresh(self):
        """Affiche les résultats et détecte les problèmes (doublons, fichier déjà présent)."""
        targets = {}
        for iid, r in self.res.items():
            if r["kind"] in ("ok", "manuel") and iid in self.files:
                targets.setdefault(self.target(iid, r["new"]), []).append(iid)
        for iid in self.new.get_children():
            r = self.res.get(iid) or dict(new="", st="", kind="none")
            kind, st = r["kind"], r["st"]
            if kind in ("ok", "manuel"):
                t = self.target(iid, r["new"])
                if len(targets[t]) > 1:
                    kind, st = "err", "⚠ Doublon"
                elif t.exists() and t != self.files[iid]:
                    kind, st = "err", "⚠ Existe déjà"
                elif "/" in r["new"] and t.parent == self.files[iid].parent and st == "Prêt":
                    st = "Prêt (dossier existant)"
            r["eff"] = kind
            self.new.set(iid, "new", r["new"])
            self.new.set(iid, "st", tr(st))
            self.new.item(iid, tags=(self.KIND_TAG.get(kind, ""),))
        if self.app.manual:
            self.app.manual.refresh_target()

    # --- actions du menu
    def approve(self):
        for iid in self.sel():
            r = self.res.get(iid)
            if r and r["kind"] == "warn":
                r.update(kind="ok", st="Prêt (validé)")
        self.refresh()

    def reset_assoc(self):
        for iid in self.sel():
            self.picks.pop(iid, None)
            self.res.pop(iid, None)
        self.refresh()

    def edit_name(self):
        if not self.sel():
            return
        iid = self.sel()[0]
        p = self.files[iid]
        cur = (self.res.get(iid) or {}).get("new") or p.name
        cur = cur[:-len(p.suffix)] if cur.lower().endswith(p.suffix.lower()) else cur
        v = simpledialog.askstring(tr("Nom à la main"), tr("Nouveau nom (sous-dossiers avec /, sans extension) :"),
                                   initialvalue=cur, parent=self)
        if v and finish(v):
            self.res[iid] = dict(new=finish(v) + p.suffix.lower(), st="Manuel", kind="manuel")
            self.refresh()

    def rename(self):
        batch, cleanup = [], []
        for iid in self.new.get_children():
            r = self.res.get(iid)
            if not r or r.get("eff") not in ("ok", "manuel"):
                continue
            old, dst = self.files[iid], self.target(iid, r["new"])
            try:
                created, d = [], dst.parent  # dossiers à créer, retenus pour les retirer en cas d'annulation
                while not d.exists() and d != d.parent:
                    created.append(str(d))
                    d = d.parent
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(old), str(dst))
                batch.append([str(old), str(dst), created])
                cleanup.append((old.parent, self.roots.get(iid)))
                self.files[iid] = dst
                self.old.set(iid, "old", dst.name)
                self.res[iid] = dict(new=r["new"], st="Renommé ✔", kind="done")
            except OSError as ex:
                self.res[iid] = dict(new=r["new"], st=f"⚠ {ex}", kind="err")
        for d, root in cleanup:  # retire l'ancien dossier d'origine s'il est vide ; les fichiers non renommés restent en place
            while root and d != root and root in d.parents:
                try:
                    d.rmdir()
                except OSError:
                    break
                d = d.parent
        self.app.log_batch(batch)
        self.refresh()


class DbDialog(ctk.CTkToplevel):
    """Recherche manuelle dans la base : on choisit la bonne série / le bon film pour les fichiers sélectionnés."""

    @staticmethod
    def groups(panel, items):
        """Films : une fenêtre par fichier. Séries : une fenêtre par série détectée dans les noms de fichiers."""
        if panel.mode == "film":
            return [[i] for i in items]
        g = {}
        for i in items:
            stem = panel.files[i].stem
            try:
                t = parse_serie(stem)[0]
            except ValueError:
                t = tidy(stem)
            g.setdefault(re.sub(r"[^a-z0-9]", "", t.lower()), []).append(i)
        return list(g.values())

    @classmethod
    def start(cls, panel, items):
        order = {i: n for n, i in enumerate(panel.new.get_children())}
        groups = cls.groups(panel, sorted(items, key=lambda i: order.get(i, 0)))

        def step(k=0):
            if k < len(groups):
                cls(panel, groups[k], k + 1, len(groups), lambda: step(k + 1))
        step()

    def __init__(self, panel, items, pos=1, total=1, nxt=None):
        super().__init__(panel, fg_color=BG)
        self.panel, self.items, self.q, self.res, self.nxt = panel, items, queue.Queue(), [], nxt
        self.title(tr("Base de données — recherche manuelle") + (f" ({pos}/{total})" if total > 1 else ""))
        self.geometry("840x600")
        self.transient(panel.winfo_toplevel())
        self.after(250, self._grab)
        stem = panel.files[items[0]].stem
        try:
            guess = parse_serie(stem)[0] if panel.mode == "serie" else parse_film(stem)[0]
        except ValueError:
            guess = tidy(stem)
        names = [panel.files[i].name for i in items]
        head = names[0] + (tr("  (+ {n} autre(s) de la même série)", n=len(names) - 1) if len(names) > 1 else "")
        doubt = any(panel.res.get(i, {}).get("kind") in ("ask", "warn") for i in items)
        lbl(self, (tr("❓ Doute sur l'identification · ") if doubt else "") + (f"{pos}/{total} · " if total > 1 else "") + head,
            wraplength=800, justify="left").pack(anchor="w", padx=18, pady=(14, 0))
        top = flat(self)
        top.pack(fill="x", padx=16, pady=(8, 14))
        # le titre forcé ne sert que pour un lot à une seule fenêtre (sinon il donnerait le même titre à tous les films)
        self.query = tk.StringVar(value=(panel.forced.get().strip() if total == 1 else "") or guess)
        e = entry(top, self.query)
        e.pack(side="left", fill="x", expand=True)
        e.bind("<Return>", lambda _: self.search())
        self.src = tk.StringVar(value=panel.srcs[0])  # la recherche manuelle démarre toujours sur TMDB
        combo(top, self.src, panel.srcs, width=100).pack(side="left", padx=8)
        btn(top, "Rechercher", self.search, accent=True, width=110).pack(side="left")
        c = card(self)
        c.pack(fill="both", expand=True, padx=16)
        self.tree = make_tree(c, ("n", "y", "id"), "tree headings", "browse", (("Titre", 420), ("Année", 80), ("ID", 120)), height=5)
        self.tree.heading("#0", text=tr("Affiche"))
        self.tree.column("#0", width=64, stretch=False)
        self.tree.bind("<<TreeviewSelect>>", self.show_info)
        self.tree.bind("<Double-Button-1>", lambda _: self.use())
        self.info = lbl(self, "", muted=True, wraplength=780, justify="left")
        self.info.pack(fill="x", padx=18, pady=8)
        bar = flat(self)
        bar.pack(fill="x", padx=16, pady=(0, 14))
        more = pos < total
        btn(bar, tr("Utiliser pour {n} fichier(s) → suivant" if more else "Utiliser pour {n} fichier(s)", n=len(items)), self.use, accent=True,
            width=300 if more else 230).pack(side="right")
        if more:
            btn(bar, "Passer", self.skip, width=90).pack(side="right", padx=8)
        btn(bar, "Tout annuler" if more else "Annuler", self.destroy, width=120 if more else 100).pack(side="right", padx=(8, 0))
        self.after(150, self.poll)
        if self.query.get():
            self.search()

    def _grab(self):
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def search(self):
        self.info.configure(text=tr("Recherche…"))
        src, query, api, mode = self.src.get(), self.query.get().strip(), self.panel.app.api, self.panel.mode
        ident = self.panel.lang_codes()[0]

        def work():
            try:
                self.q.put(("ok", api.search(mode, src, query, ident=ident)))
            except Exception as ex:
                self.q.put(("err", str(ex)))
        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        try:
            kind, data = self.q.get_nowait()
            self.tree.delete(*self.tree.get_children())
            if kind == "ok":
                self.res = data
                for i, r in enumerate(data):
                    self.tree.insert("", "end", iid=str(i), values=(r["n"], r["y"], r["id"]))
                    self.panel.app.images.get(r.get("poster", ""), lambda ph, k=str(i): self.tree.exists(k) and self.tree.item(k, image=ph))
                if data:
                    self.tree.selection_set("0")  # premier résultat présélectionné : un clic sur « Utiliser » suffit
                    self.tree.focus("0")
                self.info.configure(text=tr("{n} résultat(s).", n=len(data)) if data else tr("Aucun résultat."))
            else:
                self.info.configure(text=tr("Erreur : {e}", e=data))
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(150, self.poll)

    def show_info(self, _=None):
        sel = self.tree.selection()
        if sel:
            self.info.configure(text=self.res[int(sel[0])]["info"] or tr("(pas de résumé)"))

    def use(self):
        sel = self.tree.selection()
        if not sel:
            return
        pick = dict(self.res[int(sel[0])], src=self.src.get())
        for iid in self.items:
            self.panel.picks[iid] = pick
        self.destroy()
        self.panel.identify_items(self.items)
        if self.nxt:
            self.nxt()

    def skip(self):
        self.destroy()
        if self.nxt:
            self.nxt()


LAYOUTS = {tr("Côte à côte"): "cote", tr("Empilé (haut / bas)"): "empile"}
LANGOPT_ID = {tr("Auto (tous les noms)"): "auto", **{n: META[c] for c, n in LANGS.items()}}
LANGOPT_TITLE = {tr("Auto (langue des fiches)"): "auto", **{n: META[c] for c, n in LANGS.items()}}
AUDIO_PICKS = {tr("Auto : piste par défaut (+ Atmos si présent)"): "auto", tr("Atmos en priorité"): "atmos",
               tr("Première piste du fichier"): "first", tr("Piste avec le plus de canaux"): "channels"}
SCALES = {tr("Auto (selon l'écran)"): "auto", "100 %": "1.0", "115 %": "1.15", "130 %": "1.3", "150 %": "1.5", "175 %": "1.75", "200 %": "2.0"}


class Options(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app, self.vars = app, {}
        g = self.group("CLÉS API (copier-coller possible)")
        for k, name in (("tmdb_key", "TMDB"), ("tvdb_key", "TVDB"), ("omdb_key", "OMDB")):
            self.row(g, k, name, show="•")
        g = self.group("PRÉFÉRENCES")
        self.row(g, "langue", "Langue des fiches (ex. fr-FR)")
        self.row(g, "dest_serie", "Dossier séries (vide = sur place)", browse=True)
        self.row(g, "dest_film", "Dossier films (vide = sur place)", browse=True)
        f = flat(g)
        f.pack(fill="x", pady=3)
        lbl(f, "Disposition des listes", width=310, anchor="w").pack(side="left")
        self.layout = tk.StringVar(value=next(k for k, v in LAYOUTS.items() if v == app.cfg["disposition"]))
        combo(f, self.layout, list(LAYOUTS), width=220).pack(side="left")
        f = flat(g)
        f.pack(fill="x", pady=3)
        lbl(f, "Taille du texte et des listes", width=310, anchor="w").pack(side="left")
        self.scale = tk.StringVar(value=next((k for k, v in SCALES.items() if v == app.cfg["echelle"]), tr("Auto (selon l'écran)")))
        combo(f, self.scale, list(SCALES), width=220).pack(side="left")
        g = self.group("FORMATS DE NOMMAGE")
        self.row(g, "fmt_serie", "Format séries", edit="serie")
        self.row(g, "fmt_film", "Format films", edit="film")
        lbl(g, "Clique sur « Éditer… » pour composer le format avec des pastilles et un aperçu en direct.", muted=True).pack(anchor="w", pady=4)
        f = flat(g)
        f.pack(fill="x", pady=3)
        lbl(f, "Piste audio utilisée pour le nom", width=310, anchor="w").pack(side="left")
        self.apick = tk.StringVar(value=next((k for k, v in AUDIO_PICKS.items() if v == app.cfg.get("piste_audio", "auto")),
                                             next(iter(AUDIO_PICKS))))
        combo(f, self.apick, list(AUDIO_PICKS), width=360).pack(side="left")
        self.doubt = tk.BooleanVar(value=bool(app.cfg["choix_doute"]))
        ctk.CTkSwitch(g, text=tr("En cas de doute (plusieurs films / séries possibles), me proposer de choisir"),
                      variable=self.doubt, font=FONT, progress_color=ACCENT).pack(anchor="w", pady=(2, 4))
        self.racine = tk.BooleanVar(value=bool(app.cfg["racine_source"]))
        ctk.CTkSwitch(g, text=tr("Créer les dossiers à côté du dossier d'origine (ajouté ou glissé), pas à l'intérieur"),
                      variable=self.racine, font=FONT, progress_color=ACCENT).pack(anchor="w", pady=(2, 4))
        self.res_season = tk.BooleanVar(value=bool(app.cfg["saison_resolution"]))
        ctk.CTkSwitch(g, text=tr("Ajouter la résolution au dossier de saison (Saison 01 1080p) — variable {dossier_saison}"),
                      variable=self.res_season, font=FONT, progress_color=ACCENT).pack(anchor="w", pady=(2, 4))
        g = self.group("LANGUE DU LOGICIEL")
        f = flat(g)
        f.pack(fill="x", pady=3)
        lbl(f, "Langue de l'interface", width=310, anchor="w").pack(side="left")
        self.ui = tk.StringVar(value=LANGS.get(app.cfg["interface"], LANGS["fr"]))
        combo(f, self.ui, list(LANGS.values()), width=220).pack(side="left")
        self.row(g, "mot_saison", "Mot pour « Saison » (vide = auto)")
        g = self.group("À PROPOS")
        ctk.CTkLabel(g, text=f"Nomia V{APP_VERSION}", font=("Segoe UI", 20, "bold"), text_color=FG).pack(anchor="w")
        for txt in ("Renommage de films et de séries à partir de TMDB, TVDB et OMDB.",
                    "Ce logiciel utilise l'API TMDB mais n'est ni approuvé ni certifié par TMDB.",
                    "Métadonnées fournies par TheTVDB — https://thetvdb.com",
                    "Ce logiciel utilise l'API OMDb mais n'est ni approuvé ni certifié par OMDb."):
            lbl(g, txt, muted=True, wraplength=760, justify="left").pack(anchor="w", pady=(4, 0))
        btn(self, "Enregistrer", self.save, accent=True, width=150).pack(anchor="e", pady=8)

    def group(self, title):
        c = card(self)
        c.pack(fill="x", pady=(0, 12), padx=2)
        lbl(c, title, muted=True, small=True).pack(anchor="w", padx=16, pady=(12, 4))
        inner = flat(c)
        inner.pack(fill="x", padx=16, pady=(0, 12))
        return inner

    def row(self, parent, key, label, show="", browse=False, edit=None):
        f = flat(parent)
        f.pack(fill="x", pady=3)
        lbl(f, label, width=310, anchor="w").pack(side="left")
        v = tk.StringVar(value=self.app.cfg[key])
        self.vars[key] = v
        entry(f, v, show=show).pack(side="left", fill="x", expand=True)
        if edit:
            btn(f, "Éditer…", lambda: self.edit(key, edit), width=90).pack(side="left", padx=(6, 0))
        if browse:
            btn(f, "…", lambda: v.set(filedialog.askdirectory() or v.get()), width=40).pack(side="left", padx=(6, 0))

    def edit(self, key, mode):
        new = edit_format(self, self.vars[key].get(), mode, SCALE)
        if new is not None:
            self.vars[key].set(new)

    def save(self):
        for k, v in self.vars.items():
            self.app.cfg[k] = v.get().strip()
        for mode in ("serie", "film"):
            self.app.cfg[f"source_{mode}"] = self.app.panels[mode].src.get()
        self.app.cfg["disposition"] = LAYOUTS[self.layout.get()]
        self.app.cfg["saison_resolution"] = bool(self.res_season.get())
        self.app.cfg["choix_doute"] = bool(self.doubt.get())
        self.app.cfg["racine_source"] = bool(self.racine.get())
        self.app.cfg["echelle"] = SCALES[self.scale.get()]
        self.app.cfg["piste_audio"] = AUDIO_PICKS[self.apick.get()]
        new_ui = next(k for k, v in LANGS.items() if v == self.ui.get())
        ui_changed = new_ui != self.app.cfg["interface"]
        if ui_changed:  # les fiches suivent la langue du logiciel, sauf si tu as mis une langue personnalisée
            if self.app.cfg["langue"] in ("", META[self.app.cfg["interface"]]):
                self.app.cfg["langue"] = META[new_ui]
                self.vars["langue"].set(META[new_ui])
            self.app.cfg["interface"] = new_ui
        self.app.api._tvdb_token = None
        self.app.save_cfg()
        self.app.apply_layout()
        self.app.apply_scale()
        messagebox.showinfo(tr("Options"), tr("Options enregistrées."))
        if ui_changed and messagebox.askyesno(tr("Options"), tr("Redémarrer Nomia maintenant pour appliquer la nouvelle langue ?")):
            self.app.restart()


class Manual(ctk.CTkFrame):
    """Recherche dans la base, puis envoi (glisser, Ctrl+C / Ctrl+V ou bouton) vers les fichiers ; saisie libre sinon."""

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app, self.q, self.res, self.eps, self.clip, self._d = app, queue.Queue(), [], [], None, None
        self.mode, self.src, self.query = tk.StringVar(value="serie"), tk.StringVar(value="TMDB"), tk.StringVar()
        self.fn, self.fy, self.fs, self.fe = (tk.StringVar(), tk.StringVar(), tk.StringVar(value="1"), tk.StringVar(value="1"))
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)
        top = flat(self)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(4, 10))
        for text, v in (("📺 Série", "serie"), ("🎬 Film", "film")):
            ctk.CTkRadioButton(top, text=tr(text), value=v, variable=self.mode, command=self.on_mode, fg_color=ACCENT,
                               hover_color=HOVER, font=FONT).pack(side="left", padx=(0, 14))
        self.cb = combo(top, self.src, ["TMDB"], width=100)
        self.cb.pack(side="left")
        e = entry(top, self.query, placeholder_text=tr("Nom de la série ou du film…"))
        e.pack(side="left", fill="x", expand=True, padx=8)
        e.bind("<Return>", lambda _: self.search())
        btn(top, "Rechercher", self.search, accent=True, width=110).pack(side="left")
        left = flat(self)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=3)
        left.rowconfigure(1, weight=2)
        c1 = card(left)
        c1.grid(row=0, column=0, sticky="nsew")
        lbl(c1, "RÉSULTATS DE LA BASE", muted=True, small=True).pack(anchor="w", padx=16, pady=(12, 0))
        self.rt = make_tree(c1, ("n", "y"), "tree headings", "browse", (("Titre", 320), ("Année", 70)), height=3)
        self.rt.heading("#0", text=tr("Affiche"))
        self.rt.column("#0", width=64, stretch=False)
        self.rt.bind("<<TreeviewSelect>>", self.on_result)
        c2 = card(left)
        c2.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        lbl(c2, "ÉPISODES (clique un épisode pour partir de celui-ci)", muted=True, small=True).pack(anchor="w", padx=16, pady=(12, 0))
        self.et = make_tree(c2, ("s", "e", "t", "d"), "headings", "browse",
                            (("Saison", 55), ("Ép.", 45), ("Titre de l'épisode", 260), ("Diffusion", 90)), slim=True, height=5)
        c3 = card(left)
        c3.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        lbl(c3, "SAISIE LIBRE (si la base ne trouve rien)", muted=True, small=True).grid(row=0, column=0, columnspan=8, sticky="w", padx=16, pady=(10, 4))
        for i, (txt, var, w) in enumerate((("Nom", self.fn, 190), ("Année", self.fy, 60), ("Saison", self.fs, 50), ("Ép. départ", self.fe, 50))):
            lbl(c3, txt, muted=True).grid(row=1, column=2 * i, padx=(16 if i == 0 else 8, 4), sticky="w")
            entry(c3, var, width=w).grid(row=1, column=2 * i + 1)
        btn(c3, "Appliquer aux fichiers sélectionnés", self.apply_free, width=260).grid(row=2, column=0, columnspan=8, sticky="e", padx=16, pady=(8, 12))
        right = card(self)
        right.grid(row=1, column=1, sticky="nsew")
        lbl(right, "FICHIERS DE DESTINATION", muted=True, small=True).pack(anchor="w", padx=16, pady=(12, 0))
        self.tt = make_tree(right, ("f", "n"), "headings", "extended", (("Fichier", 200), ("Nouveau nom", 200)), slim=True, height=8)
        bot = flat(self)
        bot.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        btn(bot, "→ Envoyer sur les fichiers sélectionnés", self.send, accent=True, width=300).pack(side="left")
        lbl(bot, "  ou glisse un résultat / épisode sur un fichier  ·  Ctrl+C sur le résultat, Ctrl+V sur le fichier", muted=True).pack(side="left")
        for w in (self.rt, self.et):
            w.bind("<ButtonPress-1>", lambda ev: setattr(self, "_d", (ev.x_root, ev.y_root)), add="+")
            w.bind("<B1-Motion>", lambda ev: ev.widget.configure(cursor="hand2"), add="+")
            w.bind("<ButtonRelease-1>", self.drag_end, add="+")
            w.bind("<Control-c>", lambda _: setattr(self, "clip", self.plan()))
        self.tt.bind("<Control-v>", lambda _: self.send(self.clip))
        self.tt.bind("<Button-1>", lambda ev: (self.tt.selection_set(self.tt.get_children()), "break")[1]
                     if self.tt.identify_region(ev.x, ev.y) == "nothing" else None, add="+")  # clic dans le vide = tout sélectionner
        self.after(150, self.poll)
        self.on_mode()

    def panel(self):
        return self.app.panels[self.mode.get()]

    def on_mode(self):
        srcs = self.panel().srcs
        self.cb.configure(values=srcs)
        self.src.set(self.app.cfg[f"source_{self.mode.get()}"] if self.app.cfg[f"source_{self.mode.get()}"] in srcs else srcs[0])
        self.res, self.eps = [], []
        self.rt.delete(*self.rt.get_children())
        self.et.delete(*self.et.get_children())
        self.refresh_target()

    def refresh_target(self):
        keep = set(self.tt.selection())
        self.tt.delete(*self.tt.get_children())
        pn = self.panel()
        for iid, p in pn.files.items():
            self.tt.insert("", "end", iid=iid, values=(p.name, (pn.res.get(iid) or {}).get("new", "")))
        self.tt.selection_set([i for i in self.tt.get_children() if i in keep])

    def _bg(self, fn):
        def run():
            try:
                self.q.put(fn())
            except Exception as ex:
                self.q.put(("err", str(ex)))
        threading.Thread(target=run, daemon=True).start()

    def search(self):
        mode, src, query, api = self.mode.get(), self.src.get(), self.query.get().strip(), self.app.api
        if query:
            self._bg(lambda: ("res", api.search(mode, src, query)))

    def on_result(self, _=None):
        sel = self.rt.selection()
        self.et.delete(*self.et.get_children())
        if sel and self.mode.get() == "serie":
            pick, src, api = self.res[int(sel[0])], self.src.get(), self.app.api
            self._bg(lambda: ("eps", api.episodes(src, pick)))

    def poll(self):
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "res":
                    self.res = data
                    self.rt.delete(*self.rt.get_children())
                    for i, r in enumerate(data):
                        self.rt.insert("", "end", iid=str(i), values=(r["n"], r["y"]))
                        self.app.images.get(r.get("poster", ""), lambda ph, k=str(i): self.rt.exists(k) and self.rt.item(k, image=ph))
                elif kind == "eps":
                    self.eps = data
                    self.et.delete(*self.et.get_children())
                    for i, x in enumerate(data):
                        self.et.insert("", "end", iid=str(i), values=(x["s"], x["e"], x["t"], x["airdate"]))
                else:
                    messagebox.showwarning(tr("Recherche"), data)
        except queue.Empty:
            pass
        self.after(150, self.poll)

    def plan(self):
        sel = self.rt.selection()
        if not sel:
            return None
        es = self.et.selection() if self.mode.get() == "serie" else ()
        return dict(self.res[int(sel[0])], src=self.src.get()), (int(es[0]) if es else None), list(self.eps), self.mode.get()

    def build(self, plan, targets):
        pick, i, eps, _ = plan
        if i is None:
            return {iid: pick for iid in targets}
        return {iid: dict(pick, ep=(eps[i + k]["s"], eps[i + k]["e"])) for k, iid in enumerate(targets) if i + k < len(eps)}

    def select_next(self, iid):
        kids = self.tt.get_children()
        k = kids.index(iid) + 1 if iid in kids else len(kids)
        if k < len(kids):
            self.tt.selection_set(kids[k])
            self.tt.see(kids[k])

    def targets(self):
        sel = self.tt.selection()
        return [i for i in self.tt.get_children() if i in sel]

    def send(self, plan=None, targets=None):
        plan, targets = plan or self.plan(), targets or self.targets()
        if plan and targets and plan[3] == self.mode.get():
            if plan[3] == "film":
                targets = targets[:1]  # un film = un fichier ; on passe ensuite au fichier suivant
            self.panel().assign(self.build(plan, targets))
            if plan[3] == "film":
                self.select_next(targets[0])

    def drag_end(self, ev):
        ev.widget.configure(cursor="")
        if not self._d or abs(ev.x_root - self._d[0]) + abs(ev.y_root - self._d[1]) < 12:
            return
        if self.winfo_containing(ev.x_root, ev.y_root) is self.tt:
            iid = self.tt.identify_row(ev.y_root - self.tt.winfo_rooty())
            if iid:
                sel = self.targets()
                self.send(targets=sel if iid in sel and self.mode.get() == "serie" else [iid])

    def apply_free(self):
        name, targets = self.fn.get().strip(), self.targets()
        if not name or not targets:
            return messagebox.showinfo(tr("Saisie libre"), tr("Saisis un nom et sélectionne des fichiers à droite."))
        try:
            s0, e0 = int(self.fs.get() or 1), int(self.fe.get() or 1)
        except ValueError:
            return messagebox.showinfo(tr("Saisie libre"), tr("Saison et épisode doivent être des nombres."))
        base = dict(src="manuel", n=name, y=self.fy.get().strip(), id="")
        film = self.mode.get() == "film"
        if film:
            targets = targets[:1]  # un film = un fichier ; on passe ensuite au fichier suivant
        self.panel().assign({iid: base if film else dict(base, ep=(s0, e0 + k)) for k, iid in enumerate(targets)})
        if film:
            self.select_next(targets[0])


class App(*BASES):
    def __init__(self):
        global DND_FILES
        super().__init__()
        self._seen = set()
        if TkinterDnD:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
            except Exception:  # bibliothèque tkdnd introuvable : on désactive seulement le glisser-déposer
                DND_FILES = None
        self.title("Nomia")
        self.geometry("1150x720")
        self.minsize(800, 520)
        CFG_DIR.mkdir(parents=True, exist_ok=True)
        old = CFG_DIR.parent / "MonRenamer" / "config.json"
        if not CFG_FILE.exists() and old.exists():
            shutil.copy(old, CFG_FILE)
        self.cfg = dict(DEFAULTS)
        if CFG_FILE.exists():
            saved = json.loads(CFG_FILE.read_text(encoding="utf-8"))
            self.cfg.update(saved)
            ver = saved.get("fmt_version", 1)
            if ver < FMT_VERSION:  # une seule fois par version : on remplace seulement les anciens formats par défaut
                for k, olds in OLD_FMT.items():
                    if self.cfg[k] in olds or (ver < 2 and "/" not in self.cfg[k]):
                        self.cfg[k] = DEFAULTS[k]
                self.cfg["fmt_version"] = FMT_VERSION
                self.save_cfg()
        self.api, self.manual = Api(self.cfg), None
        self.apply_scale()
        self.images = Images(self)
        for key, mode in (("fmt_serie", "serie"), ("fmt_film", "film")):
            try:
                render(self.cfg[key], make_env(SAMPLES[mode]))
            except ValueError:  # format incompatible -> format par défaut
                self.cfg[key] = DEFAULTS[key]
        self.seg = ctk.CTkSegmentedButton(self, values=[tr(x) for x in ("📺 Séries", "🎬 Films", "✋ Manuel", "⚙ Options")], command=self.show_tab,
                                          corner_radius=20, height=42, font=FONT_B, fg_color=PANEL, selected_color=ACCENT,
                                          selected_hover_color=HOVER, unselected_color=PANEL, unselected_hover_color="#242a3d",
                                          text_color=FG)
        self.seg.pack(pady=(14, 8))
        self.stage = flat(self)
        self.stage.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        self.panels = {"serie": Panel(self.stage, self, "serie"), "film": Panel(self.stage, self, "film")}
        self.manual = Manual(self.stage, self)
        self.tabs = {tr("📺 Séries"): self.panels["serie"], tr("🎬 Films"): self.panels["film"], tr("✋ Manuel"): self.manual,
                     tr("⚙ Options"): Options(self.stage, self)}
        self.seg.set(tr("📺 Séries"))
        self.show_tab(tr("📺 Séries"))
        self._tab_dnd()
        for cls in ("TEntry", "Entry"):  # copier-coller fiable, y compris clic droit
            self.bind_class(cls, "<Control-KeyPress>", self._ctrl)
            self.bind_class(cls, "<Button-3>", self._entry_menu)

    def report_callback_exception(self, *exc):
        msg = "".join(traceback.format_exception(*exc))
        if msg not in self._seen:  # une seule fenêtre par erreur identique
            self._seen.add(msg)
            _fatal(tr("Erreur dans Nomia :\n\n") + msg)

    def apply_scale(self):
        """Taille du texte : réglage « Auto » (selon la résolution de l'écran) ou pourcentage choisi dans les Options."""
        global SCALE, PX
        try:
            SCALE = screen_scale(self) if self.cfg.get("echelle", "auto") == "auto" else min(max(float(self.cfg["echelle"]), 0.8), 2.5)
        except ValueError:
            SCALE = 1.0
        PX = min(SCALE * max(1.0, self.winfo_fpixels("1i") / 96), 2.1)  # lignes et affiches (en pixels)
        ctk.set_widget_scaling(SCALE)
        ctk.set_window_scaling(SCALE)
        apply_theme(self)
        if getattr(self, "images", None):
            self.images.SIZE = (int(44 * PX), int(64 * PX))

    def restart(self):
        """Relance Nomia (changement de langue)."""
        args = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(sys.argv[0])]
        subprocess.Popen(args + sys.argv[1:])
        self.destroy()

    def _tab_dnd(self):
        """Glisser un fichier au-dessus de l'onglet Séries / Films : l'onglet s'ouvre tout seul (sans relâcher)."""
        if not DND_FILES:
            return
        for name, mode in ((tr("📺 Séries"), "serie"), (tr("🎬 Films"), "film")):
            b = self.seg._buttons_dict.get(name)
            for w in (b, getattr(b, "_canvas", None), getattr(b, "_text_label", None)):
                if w is None:
                    continue
                try:
                    w.drop_target_register(DND_FILES)
                    w.dnd_bind("<<DropEnter>>", lambda ev, n=name: (self._hover_tab(n), "copy")[1])
                    w.dnd_bind("<<DropPosition>>", lambda ev: "copy")
                    w.dnd_bind("<<Drop>>", lambda ev, n=name, m=mode: (self._hover_tab(n),
                                                                         self.panels[m].add_paths(self.tk.splitlist(ev.data)), "copy")[2])
                except Exception:
                    pass

    def _hover_tab(self, name):
        if self.seg.get() != name:
            self.seg.set(name)
            self.show_tab(name)

    def show_tab(self, name):
        for w in self.tabs.values():
            w.pack_forget()
        self.tabs[name].pack(fill="both", expand=True)
        if name == tr("✋ Manuel"):
            self.manual.refresh_target()

    def _ctrl(self, ev):
        act = {86: "<<Paste>>", 67: "<<Copy>>", 88: "<<Cut>>"}.get(ev.keycode)
        if ev.keycode == 65:
            ev.widget.select_range(0, "end")
            return "break"
        if act:
            ev.widget.event_generate(act)
            return "break"

    def _entry_menu(self, ev):
        w = ev.widget
        w.focus_set()
        m = tk.Menu(self, tearoff=0, bg=PANEL, fg=FG, activebackground=ACCENT, bd=0, font=("Segoe UI", fs(12)))
        for label, act in (("Couper", "<<Cut>>"), ("Copier", "<<Copy>>"), ("Coller", "<<Paste>>")):
            m.add_command(label=tr(label), command=lambda a=act: w.event_generate(a))
        m.add_command(label=tr("Tout sélectionner"), command=lambda: w.select_range(0, "end"))
        m.tk_popup(ev.x_root, ev.y_root)

    def apply_layout(self):
        for p in self.panels.values():
            p.set_layout(self.cfg["disposition"])

    def toggle_layout(self):
        self.cfg["disposition"] = "empile" if self.cfg["disposition"] == "cote" else "cote"
        self.save_cfg()
        self.apply_layout()

    def save_cfg(self):
        self.cfg.setdefault("fmt_version", FMT_VERSION)
        CFG_FILE.write_text(json.dumps(self.cfg, indent=2, ensure_ascii=False), encoding="utf-8")

    def log_batch(self, batch):
        if not batch:
            return
        hist = json.loads(LOG_FILE.read_text(encoding="utf-8")) if LOG_FILE.exists() else []
        hist.append(batch)
        LOG_FILE.write_text(json.dumps(hist[-20:], ensure_ascii=False), encoding="utf-8")

    def undo(self):
        hist = json.loads(LOG_FILE.read_text(encoding="utf-8")) if LOG_FILE.exists() else []
        if not hist:
            return
        for old, new, *rest in reversed(hist.pop()):
            try:
                Path(old).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(new, old)
            except OSError:
                pass
            for d in (rest[0] if rest else []):  # retire les dossiers Film / Série / Saison créés par le lot, s'ils sont vides
                try:
                    os.rmdir(d)
                except OSError:
                    pass
        LOG_FILE.write_text(json.dumps(hist, ensure_ascii=False), encoding="utf-8")
        messagebox.showinfo(tr("Annuler"), tr("Dernier lot annulé. Relance l'identification pour rafraîchir la liste."))


if __name__ == "__main__":
    try:
        App().mainloop()
    except Exception:
        _fatal(tr("Nomia n'a pas pu démarrer :\n\n") + traceback.format_exc())
