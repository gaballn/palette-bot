"""Pipeline complet : génère 4 palettes -> carrousel PNG -> (option) publication sur Threads.

Usage :
  python post.py --render-only          # génère les images dans posts/part-XX/ sans publier
  python post.py --publish-dir posts/part-XX   # publie un carrousel déjà généré (images en ligne)
  python post.py --refresh-token        # renouvelle le jeton Threads (60 jours)

Variables d'environnement pour publier :
  THREADS_TOKEN      jeton longue durée Threads
  THREADS_USER_ID    ton identifiant utilisateur Threads
  IMAGE_BASE_URL     URL publique du dossier du dépôt, ex.
                     https://raw.githubusercontent.com/<toi>/palette-bot/main
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

import palettes as pal
import render

ROOT = Path(__file__).parent
API = "https://graph.threads.net/v1.0"

CAPTION = "4 color combos for your next design (pt.{part:02d})\n\nSave it for later 🎨\n\n#colorpalette #graphicdesign #uidesign"


def generate():
    hist, ps = pal.make_set()
    part = pal.commit(hist, ps)
    outdir = ROOT / "posts" / f"part-{part:02d}"
    files = render.render(ps, part, outdir)
    meta = {"part": part, "caption": CAPTION.format(part=part), "palettes": ps,
            "images": [f.name for f in files]}
    (outdir / "post.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(f"OK : {outdir} ({len(files)} images)")
    return outdir


def _post(path, **data):
    data["access_token"] = os.environ["THREADS_TOKEN"]
    r = requests.post(f"{API}/{path}", data=data, timeout=60)
    if not r.ok:
        sys.exit(f"Erreur API {r.status_code}: {r.text}")
    return r.json()["id"]


def _wait(container_id, tries=30):
    for _ in range(tries):
        r = requests.get(f"{API}/{container_id}",
                         params={"fields": "status,error_message", "access_token": os.environ["THREADS_TOKEN"]},
                         timeout=30).json()
        if r.get("status") == "FINISHED":
            return
        if r.get("status") in ("ERROR", "EXPIRED"):
            sys.exit(f"Conteneur {container_id} en échec : {r}")
        time.sleep(5)
    sys.exit(f"Conteneur {container_id} jamais prêt")


def publish(outdir):
    outdir = Path(outdir)
    meta = json.loads((outdir / "post.json").read_text())
    base = os.environ["IMAGE_BASE_URL"].rstrip("/")
    rel = outdir.resolve().relative_to(ROOT.resolve()).as_posix()
    uid = os.environ["THREADS_USER_ID"]

    alts = ["4 color combos for your next design"] + [
        "Color palette: " + ", ".join(f"{c['name']} {c['hex']}" for c in p["colors"]) for p in meta["palettes"]]
    children = []
    for img, alt in zip(meta["images"], alts):
        cid = _post(f"{uid}/threads", media_type="IMAGE", is_carousel_item="true",
                    image_url=f"{base}/{rel}/{img}", alt_text=alt)
        children.append(cid)
    for cid in children:
        _wait(cid)
    carousel = _post(f"{uid}/threads", media_type="CAROUSEL", children=",".join(children), text=meta["caption"])
    _wait(carousel)
    post_id = _post(f"{uid}/threads_publish", creation_id=carousel)
    meta["threads_post_id"] = post_id
    (outdir / "post.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(f"Publié sur Threads : {post_id}")


def refresh_token():
    r = requests.get("https://graph.threads.net/refresh_access_token",
                     params={"grant_type": "th_refresh_token", "access_token": os.environ["THREADS_TOKEN"]},
                     timeout=30)
    if not r.ok:
        sys.exit(f"Refresh impossible : {r.text}")
    print(r.json()["access_token"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--render-only", action="store_true")
    ap.add_argument("--publish-dir")
    ap.add_argument("--refresh-token", action="store_true")
    a = ap.parse_args()
    if a.refresh_token:
        refresh_token()
    elif a.publish_dir:
        publish(a.publish_dir)
    else:
        d = generate()
        # pour la CI : expose le dossier généré à l'étape suivante
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"dir={d.relative_to(ROOT).as_posix()}\n")
