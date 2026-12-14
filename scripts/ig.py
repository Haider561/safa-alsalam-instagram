#!/usr/bin/env python3
"""Small Instagram Graph API client for Safa Alsalam.

The access token is never stored in this repo. Either:
  * it is added to requests by the cloud environment's network secret
    (host graph.facebook.com, header "Authorization: Bearer <token>"), or
  * it is in the IG_ACCESS_TOKEN environment variable.

Commands (all print JSON):
  python3 ig.py check
  python3 ig.py publish  --image URL --caption-file FILE
  python3 ig.py carousel --image URL --image URL [...] --caption-file FILE
  python3 ig.py story    --image URL
  python3 ig.py insights --media MEDIA_ID
  python3 ig.py account-insights --days 7
  python3 ig.py recent   [--limit 25]

Nothing is reported as published unless Instagram returns a media id.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

IG_USER = os.environ.get("IG_USER_ID", "17841437051827681")
VERSION = os.environ.get("GRAPH_VERSION", "v23.0")
BASE = f"https://graph.facebook.com/{VERSION}"


def call(method, path, params=None):
    params = dict(params or {})
    headers = {}
    tok = os.environ.get("IG_ACCESS_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    url = f"{BASE}/{path}"
    data = None
    if method == "GET":
        if params:
            url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            err = json.loads(body).get("error", {})
        except Exception:
            err = {"message": body[:500]}
        raise SystemExit(json.dumps({"ok": False, "status": e.code, "error": err}))


def wait_ready(container_id, tries=30, delay=5):
    for _ in range(tries):
        st = call("GET", container_id, {"fields": "status_code,status"})
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise SystemExit(json.dumps({"ok": False, "stage": "container", "detail": st}))
        time.sleep(delay)
    raise SystemExit(json.dumps({"ok": False, "stage": "container", "detail": "timed out"}))


def finish(container_id):
    wait_ready(container_id)
    pub = call("POST", f"{IG_USER}/media_publish", {"creation_id": container_id})
    media_id = pub.get("id")
    if not media_id:
        raise SystemExit(json.dumps({"ok": False, "stage": "publish", "detail": pub}))
    info = call("GET", media_id, {"fields": "permalink,timestamp,media_type"})
    return {"ok": True, "media_id": media_id, **info}


def read_caption(path):
    with open(path, encoding="utf-8") as f:
        cap = f.read().strip()
    if len(cap) > 2200:
        raise SystemExit(json.dumps({"ok": False, "error": "caption over 2200 characters"}))
    if cap.count("#") > 30:
        raise SystemExit(json.dumps({"ok": False, "error": "more than 30 hashtags"}))
    return cap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--image", action="append", default=[])
    ap.add_argument("--caption-file")
    ap.add_argument("--media")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--limit", type=int, default=25)
    a = ap.parse_args()

    if a.cmd == "check":
        out = call("GET", IG_USER, {"fields": "username,name,followers_count,media_count"})
        lim = call("GET", f"{IG_USER}/content_publishing_limit", {"fields": "quota_usage,config"})
        out = {"ok": True, **out, "publishing_limit": lim.get("data")}
    elif a.cmd == "publish":
        c = call("POST", f"{IG_USER}/media", {"image_url": a.image[0], "caption": read_caption(a.caption_file)})
        out = finish(c["id"])
    elif a.cmd == "story":
        c = call("POST", f"{IG_USER}/media", {"image_url": a.image[0], "media_type": "STORIES"})
        out = finish(c["id"])
    elif a.cmd == "carousel":
        if not 2 <= len(a.image) <= 10:
            raise SystemExit(json.dumps({"ok": False, "error": "carousel needs 2 to 10 images"}))
        kids = []
        for u in a.image:
            k = call("POST", f"{IG_USER}/media", {"image_url": u, "is_carousel_item": "true"})
            wait_ready(k["id"])
            kids.append(k["id"])
        c = call("POST", f"{IG_USER}/media", {"media_type": "CAROUSEL", "children": ",".join(kids),
                                               "caption": read_caption(a.caption_file)})
        out = finish(c["id"])
    elif a.cmd == "insights":
        mt = call("GET", a.media, {"fields": "media_type,media_product_type,like_count,comments_count,permalink,timestamp"})
        metrics = "reach,saved,shares,total_interactions,views"
        if mt.get("media_product_type") == "STORY":
            metrics = "reach,replies,shares,total_interactions,views"
        try:
            ins = call("GET", f"{a.media}/insights", {"metric": metrics})
        except SystemExit as e:
            ins = {"error": json.loads(str(e))}
        out = {"ok": True, **mt, "insights": {m["name"]: m["values"][0]["value"] for m in ins.get("data", [])},
               "insights_error": ins.get("error")}
    elif a.cmd == "account-insights":
        until = int(time.time())
        since = until - a.days * 86400
        ins = call("GET", f"{IG_USER}/insights", {"metric": "reach,profile_views,website_clicks,accounts_engaged,total_interactions",
                                                   "period": "day", "metric_type": "total_value",
                                                   "since": since, "until": until})
        prof = call("GET", IG_USER, {"fields": "followers_count,media_count"})
        out = {"ok": True, **prof, "days": a.days,
               "totals": {m["name"]: m.get("total_value", {}).get("value") for m in ins.get("data", [])}}
    elif a.cmd == "recent":
        out = call("GET", f"{IG_USER}/media", {"fields": "id,caption,media_type,permalink,timestamp,like_count,comments_count",
                                                "limit": a.limit})
    else:
        ap.error("unknown command")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
