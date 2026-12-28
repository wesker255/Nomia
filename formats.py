"""Moteur de formats : {variables}, <parties optionnelles>, {variable|modificateur}."""
import json, os, re, shutil, subprocess
from lang import tr, season_word

VARS = {  # nom: (description, groupe)
    "titre": ("Titre du film ou de la série", "Général"),
    "annee": ("Année de sortie", "Général"),
    "titre_annee": ("Titre suivi de (année)", "Général"),
    "genre": ("Genre principal", "Général"),
    "realisateur": ("Réalisateur", "Films"),
    "saison": ("Numéro de saison", "Séries"),
    "episode": ("Numéro d'épisode", "Séries"),
    "titre_episode": ("Titre de l'épisode", "Séries"),
    "code_episode": ("Code du type S01E05", "Séries"),
    "code_court": ("Code du type 1x05", "Séries"),
    "date_diffusion": ("Date de diffusion", "Séries"),
    "dossier_saison": ("Dossier de saison : Saison 01 (+ résolution si l'option des Paramètres est activée)", "Séries"),
    "resolution": ("Résolution (1080p, 2160p…)", "Fichier"),
    "hdr": ("HDR10, HLG, DV+HDR10… (vide si SDR)", "Fichier"),
    "audio": ("Codec audio (DD, DTS-HD MA…)", "Fichier"),
    "canaux": ("Canaux audio (5.1…)", "Fichier"),
}
MODS = {
    "points": (lambda v: re.sub(r"\s+", ".", v), "espaces → points"),
    "tirets": (lambda v: re.sub(r"\s+", "-", v), "espaces → tirets"),
    "majuscules": (str.upper, "tout en majuscules"),
    "minuscules": (str.lower, "tout en minuscules"),
    "deux_points": (lambda v: re.sub(r"\s*:\s*", " - ", v), "« : » → « - »"),
    "2": (lambda v: v.zfill(2), "complète à 2 chiffres (1 → 01)"),
    "3": (lambda v: v.zfill(3), "complète à 3 chiffres (1 → 001)"),
}
SRC_KEYS = {"n": "titre", "y": "annee", "s": "saison", "e": "episode", "t": "titre_episode", "airdate": "date_diffusion",
            "director": "realisateur", "genre": "genre", "vf": "resolution", "hdr": "hdr", "aco": "audio", "ac": "canaux"}
AUDIO = {"ac3": "DD", "eac3": "DDP", "truehd": "TrueHD", "dts": "DTS", "aac": "AAC", "flac": "FLAC", "opus": "Opus", "mp3": "MP3"}
COLORS = {"Général": "#a78bfa", "Films": "#fbbf24", "Séries": "#4ade80", "Fichier": "#38bdf8"}

FMT_FILM = "{titre_annee}/{titre_annee}< ({realisateur})> {resolution}< {hdr}>< [{audio}]>"
FMT_SERIE = "{titre_annee}/{dossier_saison}/{titre} - {code_episode}< - {titre_episode}>"


def _fill(text, env):
    empty = False

    def sub(m):
        nonlocal empty
        name, *mods = [p.strip() for p in m.group(1).split("|")]
        if name.lower() not in env:
            raise ValueError(tr("variable inconnue :") + " {" + name + "}")
        v = env[name.lower()]
        empty = empty or not v
        for md in mods:
            if md.lower() not in MODS:
                raise ValueError(tr("modificateur inconnu :") + f" {md}")
            v = MODS[md.lower()][0](v) if v else v
        return v
    return re.sub(r"\{([^{}]*)\}", sub, text), empty


def render(fmt, env):
    def optional(m):
        out, empty = _fill(m.group(1), env)
        return "" if empty else out
    out, _ = _fill(re.sub(r"<([^<>]*)>", optional, fmt), env)
    if re.search(r"[{}<>]", out):
        raise ValueError(tr("accolade ou chevron mal fermé"))
    return out


def finish(s):
    """Nettoie le chemin : () vides, caractères interdits, espaces."""
    s = re.sub(r"\(\s*\)|\[\s*\]", "", s)
    parts = [re.sub(r'[<>:"|?*]', "", re.sub(r"\s+", " ", p)).strip(" .") for p in s.replace("\\", "/").split("/")]
    parts = [re.sub(r"(\s+-)+$", "", p).strip(" .") for p in parts]
    return "/".join(p for p in parts if p)


def make_env(d, res_in_season=True, word=None):
    env = {k: "" for k in VARS}
    for k, v in d.items():
        if k in SRC_KEYS and v is not None:
            env[SRC_KEYS[k]] = re.sub(r'[/\\<>"|?*]', "", str(v)).strip()
    n, y = env["titre"], env["annee"]
    env["titre_annee"] = f"{n} ({y})" if y else n
    if env["saison"] and env["episode"]:
        s, e = int(env["saison"]), int(env["episode"])
        env["code_episode"], env["code_court"] = f"S{s:02}E{e:02}", f"{s}x{e:02}"
        env["dossier_saison"] = f"{word or season_word()} {s:02}" + (f" {env['resolution']}" if res_in_season and env["resolution"] else "")
    return env


def _is_atmos(a):
    return "atmos" in (a.get("profile") or "").lower()  # TrueHD Atmos / E-AC-3 JOC : indiqué dans le profil


def _audio_label(a):
    prof = a.get("profile") or ""
    return ("DTS-X" if "DTS:X" in prof else "DTS-HD MA" if "MA" in prof else "DTS-HD HRA" if "HRA" in prof
            else AUDIO.get(a.get("codec_name"), a.get("codec_name", "")))


def _hdr_label(v, path):
    """HDR10 / HLG / DV+HDR10… à partir du flux vidéo (et du nom du fichier en dernier recours)."""
    base = {"smpte2084": "HDR10", "arib-std-b67": "HLG"}.get(v.get("color_transfer"), "")
    dovi = next((d for d in v.get("side_data_list", []) if "dovi" in (d.get("side_data_type") or "").lower()), None)
    if dovi is None and re.search(r"(?<![a-z])(dv|dovi|dolby[ ._-]?vision)(?![a-z])", os.path.basename(str(path)), re.I):
        dovi = {}  # ffprobe n'a pas vu de DV (mkv remuxé) mais le nom l'indique
    if dovi is None:
        return base
    if dovi.get("dv_bl_signal_compatibility_id") == 0 and not base:  # profil 5 : pas de couche de base HDR10
        return "DV"
    return f"DV+{base}" if base else "DV"


def probe(path, pick="auto"):
    """Infos techniques via ffprobe (résolution, hdr, audio, canaux). Vide si ffprobe est absent.
    pick : piste audio utilisée pour le nom — auto (piste par défaut + Atmos si une autre piste l'est),
    atmos (piste Atmos en priorité), first (première piste), channels (piste avec le plus de canaux)."""
    if not shutil.which("ffprobe"):
        return {}
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(path)],
                           capture_output=True, text=True, timeout=30,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        st = json.loads(r.stdout).get("streams", [])
    except Exception:
        return {}
    v = next((s for s in st if s.get("codec_type") == "video"), {})
    auds = [s for s in st if s.get("codec_type") == "audio"]
    out, w = {}, v.get("width", 0)
    if v:
        out["vf"] = "2160p" if w >= 3700 else "1080p" if w >= 1800 else "720p" if w >= 1200 else f"{v.get('height', '')}p"
        out["hdr"] = _hdr_label(v, path)
    if auds:
        default = next((a for a in auds if a.get("disposition", {}).get("default")), auds[0])
        atmos = next((a for a in auds if _is_atmos(a)), None)
        main = (auds[0] if pick == "first" else atmos or default if pick == "atmos"
                else max(auds, key=lambda a: a.get("channels", 0)) if pick == "channels" else default)
        lab = _audio_label(main)
        if _is_atmos(main):
            lab += " Atmos"
        elif atmos is not None and pick in ("auto", "atmos"):
            lab += " + Atmos"  # une autre piste du fichier est en Atmos
        out["aco"] = lab
        ch = main.get("channels", 0)
        out["ac"] = f"{ch - 1}.1" if ch >= 6 else f"{ch}.0" if ch else ""
    return out


SAMPLES = {
    "film": dict(n="Avatar", y="2009", director="James Cameron", genre="Science Fiction",
                 vf="1080p", hdr="HDR10", aco="DTS-HD MA", ac="5.1"),
    "serie": dict(n="Supernatural", y="2005", s=1, e=1, t="Pilot", airdate="2005-09-13", genre="Fantastique",
                  vf="1080p", aco="DD", ac="5.1"),
}
EXAMPLES = {
    "film": ["{titre} ({annee})", "{titre} ({annee})< ({realisateur})>", "{titre|points}.{annee}.{resolution}",
             "{genre}/{titre_annee}", FMT_FILM],
    "serie": ["{titre} - {code_episode}< - {titre_episode}>", "{titre} - {code_court}< - {titre_episode}>",
              "{titre_annee}/Saison {saison|2}/{titre} - {code_episode}< - {titre_episode}>",
              "{titre} [{date_diffusion}] {titre_episode}", FMT_SERIE],
}


def edit_format(parent, current, mode, scale=1.0):
    """Éditeur visuel : pastilles cliquables + aperçu en direct. Retourne le format, ou None si annulé."""
    fz = lambda n: max(8, round(n * scale))
    import tkinter as tk
    from tkinter import ttk
    st = ttk.Style()
    bg, panel, fg = st.lookup(".", "background") or "#14161d", st.lookup("Treeview", "fieldbackground") or "#1c1f2a", st.lookup(".", "foreground") or "#e8eaf0"
    top = tk.Toplevel(parent)
    top.configure(bg=bg)
    top.title(tr("Éditeur de format"))
    top.geometry(f"{int(860 * scale)}x{int(640 * scale)}")
    top.transient(parent.winfo_toplevel())
    top.grab_set()
    var, res, sample = tk.StringVar(value=current), [None], make_env(SAMPLES[mode])
    ttk.Label(top, text=tr("Modèle de nom"), font=("Segoe UI", fz(12), "bold")).pack(anchor="w", padx=14, pady=(14, 2))
    ent = ttk.Entry(top, textvariable=var, font=("Consolas", fz(12)))
    ent.pack(fill="x", padx=14)
    prev = tk.Label(top, bg=panel, fg="#4ade80", font=("Segoe UI", fz(11)), anchor="w", justify="left", wraplength=int(800 * scale), padx=10, pady=10)
    prev.pack(fill="x", padx=14, pady=8)
    hint = ttk.Label(top, foreground="gray", text=tr("Cliquez sur une pastille pour l'insérer à la position du curseur."))
    hint.pack(anchor="w", padx=14)

    def insert(txt, back=0):
        ent.insert(ent.index("insert"), txt)
        ent.icursor(ent.index("insert") - back)
        ent.focus_set()

    def chip(row, text, color, cmd, tip):
        b = tk.Button(row, text=text, bg=color, fg="#101218", activebackground="white", relief="flat", cursor="hand2",
                      padx=8, pady=2, font=("Segoe UI", fz(9)), command=cmd)
        b.pack(side="left", padx=2)
        b.bind("<Enter>", lambda _: hint.config(text=tip))

    box = ttk.Frame(top)
    box.pack(fill="x", padx=14, pady=6)
    for g in ["Général", "Films" if mode == "film" else "Séries", "Fichier"]:
        row = ttk.Frame(box)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=tr(g), width=9, foreground=COLORS[g]).pack(side="left")
        for name, (desc, grp) in VARS.items():
            if grp == g:
                chip(row, name, COLORS[g], lambda n=name: insert("{" + n + "}"),
                     "{" + name + "} → " + tr(desc) + "   (" + tr("exemple") + " : " + (sample[name] or "—") + ")")
    row = ttk.Frame(box)
    row.pack(fill="x", pady=3)
    ttk.Label(row, text=tr("Outils"), width=9, foreground="#f472b6").pack(side="left")
    chip(row, tr("‹ partie optionnelle ›"), "#f472b6", lambda: insert("<>", 1),
         tr("Le texte entre < > n'apparaît que si toutes les variables qu'il contient ont une valeur."))
    for m, (_, d) in MODS.items():
        chip(row, "|" + m, "#94a3b8", lambda m=m: insert("|" + m), tr("À placer avant « } » :") + " {titre|" + m + "} → " + tr(d))
    ttk.Label(top, foreground="gray", wraplength=int(800 * scale), text=tr("Le « / » crée un sous-dossier. Une partie optionnelle disparaît entièrement si une de ses variables est vide, par exemple < [{audio}]>.")).pack(anchor="w", padx=14, pady=4)
    ttk.Label(top, text=tr("Exemples (double-clic pour utiliser)")).pack(anchor="w", padx=14, pady=(8, 2))
    lb = tk.Listbox(top, bg=panel, fg=fg, selectbackground="#7c6cf0", font=("Consolas", fz(10)), height=5, relief="flat", highlightthickness=0)
    lb.pack(fill="x", padx=14)
    for ex in EXAMPLES[mode]:
        lb.insert("end", ex)
    lb.bind("<Double-Button-1>", lambda _: var.set(lb.get(lb.curselection()[0])) if lb.curselection() else None)

    def refresh(*_):
        try:
            prev.config(text=finish(render(var.get(), sample)), fg="#4ade80")
        except ValueError as ex:
            prev.config(text=f"⚠ {ex}", fg="#f87171")
    var.trace_add("write", refresh)
    refresh()

    def ok():
        res[0] = var.get()
        top.destroy()
    bar = ttk.Frame(top)
    bar.pack(fill="x", padx=14, pady=14, side="bottom")
    ttk.Button(bar, text=tr("Utiliser ce format"), style="Accent.TButton", command=ok).pack(side="right")
    ttk.Button(bar, text=tr("Annuler"), command=top.destroy).pack(side="right", padx=6)
    top.wait_window()
    return res[0]
