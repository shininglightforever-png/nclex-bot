"""Caption calls to action, matched to the question's topic.

Ryan's Gumroad store has one 150-question bank per main area. Each caption
points to the bank for its topic, or to the whole store when there isn't one.
The wording is honest: commenting gets a link, not free banks. Only the FREE
line promises something free, and the FREE DM really sends 20 free questions.
"""
import re

STORE = "https://shinelight37.gumroad.com"

# topic word (lowercase, matched as a substring) -> (bank name, product link)
BANKS = [
    (("pharm", "medication", "drug"), ("Pharm", f"{STORE}/l/pharm")),
    (("dosage", "calc", "math", "drip"), ("Dosage Calc", f"{STORE}/l/dosagecalc")),
    (("priorit", "delegat", "safety", "legal", "ethic", "triage", "management", "infection"),
     ("Prioritization", f"{STORE}/l/priority")),
    (("peds", "pediatric", "child"), ("Pediatrics", f"{STORE}/l/jjcqnw")),
    (("maternity", "ob", "newborn", "labor", "pregnan", "postpartum"), ("Maternity", f"{STORE}/l/maternity")),
    (("mental", "psych"), ("Psych", f"{STORE}/l/psych")),
    (("cardiac", "respiratory", "endocrine", "neuro", "renal", "gi", "hemat", "electrolyte",
      "med-surg", "medsurg", "musculo", "oncol", "periop", "fluid"), ("Med-Surg", f"{STORE}/l/medsurg")),
]


def bank_for(topics):
    """Return (name, link) if every topic maps to the same bank, else None."""
    found = set()
    for t in topics:
        t = (t or "").lower().strip()
        hit = None
        for words, bank in BANKS:
            # short words like "ob" and "gi" must match a whole word
            if any(re.search(rf"\b{re.escape(w)}\b", t) if len(w) <= 3 else w in t for w in words):
                hit = bank
                break
        if hit is None:
            return None
        found.add(hit)
    return found.pop() if len(found) == 1 else None


def what(topics):
    b = bank_for(topics)
    # Every link goes to the whole store, so name the matching bank as part of it
    return f"my NCLEX question banks (including 150 {b[0]} questions)" if b else "my NCLEX question banks"


# Reels. build_day writes the link-in-bio version, which is right for TikTok.
# post.py swaps it for the comment version on Instagram and the Facebook Page,
# where the BANK and FREE comment automations are set up.
def bio_lines(topics):
    return (f"📚 Link in bio for {what(topics)}\n\n"
            f"🎁 Link in bio for 20 free practice questions")


BIO_BANK = re.compile(r"📚 Link in bio for (.+)")
BIO_FREE = "🎁 Link in bio for 20 free practice questions"
OLD_BIO = "📚 Want 150 more? Full NCLEX question bank with rationales: link in bio"
OLD_COMMENT = "📩 Comment BANK and I'll DM you 150 more NCLEX practice questions with rationales"


def to_bio_version(cap):
    """TikTok reels: update reels queued before this change."""
    return cap.replace(OLD_BIO, bio_lines([]))


def to_comment_version(cap):
    cap = cap.replace(OLD_BIO, bio_lines([]))  # reels queued before this change
    cap = cap.replace(OLD_COMMENT, bio_lines([]))
    cap = BIO_BANK.sub(lambda m: f"📩 Comment BANK and I'll DM you the link to {m.group(1)}", cap)
    return cap.replace(BIO_FREE, "🎁 Comment FREE for 20 free practice questions")


# Facebook profile and small TikTok photo posts: no comment automation there,
# so the caption points to the profile, where the store is linked.
def profile_lines(topic, where="my profile"):
    w = what([topic])
    return (f"📚 {w[0].upper() + w[1:]} are linked on {where} 👤\n\n"
            f"🎁 So are 20 free practice questions")


def link_comment(topic):
    b = bank_for([topic])
    if b:
        return f"📚 150 {b[0]} questions with full rationales 👉 {b[1]}"
    return f"📚 NCLEX question banks with full rationales, plus 20 free questions 👉 {STORE}"
