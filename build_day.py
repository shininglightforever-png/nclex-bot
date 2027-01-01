"""
Turns a day's questions into rendered media + a posting plan.

  python build_day.py questions.json 2026-11-03

Writes queue/<date>/ with images, videos and plan.json,
and bumps state/counter.json so numbering keeps going.
"""
import json, os, sys, shutil
from concurrent.futures import ProcessPoolExecutor
from glow_render import render_reel, photo_card, theme_for  # LifeOS glow style (old Pillow style: reel3.py / photo_card.py)
from kit import write_kit
from cta import bio_lines

HASHTAGS = "#nclex #nclexprep #nursingstudent #nursingschool #nclexrn #futurenurse #nursing"
# Reels: every slot of the day including overnight (local time)
POST_TIMES = ["01:15", "03:15", "05:15", "08:15", "10:15", "12:15", "15:15", "17:15", "19:15", "21:15", "23:15"]
# Suggested times for the hand-posted profile photos
PHOTO_TIMES = ["08:15", "10:15", "12:15", "15:15", "17:15", "19:15", "21:15"]


def main(src, date, folder=None):
    data = json.load(open(src))
    os.makedirs("state", exist_ok=True)
    counter_path = "state/counter.json"
    start = json.load(open(counter_path))["next"] if os.path.exists(counter_path) else 154
    out = f"queue/{folder or date}"
    os.makedirs(out, exist_ok=True)
    qs = data["questions"]
    made = [{"num": start + i, "q": q} for i, q in enumerate(qs)]
    nxt = start + len(qs)
    items = []
    # keep the full question data with the day so it can be re-rendered later
    json.dump(data, open(f"{out}/questions.json", "w"), indent=1)
    jobs = []
    # Ryan's original format: 3 questions per 66 second reel
    for i in range(0, len(made) - 2, 3):
        group = made[i:i + 3]
        rid = f"{group[0]['num']:04d}-{group[-1]['num']:04d}"
        v = f"{out}/{rid}_reel.mp4"
        jobs.append(([g["q"] for g in group], v, theme_for(group[0]["num"])))
        hook = group[0]["q"].get("caption", "3 NCLEX questions. How many can you get?")
        cap = (f"{hook}\n\n🧠 3 NCLEX questions. Answer before the timer runs out!"
               f"\n\n👇 How many did you get? Comment below"
               f"\n\n{bio_lines([g['q'].get('topic', '') for g in group])}"
               f"\n\n❤️ Follow @ryan__glass for daily NCLEX practice"
               f"\n\n{HASHTAGS}")
        items.append({
            "id": rid,
            "time": f"{date}T{POST_TIMES[len(items) % len(POST_TIMES)]}:00",
            "video": v,
            "caption": cap,
            "platforms": ["ig_reel", "fb_reel"],  # add "tiktok_inbox" once TikTok is linked
        })
    # each reel gets its own LifeOS theme; render 4 at a time
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(render_reel, *zip(*jobs)))
    # photo kit for the personal Facebook profile (posted by hand)
    photos = []
    pc_path = "state/photo_counter.json"
    pnum = json.load(open(pc_path))["next"] if os.path.exists(pc_path) else 238
    os.makedirs(f"{out}/photos", exist_ok=True)
    for i, q in enumerate(data.get("photo_questions", [])):
        img = f"{out}/photos/{pnum:04d}.png"
        photo_card(q, pnum, img, theme_for(pnum))
        photos.append({"num": pnum, "image": img, "topic": q.get("topic", ""),
                       "time": PHOTO_TIMES[i % len(PHOTO_TIMES)],
                       "question": q["question"],
                       "caption": q["fb_caption"].replace("{NUM}", str(pnum))})
        pnum += 1
    json.dump({"next": pnum}, open(pc_path, "w"))
    json.dump({"date": date, "items": items, "photos": photos}, open(f"{out}/plan.json", "w"), indent=2)
    write_kit()
    json.dump({"next": nxt}, open(counter_path, "w"))
    # running list of every question used, so new batches never repeat
    hist_path = "state/history.json"
    hist = json.load(open(hist_path)) if os.path.exists(hist_path) else []
    hist += [{"num": m["num"], "topic": m["q"].get("topic", ""), "question": m["q"]["question"]}
             for m in made]
    hist += [{"num": f"P{p['num']}", "topic": p["topic"], "question": p["question"]} for p in photos]
    json.dump(hist, open(hist_path, "w"), indent=1)
    print(f"{date}: {len(made)} questions, {len(items)} reels, next #{nxt}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
