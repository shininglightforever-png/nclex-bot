"""Pull recent Instagram reel stats for both accounts into state/insights.json."""
import json, datetime as dt, os
import post
from post import graph, TZ

SINCE = dt.datetime.now(TZ) - dt.timedelta(days=45)
out = {"pulled_at": dt.datetime.now(TZ).isoformat(), "accounts": {}}
for acct, ig in ((1, post.IG_ID), (2, post.IG_ID_2)):
    if not ig:
        continue
    rows, errors = [], []
    try:
        info = graph("GET", ig, acct=acct, fields="username,followers_count,media_count")
    except Exception as e:
        out["accounts"][str(acct)] = {"error": str(e)[:300]}
        continue
    path, params = f"{ig}/media", {"fields": "id,timestamp,media_product_type,caption,like_count,comments_count", "limit": 50}
    done = False
    while path and not done:
        page = graph("GET", path, acct=acct, **params)
        for m in page.get("data", []):
            ts = dt.datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00")).astimezone(TZ)
            if ts < SINCE:
                done = True
                break
            row = {"at": ts.isoformat(), "type": m.get("media_product_type"), "likes": m.get("like_count"),
                   "comments": m.get("comments_count"), "caption": (m.get("caption") or "")[:70]}
            for metric in ("views,reach,shares,saved", "reach"):
                try:
                    ins = graph("GET", f"{m['id']}/insights", acct=acct, metric=metric)
                    for d in ins.get("data", []):
                        row[d["name"]] = d["values"][0]["value"]
                    break
                except Exception as e:
                    if len(errors) < 3:
                        errors.append(str(e)[:200])
            rows.append(row)
        nxt = page.get("paging", {}).get("next")
        path, params = (nxt.split("v21.0/", 1)[1].split("?")[0], dict(p.split("=", 1) for p in nxt.split("?", 1)[1].split("&") if not p.startswith("access_token"))) if nxt else (None, None)
    out["accounts"][str(acct)] = {"username": info.get("username"), "followers": info.get("followers_count"),
                                  "media": rows, "errors": errors}
os.makedirs("state", exist_ok=True)
json.dump(out, open("state/insights.json", "w"), indent=1, ensure_ascii=False)
print({k: (v.get("username"), len(v.get("media", []))) for k, v in out["accounts"].items()})
