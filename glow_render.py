"""
LifeOS glow style for reels and profile photo cards.

Uses Ryan's LifeOS app files (lifeos/style.css, theme.js, figtree.woff2) and the
same light-beam shader (lifeos/beams_ctl.js). Beams drift the whole reel and
ripple when each answer is revealed.

Needs: pip install playwright --break-system-packages && python -m playwright install chromium

Reel timing matches the old format: per question 15 s question + countdown,
2 s answer reveal, 5 s rationale, then a 3 s end card (69 s total).
"""
import base64, io, json, math, pathlib, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # set itself up on a fresh machine
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright", "--break-system-packages"], check=True)
    from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent / "lifeos"
URL = (HERE / "post.html").as_uri()
W, FPS = 1080, 30
Q_SECS, A_SECS, R_SECS, END_SECS = 15, 2, 5, 3
# LifeOS themes, rotated per post. Gold left out on purpose (Ryan doesn't like it).
THEMES = ["aurora", "ocean", "sunset", "emerald", "cherry", "ice", "neon"]
LAUNCH = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
HANDLE = "@ryan__glass"


def theme_for(n):
    return THEMES[n % len(THEMES)]


FIT_JS = """() => {
  const H = innerHeight - 10, q = document.querySelector('.quote blockquote'),
        last = () => Math.max(...[...document.querySelectorAll('#home > *')].map(e => e.getBoundingClientRect().bottom));
  const R = document.documentElement.style;
  let qs = parseFloat(getComputedStyle(q).fontSize), os = 16, pip = 14, g = 0;
  while (last() > H && g++ < 60) {
    if (pip > 9) { pip -= 1; R.setProperty('--pip', pip + 'px'); R.setProperty('--pig', Math.max(6, 9-(14-pip)*.5) + 'px'); R.setProperty('--phm', '10px'); }
    else if (qs > 20) { qs -= 1; q.style.fontSize = qs + 'px'; }
    else if (os > 13.5) { os -= .5; R.setProperty('--opt', os + 'px'); }
    else break;
  }
  return {qs: q.style.fontSize, pip, os};
}"""
APPLY_FIT = """f => {const R=document.documentElement.style;R.setProperty('--pip',f.pip+'px');
  R.setProperty('--pig',Math.max(6,9-(14-f.pip)*.5)+'px');R.setProperty('--phm','10px');R.setProperty('--opt',f.os+'px');
  if(f.qs)document.querySelector('.quote blockquote').style.fontSize=f.qs}"""
# everything hidden except the glowing card's text/overlay, so live beams can go underneath
FG_CSS = """html,body{background:transparent!important}.aurora,header{visibility:hidden!important}
#home>*:not(.quote){visibility:hidden!important}#beams{visibility:hidden!important}
.quote{background:transparent!important;box-shadow:inset 0 1px 1px rgba(255,255,255,.22),inset 0 0 0 1px rgba(255,255,255,.07)!important}"""


# Instagram/TikTok safe area: iPhones crop the sides of a 9:16 reel and the app's
# buttons + caption cover the bottom, so keep everything inside the clear middle.
SAFE_SCALE = 0.82  # whole original layout shrunk evenly into the clear middle
SAFE_TOP = 40  # CSS px pushed down from the top
# Laid out natively at the smaller size (not a shrunk screenshot), so text stays sharp:
# the page gets a wider viewport and the original 430 px layout sits centered in it.
SAFE_CSS = f"main{{width:430px!important;box-sizing:border-box;margin:{SAFE_TOP}px auto 0!important}}"
SAFE = True  # reels use the safe-area layout (Ryan approved Jan 1)


QUOTE_GLOW = (".quote{box-shadow:0 18px 50px -22px rgba(var(--violet),.55),0 0 0 1px rgba(255,255,255,.12),"
              "inset 0 1px 0 rgba(255,255,255,.4)!important}")


class Browser:
    def __init__(self):
        self.p = sync_playwright().start()
        try:
            self.b = self.p.chromium.launch(args=LAUNCH)
        except Exception:
            subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
            self.b = self.p.chromium.launch(args=LAUNCH)

    def page(self, D, theme, H, css_w, fit=None):
        safe = SAFE and D.get("kind") == "reel"
        if safe:
            css_w = round(css_w / SAFE_SCALE)
        scale = W / css_w
        ctx = self.b.new_context(viewport={"width": css_w, "height": round(H / scale)}, device_scale_factor=scale)
        ctx.add_init_script(f"try{{localStorage.setItem('lifeos-theme-v1',JSON.stringify({{id:{json.dumps(theme)}}}))}}catch(e){{}}")
        pg = ctx.new_page(); pg.goto(URL)
        pg.evaluate("D => buildPost(D)", D)
        if safe:
            pg.add_style_tag(content=SAFE_CSS)
        if fit:
            pg.evaluate(APPLY_FIT, fit)
        else:  # same height budget as the full-size layout, just starting lower
            lim = f"{SAFE_TOP + round(H * 430 / W) - 10}" if safe else "innerHeight - 10"
            fit = pg.evaluate(FIT_JS.replace("innerHeight - 10", lim))
        # the app's deep drop glow under the top box gets cut off in a straight line on reels;
        # a softer, tighter glow fades out on its own
        pg.add_style_tag(content=QUOTE_GLOW)
        pg.evaluate("document.querySelector('.quote').classList.add('lit')")
        return ctx, pg, fit

    def close(self):
        self.b.close(); self.p.stop()


def _img(b, H):
    return Image.open(io.BytesIO(b)).convert("RGBA").resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------- reels
def _screen(B, variants, theme):
    H, css_w = 1920, 430
    ctx, pg, fit = B.page(variants[0], theme, H, css_w)
    r = pg.evaluate("(()=>{const e=document.querySelector('.quote'),b=e.getBoundingClientRect();"
                    "return [b.left,b.top,b.width,b.height,parseFloat(getComputedStyle(e).borderTopLeftRadius)]})()")
    bases = [_img(pg.screenshot(), H)]
    for D in variants[1:]:
        c2, p2, _ = B.page(D, theme, H, css_w, fit); bases.append(_img(p2.screenshot(), H)); c2.close()
    pg.add_style_tag(content=FG_CSS)
    fg = _img(pg.screenshot(omit_background=True), H)
    bctx, bpg, _ = B.page(variants[0], theme, H, css_w, fit)
    bpg.add_script_tag(path=str(HERE / "beams_ctl.js"))
    # beams drawn at the exact video pixel size of the box (no upscaling)
    sc = W / (round(css_w / SAFE_SCALE) if SAFE else css_w)
    bpg.evaluate(f"BEAMS.size({round(r[2] * sc)},{round(r[3] * sc)})")
    s = W / (round(css_w / SAFE_SCALE) if SAFE else css_w)  # page pixels -> video pixels
    box = [round(v * s) for v in r[:4]]
    # smooth (anti-aliased) rounded edge: draw 4x big, shrink, soften slightly
    k = 4; mask = Image.new("L", (box[2] * k, box[3] * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, box[2] * k - 1, box[3] * k - 1), round(r[4] * s * k), fill=255)
    mask = mask.resize((box[2], box[3]), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
    ctx.close()
    return dict(bases=bases, fg=fg.crop((box[0], box[1], box[0] + box[2], box[1] + box[3])), box=box, mask=mask,
                bpg=bpg, bctx=bctx)


def _motion(t, reveal_at=None):
    hx = 0.55 + 0.28 * math.sin(t * 0.23); hy = 0.5 + 0.25 * math.sin(t * 0.31 + 1.3)
    pull = 0.18 + 0.12 * (0.5 + 0.5 * math.sin(t * 0.17)); taps = []
    if reveal_at is not None and 0 <= t - reveal_at < 2.6:
        age = t - reveal_at; k = math.exp(-age * 1.2)
        taps = [[0.5, 0.45, age]]; pull += 0.8 * math.exp(-age * 1.6)
        hx += (0.5 - hx) * k; hy += (0.45 - hy) * k
    return [hx, hy], min(1.0, pull), taps


def _screens(questions):
    n = len(questions); out = []
    for i, q in enumerate(questions):
        qt, tp = q.get("qtype", "NCLEX"), q.get("topic", "")
        tabs = [qt] if (not tp or tp.lower() == qt.lower()) else [qt, tp]
        sub = " · ".join(tabs)
        base = dict(kind="reel", metaTop=f"Question {i + 1} of {n}", metaSub=sub, title=q["question"],
                    ref="NCLEX practice", listTitle="Choose one", count=f"{i + 1} of {n}",
                    handle=f"Follow {HANDLE} for daily NCLEX practice", options=q["options"], tabs=tabs)
        count = [dict(base, head="Your answer?", pill=f"{s}s", timer=s / Q_SECS) for s in range(Q_SECS, 0, -1)]
        ans = [dict(base, head=f"Answer: {q['answer']}", pill="Correct", pillOk=True, reveal=True, answer=q["answer"])]
        last = i == n - 1
        why = [dict(base, tabs=["Rationale"] + ([tp] if tp else []), head=q.get("answer_label") or f"Answer: {q['answer']}",
                    pill=q["answer"], pillOk=True, listTitle="Why", bullets=q["bullets"],
                    bar="How many did you get?" if last else "Next question coming up", barGlyph="→")]
        out += [(count, 1, False), (ans, A_SECS, True), (why, R_SECS, False)]
    end = [dict(kind="reel", metaTop="NCLEX Question Bank", metaSub="150 questions", tabs=["Bank", "Rationales"],
                title="Want 150 more NCLEX questions?", ref="Organized by body system", head="Study smarter.",
                listTitle="What you get", icon="spark", noLetters=True,
                options=["150 NCLEX-style questions", "Full rationale for every answer", "Sorted by body system",
                         "Instant download"], bar="Link in bio", barGlyph="→", handle=HANDLE)]
    out.append((end, END_SECS, False))
    return out


def render_reel(questions, out_mp4, theme="aurora", browser=None):
    B = browser or Browser(); H = 1920
    total = len(questions) * (Q_SECS + A_SECS + R_SECS) + END_SECS
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-t", str(total), "-i", "anullsrc=r=44100:cl=stereo",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-shortest", "-movflags", "+faststart", out_mp4], stdin=subprocess.PIPE)
    t = 0.0
    for variants, secs, reveal in _screens(questions):
        S = _screen(B, variants, theme); start = t
        for base in S["bases"]:
            for _ in range(int(secs * FPS)):
                hand, pull, taps = _motion(t, start if reveal else None)
                url = S["bpg"].evaluate(f"BEAMS.frame({t},{json.dumps(hand)},{pull},{json.dumps(taps)})")
                beams = Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))).convert("RGBA").resize(
                    (S["box"][2], S["box"][3]), Image.LANCZOS)
                beams.alpha_composite(S["fg"])
                frame = base.copy(); frame.paste(beams, tuple(S["box"][:2]), S["mask"])
                ff.stdin.write(frame.convert("RGB").tobytes())
                t += 1 / FPS
        S["bctx"].close()
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    if browser is None:
        B.close()


# ---------------------------------------------------------------- photo cards
def photo_card(q, num, out_png, theme="aurora", browser=None):
    B = browser or Browser(); H = 1350
    D = dict(kind="card", tabs=["NCLEX", q.get("topic", ""), f"#{num}"], title=q["question"],
             ref=f"Question #{num} · {HANDLE}", listTitle="Your answer?", options=q["options"],
             bar="Comment your answer below", barGlyph="＋")
    ctx, pg, _ = B.page(D, theme, H, 500)
    pg.add_script_tag(path=str(HERE / "beams_ctl.js"))
    pg.evaluate("(()=>{const c=document.getElementById('beams'),b=c.getBoundingClientRect();"
                "BEAMS.size(Math.round(b.width*2),Math.round(b.height*2));BEAMS.frame(%s,[.62,.5],.25,[])})()" % (num % 40))
    _img(pg.screenshot(), H).convert("RGB").save(out_png)
    ctx.close()
    if browser is None:
        B.close()
