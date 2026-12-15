#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the whole Clayton Conroy site into ./site
   python3 build.py
"""
import os, re, json, html, hashlib, shutil, datetime
from PIL import Image, ImageOps
from data import *

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "site")
BASE = BIZ["site_url"].rstrip("/")
TODAY = datetime.date.today().isoformat()
e = html.escape


def slug(s):
    s = re.sub(r"\(.*?\)", "", s).strip().lower().replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def h(s, n=1000):
    return int(hashlib.md5(s.encode()).hexdigest(), 16) % n


def write(path, content):
    p = os.path.join(OUT, path.lstrip("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf8") as f:
        f.write(content)


# ---------------------------------------------------------------- images
IMG = {}  # id -> dict(name,w,h,sizes)


def build_images():
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    for pid, (alt, cats, cap) in PHOTOS.items():
        src = os.path.join(SRC, "photos", "p%02d.jpg" % pid)
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        name = "%s-%02d" % (slug(cap)[:40], pid)
        sizes = []
        for w in (480, 900, 1500, 2000):
            ww = min(w, im.width)
            if ww in sizes:
                break
            dst = os.path.join(OUT, "img", "%s-%d.webp" % (name, ww))
            if not os.path.exists(dst):
                r = im.resize((ww, round(im.height * ww / im.width)), Image.LANCZOS)
                r.save(dst, "WEBP", quality=78, method=6)
            sizes.append(ww)
        IMG[pid] = dict(name=name, w=im.width, h=im.height, sizes=sizes, alt=alt, cats=cats, cap=cap)
    # social share image + logo copies
    og = os.path.join(OUT, "img", "og.jpg")
    im = Image.open(os.path.join(SRC, "photos", "p00.jpg")).convert("RGB")
    w, hh = im.size
    ch = round(w * 630 / 1200)
    top = max(0, (hh - ch) // 2 - 40)
    im.crop((0, top, w, top + ch)).resize((1200, 630), Image.LANCZOS).save(og, "JPEG", quality=84)
    lg = Image.open(os.path.join(SRC, "photos", "logo.jpg")).convert("RGB")
    lg.save(os.path.join(OUT, "img", "clayton-conroy-roofing-logo.png"))


USED = set()  # photos already shown on the page being built


def fresh():
    USED.clear()


def img(pid, sizes="(max-width:680px) 100vw, 50vw", cls="", eager=False, alt=None):
    USED.add(pid)
    m = IMG[pid]
    srcset = ", ".join("/img/%s-%d.webp %dw" % (m["name"], s, s) for s in m["sizes"])
    mid = m["sizes"][min(1, len(m["sizes"]) - 1)]
    return '<img src="/img/%s-%d.webp" srcset="%s" sizes="%s" width="%d" height="%d" alt="%s"%s%s>' % (
        m["name"], mid, srcset, sizes, m["w"], m["h"], e(alt or m["alt"]),
        ' class="%s"' % cls if cls else "",
        ' fetchpriority="high"' if eager else ' loading="lazy" decoding="async"')


def big(pid):
    m = IMG[pid]
    return "/img/%s-%d.webp" % (m["name"], m["sizes"][-1])


def by_cat(cats, n, seed="", exclude=()):
    pool = [p for p, m in IMG.items() if set(m["cats"]) & set(cats) and p not in LOW_RES and p not in exclude and p not in USED and p not in (0, 11, 13, 28)]
    pool.sort(key=lambda p: h(seed + str(p)))
    return pool[:n]


# ---------------------------------------------------------------- shared bits
ICON = {
 "phone": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z"/></svg>',
 "wa": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 21l1.7-5A9 9 0 1 1 8 19.3z"/><path d="M9 9.5c0 3 2.5 5.5 5.5 5.5l1.5-1.5-2-1-1 .8a4 4 0 0 1-1.8-1.8l.8-1-1-2z" fill="currentColor" stroke="none"/></svg>',
 "mail": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/></svg>',
 "pin": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/></svg>',
 "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>',
}

ROOF_MARK = '<svg viewBox="0 0 184 46" aria-hidden="true"><defs><linearGradient id="rg" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#ffc21a"/><stop offset="1" stop-color="#ff5a1f"/></linearGradient></defs><g fill="url(#rg)"><path d="M0 46 72 4l22 13-9 5-13-8-54 32z"/><path d="M34 46 76 21l9 5-33 20z"/><path d="M68 32 110 4l74 42h-20l-54-31-30 20z"/><path d="M136 8h13v22l-13-8z"/></g></svg>'


def logo(tag="a"):
    inner = ROOF_MARK + "<b>Clayton Conroy</b><small>Roofing &amp; Guttering</small>"
    if tag == "a":
        return '<a class="logo" href="/" aria-label="%s, home">%s</a>' % (e(BIZ["name"]), inner)
    return '<div class="logo">%s</div>' % inner


TEL = "tel:" + BIZ["phone_tel"]
WA = "https://wa.me/" + BIZ["whatsapp"]
SVC = {s["slug"]: s for s in SERVICES}


def header(cur=""):
    dd = "".join('<a href="/%s/">%s<small>%s</small></a>' % (s["slug"], e(s["name"]), e(s["blurb"].split(".")[0]) + ".") for s in SERVICES)
    def a(href, label):
        return '<a href="%s"%s>%s</a>' % (href, ' aria-current="page"' if cur == href else "", label)
    msub = "".join('<a href="/%s/">%s</a>' % (s["slug"], e(s["name"])) for s in SERVICES)
    marea = "".join('<a href="/roofers/%s/">Roofers %s</a>' % (c["slug"], c["name"]) for c in COUNTIES)
    return f'''<a class="skip" href="#main">Skip to content</a>
<div class="strip"><div class="wrap"><span><b>★★★★★</b> 5-star rated on Google</span><span class="hide-s">{e(BIZ["hours"])}</span><span class="hide-s">Dublin &amp; 18 counties</span></div></div>
<header class="hdr"><div class="wrap">
{logo()}<a class="verif" href="{BIZ["google_ie"]}" target="_blank" rel="noopener" aria-label="Google Verified business, see our Google profile"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#1a73e8" d="M12 1.5l2.6 1.9 3.2-.1 1 3 2.6 1.9-1 3.1 1 3-2.6 1.9-1 3-3.2-.1L12 21l-2.6-1.9-3.2.1-1-3-2.6-1.9 1-3-1-3.1L5.2 6.3l1-3 3.2.1z"/><path fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M8 11.8l2.7 2.7L16 9.2"/></svg><span><i>Google</i> <i>Verified</i></span></a>
<nav class="nav" aria-label="Main">
<div class="dd"><button type="button" aria-expanded="false" aria-haspopup="true">Services</button><div class="dd-menu">{dd}</div></div>
{a("/roofers/", "Areas")}{a("/our-work/", "Our work")}{a("/about/", "About")}{a("/contact/", "Contact")}
</nav>
<a class="btn btn-line btn-sm" href="{TEL}">{ICON["phone"]}<span>{BIZ["phone_display"]}</span></a>
<a class="btn btn-fire" href="#quote">Free quote</a>
<button class="burger" type="button" aria-label="Open menu" aria-expanded="false"><span></span></button>
</div></header>
<div class="mnav" aria-label="Mobile menu"><div class="top">{logo("div")}<button class="burger close" type="button" aria-label="Close menu" style="display:grid">✕</button></div>
<a href="/">Home</a><a href="/our-work/">Our work</a><a href="/about/">About</a><a href="/contact/">Contact</a>
<h5>Services</h5><div class="sub">{msub}</div>
<h5>Areas</h5><div class="sub">{marea}<a href="/roofers/">All areas</a></div>
<a class="btn btn-fire" href="{TEL}">Call {BIZ["phone_display"]}</a></div>'''


NEED = [s["name"] for s in SERVICES] + ["Not sure, need advice"]


ICON["google"] = '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.6-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.6-.4-3.5z"/></svg>'
ICON["send"] = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'
ICON["shield"] = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/></svg>'
ICON["wafill"] = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.5 14.4c-.3-.1-1.8-.9-2-1-.3-.1-.5-.1-.7.1-.2.3-.8 1-.9 1.2-.2.2-.3.2-.6.1-.3-.1-1.3-.5-2.4-1.5-.9-.8-1.5-1.8-1.7-2.1-.2-.3 0-.5.1-.6l.4-.5c.2-.2.2-.3.3-.5.1-.2 0-.4 0-.5l-.9-2.2c-.2-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.5s1.1 2.9 1.2 3.1c.1.2 2.1 3.2 5.1 4.5.7.3 1.3.5 1.7.6.7.2 1.4.2 1.9.1.6-.1 1.8-.7 2-1.4.2-.7.2-1.3.2-1.4-.1-.1-.3-.2-.6-.3zM12 21.8a9.9 9.9 0 0 1-5-1.4l-.4-.2-3.7 1 1-3.6-.2-.4A9.8 9.8 0 1 1 12 21.8zm8.4-18.2A11.8 11.8 0 0 0 1.7 17.9L0 24l6.3-1.7A11.8 11.8 0 0 0 24 12a11.7 11.7 0 0 0-3.6-8.4z"/></svg>'


def quote_form(fid, heading="Get your free quote", sub=None, place="", svc=""):
    sub = sub or "Tell us about your roof and we will get straight back to you."
    opts = '<option value="">Choose…</option>' + "".join(
        '<option%s>%s</option>' % (" selected" if n == svc else "", e(n)) for n in NEED)
    key = BIZ["web3forms_key"]
    f = fid
    return f'''<form class="form qf" id="{fid}" data-wa="{BIZ["whatsapp"]}" data-email="{BIZ["email"]}" data-key="{key}" novalidate>
<div class="qf-head"><span class="qf-badge">Free quote · 24/7 callouts</span><h2>{heading}</h2><p>{sub}</p></div>
<div class="qf-body">
<input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="row"><div><label for="{f}-name">Name</label><input id="{f}-name" name="name" autocomplete="name" placeholder="Your name" required></div>
<div><label for="{f}-phone">Phone</label><div class="tel"><span class="cc" aria-hidden="true">+353</span><input id="{f}-phone" name="phone" type="tel" inputmode="numeric" autocomplete="tel-national" maxlength="16" placeholder="851234567" aria-label="Phone number, 9 digits after +353" required></div></div></div>
<div><label for="{f}-email">Email (optional)</label><input id="{f}-email" name="email" type="email" autocomplete="email" inputmode="email" maxlength="120" placeholder="you@example.com"></div>
<div class="row"><div><label for="{f}-area">Town / area</label><input id="{f}-area" name="area" value="{e(place)}" placeholder="e.g. Swords" autocomplete="address-level2"></div>
<div><label for="{f}-svc">What do you need?</label><select id="{f}-svc" name="service">{opts}</select></div></div>
<div><label for="{f}-det">Details (optional)</label><textarea id="{f}-det" name="message" rows="2" placeholder="e.g. leak above the back bedroom after the storm"></textarea></div>
<p class="err" role="alert">Please add your name and phone number.</p>
<button type="submit" class="btn btn-fire btn-submit">{ICON["send"]}<span>Send my free quote request</span></button>
<button type="button" class="wa-alt" data-send="wa">{ICON["wafill"]} or send it on WhatsApp instead</button>
<p class="ok" role="status">{"Thanks! Your request has been sent. We will be in touch shortly. For anything urgent, call us on " if key else "Thanks! Your request is ready to send. If nothing opened, call or text us on "}{BIZ["phone_display"]}.</p>
<p class="note">{ICON["shield"]} Free written quotes · <a class="gr" href="{BIZ["google_ie"]}" target="_blank" rel="noopener"><span class="gg">{ICON["google"]}</span><span class="stars">★★★★★</span> Google reviews</a> · or call <a href="{TEL}">{BIZ["phone_display"]}</a></p>
</div>
</form>'''


def quote_section(heading="Tell us what the roof is doing", sub=None, place="", svc="", sid="free-quote"):
    sub = sub or "Send a few details and we will come back to you with a time to look at it. Photos help. Quotes are free and written down."
    return f'''<section class="dark slates" id="{sid}"><div class="wrap quote">
<div class="rv"><span class="eyebrow">Free written quote</span><h2>{heading}</h2><p class="lead">{sub}</p>
<ul class="contact-lines">
<li><a href="{TEL}"><i>{ICON["phone"]}</i><span><small>Call or text</small>{BIZ["phone_display"]}</span></a></li>
<li><a href="{WA}" rel="noopener" target="_blank"><i>{ICON["wa"]}</i><span><small>WhatsApp, send photos</small>Message us on WhatsApp</span></a></li>
<li><a href="mailto:{BIZ["email"]}"><i>{ICON["mail"]}</i><span><small>Email</small>{BIZ["email"]}</span></a></li>
<li><a href="/roofers/"><i>{ICON["clock"]}</i><span><small>{e(BIZ["hours"])}</small>Dublin &amp; 18 counties</span></a></li>
</ul></div>
<div class="rv">{quote_form("quote-2", "Get your free quote", None, place, svc)}</div></div></section>'''


def footer():
    sv = "".join('<li><a href="/%s/">%s</a></li>' % (s["slug"], e(s["name"])) for s in SERVICES)
    ar = "".join('<li><a href="/roofers/%s/">Roofers %s</a></li>' % (c["slug"], c["name"]) for c in COUNTIES)
    return f'''<footer class="ftr"><div class="wrap">
<div class="ftr-grid">
<div>{logo("div")}<p>Roofing, guttering and roofline work across Dublin, Leinster, Connacht, Cavan and Monaghan. Repairs, re-roofs, slate, tile, flat roofs, chimneys and leadwork, done to a standard you can see from the street.</p>
<p><a href="{BIZ["facebook"]}" rel="noopener" target="_blank">Facebook</a> · <a href="{BIZ["google_ie"]}" rel="noopener" target="_blank">Google reviews</a></p></div>
<div><h4>Services</h4><ul>{sv}</ul></div>
<div><h4>Areas</h4><ul>{ar}<li><a href="/roofers/">All towns we cover</a></li></ul></div>
<div><h4>Contact</h4><ul><li><a href="{TEL}">Call {BIZ["phone_display"]}</a></li><li><a href="{WA}" rel="noopener" target="_blank">Message us on WhatsApp</a></li><li><a href="mailto:{BIZ["email"]}">{BIZ["email"]}</a></li><li>Dublin, Ireland</li><li>{e(BIZ["hours"])}</li><li><a href="/our-work/">Our work</a></li><li><a href="/about/">About us</a></li><li><a href="/contact/">Contact</a></li><li><a href="/privacy/">Privacy</a></li></ul></div>
</div>
<div class="ftr-word" aria-hidden="true">Clayton Conroy</div>
<div class="ftr-base"><span>© <span data-year>{datetime.date.today().year}</span> {e(BIZ["legal"])}. All rights reserved.</span><a class="made" href="https://almlabmarketing.com/" rel="noopener" target="_blank">Website by ALM Lab</a></div>
</div></footer>
<div class="callbar"><a href="{TEL}">{ICON["phone"]}Call</a><a class="w" href="{WA}" rel="noopener" target="_blank">{ICON["wa"]}WhatsApp</a><a class="q" href="#quote">Free quote</a></div>'''


def business_ld():
    return {
        "@type": "RoofingContractor", "@id": BASE + "/#business", "name": BIZ["name"], "legalName": BIZ["legal"],
        "url": BASE + "/", "telephone": BIZ["phone_tel"], "email": BIZ["email"], "slogan": BIZ["tagline"],
        "image": BASE + "/img/og.jpg", "logo": BASE + "/img/clayton-conroy-roofing-logo.png",
        "address": {"@type": "PostalAddress", "addressLocality": "Dublin", "addressCountry": "IE"},
        "areaServed": [{"@type": "AdministrativeArea", "name": "County " + c["name"]} for c in COUNTIES],
        "openingHoursSpecification": {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], "opens": "00:00", "closes": "23:59"},
        "sameAs": [BIZ["facebook"], BIZ["google_ie"]],
        "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Roofing services", "itemListElement": [
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"], "url": BASE + "/" + s["slug"] + "/"}} for s in SERVICES]},
    }


def crumbs_ld(trail):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(trail)]}


def faq_ld(faqs):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}


def faq_html(faqs):
    return '<div class="faq">' + "".join('<details%s><summary>%s</summary><p>%s</p></details>' % (" open" if i == 0 else "", e(q), e(a)) for i, (q, a) in enumerate(faqs)) + "</div>"


def crumbs_html(trail):
    out = ['<a href="/">Home</a>']
    for n, u in trail[1:-1]:
        out.append('<span><a href="%s">%s</a></span>' % (u, e(n)))
    out.append('<span aria-current="page">%s</span>' % e(trail[-1][0]))
    return '<nav class="crumbs" aria-label="Breadcrumb">%s</nav>' % "".join(out)


PAGES = []  # (url, priority)


def tracking():
    ids = [x for x in (BIZ.get("ga4_id"), BIZ.get("google_ads_id")) if x]
    if not ids:
        return ""
    cfg = json.dumps({"ads": BIZ.get("google_ads_id", ""), "form": BIZ.get("ads_label_form", ""), "call": BIZ.get("ads_label_call", ""), "wa": BIZ.get("ads_label_whatsapp", "")})
    return ('<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}'
            'var ccc=null;try{ccc=localStorage.getItem("cc-consent")}catch(e){}var ccg=ccc==="granted"?"granted":"denied";'
            'gtag("consent","default",{ad_storage:ccg,ad_user_data:ccg,ad_personalization:"denied",analytics_storage:ccg,wait_for_update:500});'
            'gtag("js",new Date());%swindow.CCR=%s</script>\n<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>'
            % ("".join('gtag("config","%s");' % i for i in ids), cfg, ids[0]))


def cookie_banner():
    if not (BIZ.get("ga4_id") or BIZ.get("google_ads_id")):
        return ""
    return ('<div id="ck" class="ck" hidden role="dialog" aria-label="Cookie choice"><p>We use cookies to measure our ads. <a href="/privacy/">Privacy policy</a></p>'
            '<div><button type="button" data-ck="granted">Accept</button><button type="button" data-ck="denied">Reject</button></div></div>\n'
            '<script>(function(){var b=document.getElementById("ck");if(!b)return;var v=null;try{v=localStorage.getItem("cc-consent")}catch(e){}if(!v)b.hidden=false;'
            'b.addEventListener("click",function(e){var k=e.target.getAttribute&&e.target.getAttribute("data-ck");if(!k)return;try{localStorage.setItem("cc-consent",k)}catch(e){}'
            'if(typeof gtag==="function")gtag("consent","update",{ad_storage:k,ad_user_data:k,ad_personalization:"denied",analytics_storage:k});b.hidden=true})})()</script>')


def page(url, title, desc, body, ld=None, cur="", prio=0.6, og=None, noindex=False):
    graph = [business_ld(), {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": BIZ["name"], "publisher": {"@id": BASE + "/#business"}}]
    graph += ld or []
    ldjson = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    canon = BASE + url
    doc = f'''<!doctype html>
<html lang="en-IE">
<head>
<meta charset="utf-8">
{tracking()}
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
{'<meta name="robots" content="noindex">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'}
<meta name="theme-color" content="#0c0d0f">
<meta name="geo.region" content="IE-D"><meta name="geo.placename" content="Dublin">
<meta property="og:type" content="website"><meta property="og:locale" content="en_IE">
<meta property="og:site_name" content="{e(BIZ["name"])}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:image" content="{BASE}{og or "/img/og.jpg"}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/archivo-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={VER}">
<script type="speculationrules">{{"prerender":[{{"where":{{"and":[{{"href_matches":"/*"}},{{"not":{{"href_matches":"/img/*"}}}}]}},"eagerness":"moderate"}}]}}</script>
<script type="application/ld+json">{ldjson}</script>
</head>
<body>
{header(cur)}
<main id="main">
{body}
</main>
{footer()}
<script src="/assets/site.js?v={VER}" defer></script>
{cookie_banner()}
</body>
</html>
'''
    write(url + "index.html" if url.endswith("/") else url, doc)
    if not noindex:
        PAGES.append((url, prio))


def band(text="Got a leak, a loose slate or a roof you are not sure about?"):
    return f'<div class="band"><div class="wrap"><h2>{text}</h2><div class="cta-row"><a class="btn" href="{TEL}">{ICON["phone"]}Call {BIZ["phone_display"]}</a><a class="btn btn-line" href="#quote">Get a free quote</a></div></div></div>'


SLIDES = [47, 44, 50, 36, 12, 25, 8, 46, 5, 16]   # wide, clean shots that work behind the hero text


def hero_slide(pid):
    """A later slideshow frame: not downloaded until the page has loaded."""
    USED.add(pid)
    m = IMG[pid]
    srcset = ", ".join("/img/%s-%d.webp %dw" % (m["name"], s, s) for s in m["sizes"])
    return '<img data-src="%s" data-srcset="%s" sizes="100vw" width="%d" height="%d" alt="" aria-hidden="true" decoding="async">' % (big(pid), srcset, m["w"], m["h"])


def hero(trail, eyebrow, h1, lead, photo, chips=None, extra="", form_h="Get your free quote", place="", svc="", sub=None, nslides=3):
    chips = chips or ["Google Verified", "Fully insured", "10-year guarantee", "Free written quotes", "24/7 emergency callouts"]
    fresh()
    m0 = IMG[photo]
    first = img(photo, "100vw", eager=True).replace("<img ", '<img class="on" ', 1).replace(
        'src="/img/%s-%d.webp"' % (m0["name"], m0["sizes"][min(1, len(m0["sizes"]) - 1)]), 'src="%s"' % big(photo), 1)
    strict = {"Guttering": ["gutter", "fascia"], "Fascia & Soffits": ["fascia", "gutter"]}.get(svc)
    if strict:
        more = by_cat(strict, 1, "slide" + svc)
    else:
        more = sorted([p for p in SLIDES if p not in USED and p in IMG], key=lambda p: h(str(photo) + place + svc + str(p)))[:nslides]
    slides = first + "".join(hero_slide(p) for p in more)
    return f'''<section class="hero dark"><div class="hero-bg">{slides}</div><div class="wrap">
<div class="hero-copy">{crumbs_html(trail) if trail else ""}<a class="hero-badge" href="{BIZ["google_ie"]}" target="_blank" rel="noopener"><span class="gg">{ICON["google"]}</span><span class="stars">★★★★★</span> 5-star rated on Google</a><span class="eyebrow">{eyebrow}</span><h1{' class="long"' if len(re.sub("<.*?>","",h1))>34 else ""}>{h1}</h1><p class="lead">{lead}</p>
<div class="cta-row"><a class="btn btn-fire" href="{TEL}">{ICON["phone"]}Call {BIZ["phone_display"]}</a><a class="btn btn-wa" href="{WA}" rel="noopener" target="_blank">{ICON["wa"]}WhatsApp us</a></div>
<ul class="chips">{"".join("<li>%s</li>" % c for c in chips)}</ul></div>
<div class="hero-form" id="quote">{quote_form("quote-form", form_h, sub, place, svc)}</div>
</div></section><section class="trust"><div class="wrap"><div><b>Google Verified</b><span>Checked and verified by Google</span></div><div><b>5-star rated</b><span>On Google reviews</span></div><div><b>Fully insured</b><span>Every job, every roof</span></div><div><b>10-year guarantee</b><span>On our roofing work</span></div><div><b>Free written quotes</b><span>Fixed price before any work</span></div><div><b>24/7 callouts</b><span>Storm damage and active leaks</span></div></div></section>'''


# ---------------------------------------------------------------- roof diagram
PARTS = [
 ("ridge", "roof-repairs", "Ridge, hips & loose tiles", "Roof repairs"),
 ("slates", "slate-tile-roofing", "Slates & tiles", "Slate & tile roofing"),
 ("chimney", "chimney-repairs", "Chimney stack & pots", "Chimney repairs"),
 ("lead", "leadwork", "Flashing & valleys", "Leadwork"),
 ("window", "roof-windows", "Roof windows", "Roof windows & skylights"),
 ("fascia", "fascia-soffits", "Fascia & soffit", "Fascia & soffits"),
 ("gutter", "guttering", "Gutters & downpipes", "Guttering"),
 ("flat", "flat-roofs", "Flat roof", "Flat roofs"),
]


def roof_svg():
    courses = ""
    for i, y in enumerate(range(130, 250, 20)):
        t = (y - 110) / 140.0
        x1, x2 = 130 - 40 * t, 470 + 40 * t
        courses += '<path class="course" d="M%.1f %d H%.1f"/>' % (x1, y, x2)
        off = 0 if i % 2 else 18
        for x in range(int(x1) + 20 + off, int(x2) - 6, 36):
            courses += '<path class="course" d="M%d %d v20"/>' % (x, y)
    def part(k, label, shapes, cx, cy):
        return ('<g class="part" data-k="%s" tabindex="0" role="link" aria-label="%s">%s<circle class="pulse" cx="%d" cy="%d" r="9"/><circle class="dot" cx="%d" cy="%d" r="8"/></g>'
                % (k, e(label), shapes, cx, cy, cx, cy))
    p = {k: lab for k, _, lab, _ in PARTS}
    return f'''<svg class="roof-svg" viewBox="0 0 720 470" role="group" aria-label="Diagram of a house roof. Choose the part that has the problem.">
<path class="ln" d="M20 440H700"/>
<rect class="fill" x="110" y="262" width="380" height="178"/>
<rect class="ln" x="150" y="300" width="70" height="80"/><path class="ln" d="M185 300v80M150 340h70"/>
<rect class="ln" x="380" y="300" width="70" height="80"/><path class="ln" d="M415 300v80M380 340h70"/>
<rect class="ln" x="268" y="330" width="62" height="110"/><circle cx="318" cy="388" r="3" fill="#5b616b"/>
<rect class="fill" x="490" y="336" width="180" height="104"/><rect class="ln" x="520" y="362" width="120" height="78"/><path class="ln" d="M560 362v78M600 362v78"/>
<path class="fill" d="M130 110H470L510 250H90Z"/>{courses}
<rect class="fill" x="360" y="52" width="56" height="74"/><rect class="fill" x="352" y="44" width="72" height="10"/><rect class="fill" x="368" y="26" width="14" height="18"/><rect class="fill" x="394" y="26" width="14" height="18"/>
<rect class="fill" x="190" y="152" width="62" height="54" rx="2"/><rect class="ln" x="198" y="160" width="46" height="38"/>
<rect class="fill" x="90" y="250" width="420" height="12"/>
<path class="ln" d="M82 246h436v6a6 6 0 0 1-6 6H88a6 6 0 0 1-6-6z" style="stroke-width:3"/>
<path class="ln" d="M500 258v24q0 8-6 12v146" style="stroke-width:5;stroke:#3d424a"/>
<rect class="fill" x="484" y="322" width="194" height="14"/><path class="fill" d="M556 322l10-20h44l10 20z"/>
{part("slates", p["slates"], '<path class="hl" d="M276 138H478L506 246H276Z"/>', 400, 196)}
{part("ridge", p["ridge"], '<path class="hl" d="M126 103H474L476 117H124Z"/>', 240, 110)}
{part("chimney", p["chimney"], '<path class="hl" d="M352 24H424V112H352Z"/>', 388, 70)}
{part("lead", p["lead"], '<path class="hl" d="M346 112H430V136H346Z"/>', 428, 126)}
{part("window", p["window"], '<rect class="hl" x="186" y="148" width="70" height="62" rx="3"/>', 221, 179)}
{part("gutter", p["gutter"], '<path class="hl" d="M78 242H522V260H506V440H494V260H78Z"/>', 500, 300)}
{part("fascia", p["fascia"], '<rect class="hl" x="90" y="250" width="396" height="13"/>', 160, 256)}
{part("flat", p["flat"], '<path class="hl" d="M484 300H678V337H484Z"/>', 640, 320)}
</svg>'''


def diagram_section():
    lis = "".join('<li><a href="/%s/" data-k="%s"><i>0%d</i><span><b>%s</b><small>%s</small></span></a></li>' % (sl, k, i + 1, e(lab), e(svc))
                  for i, (k, sl, lab, svc) in enumerate(PARTS))
    return f'''<section class="dark ink"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Point at the problem</span><h2>Where is your roof <span class="g">letting you down?</span></h2></div><p>Not sure what it is called? Tap the part of the roof that is giving trouble and we will take you to the right fix.</p></div>
<div class="diagram"><div class="rv">{roof_svg()}</div><ul class="parts rv">{lis}</ul></div>
</div></section>'''


def svc_cards(skip=None, limit=None, place=None, county=None):
    out = ""
    items = [s for s in SERVICES if s["slug"] != skip][:limit]
    for i, s in enumerate(items):
        wide = " wide" if i in (0, 1) and len(items) > 6 else ""
        name = s["name"] + (" in " + place if place else "")
        href = "/%s/%s/" % (s["slug"], county) if county else "/%s/" % s["slug"]
        out += f'<a class="svc{wide} rv" href="{href}">{img(s["hero"], "(max-width:680px) 100vw, (max-width:1040px) 50vw, 33vw")}<span class="go" aria-hidden="true">→</span><div><span class="n">0{i+1}</span><h3>{e(name)}</h3><p>{e(s["blurb"])}</p></div></a>' if i < 9 else \
               f'<a class="svc{wide} rv" href="{href}">{img(s["hero"], "(max-width:680px) 100vw, (max-width:1040px) 50vw, 33vw")}<span class="go" aria-hidden="true">→</span><div><span class="n">{i+1}</span><h3>{e(name)}</h3><p>{e(s["blurb"])}</p></div></a>'
    return '<div class="svc-grid">%s</div>' % out


def fill(pids, n, cats=("newroof", "slate", "tile", "repair", "flat", "chimney"), seed=""):
    """Keep the wanted photos that are not already on the page, topped up to n."""
    out = [p for p in dict.fromkeys(pids) if p not in USED and p in IMG][:n]
    if len(out) < n:
        out += by_cat(list(cats), n - len(out), seed, exclude=tuple(out))
    return out


def mason(pids, lb=True):
    out = ""
    pids = [p for p in pids if p not in USED]
    for p in pids:
        m = IMG[p]
        out += '<a href="%s" data-lb data-c="%s" data-cap="%s">%s<span>%s</span></a>' % (
            big(p), " ".join(m["cats"]), e(m["cap"]), img(p, "(max-width:680px) 50vw, 25vw"), e(m["cap"]))
    return '<div class="mason">%s</div>' % out


def reviews_section():
    return f'''<section><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Reviews</span><h2>Do not take <span class="g">our word</span> for it</h2></div><p>We would rather you read what customers wrote themselves, on a page we do not control. Our Google reviews are public.</p></div>
<div class="rev rv">
<a href="{BIZ["google_ie"]}" target="_blank" rel="noopener"><span class="gg">{ICON["google"]}</span><span><span class="stars" aria-label="5 stars">★★★★★</span><b>Read our Google reviews</b><small>Real reviews from real customers →</small></span></a>
</div></div></section>'''


STANDARD = [
 ("We find the cause first", "Every job starts with a proper look at the roof and photos of what is actually wrong."),
 ("Fixed price in writing", "You know the cost before we start. It does not change unless you ask for more work."),
 ("Photos before, during and after", "You should not have to climb a ladder to see what you paid for."),
 ("Proper materials", "Copper and stainless fixings, real lead, breathable membrane, treated timber."),
 ("Never left open", "A roof we are working on is weathertight every evening before we leave."),
 ("Tidy site", "Scaffold boarded, gutters cleared, skip away and the garden as we found it."),
]


def std_list():
    return '<ul class="std">%s</ul>' % "".join("<li><b>%s</b><span>%s</span></li>" % (a, b) for a, b in STANDARD)


def county_cards():
    out = ""
    for c in COUNTIES:
        names = ", ".join(re.sub(r"\s*\(.*?\)", "", t) for t, _ in c["towns"][:5])
        out += '<a class="county rv" href="/roofers/%s/"><b>%s</b><small>%d towns covered</small><p>%s and more</p></a>' % (c["slug"], c["name"], len(c["towns"]), e(names))
    out += '<a class="county rv" href="#quote" style="background:var(--ink);color:#fff;border-color:transparent"><b class="g">Not listed?</b><small style="color:#b9bec7">Ask us anyway</small><p style="color:#b9bec7">If you are near any of these counties, ring us. We probably cover you.</p></a>'
    return '<div class="counties">%s</div>' % out


# ---------------------------------------------------------------- pages
def build_home():
    fresh()
    total = sum(len(c["towns"]) for c in COUNTIES)
    words = ["Roof repairs", "New roofs", "Natural slate", "Flat roofs", "Chimneys", "Leadwork", "Guttering", "Fascia &amp; soffit", "Roof windows", "Storm damage"]
    mq = "".join("<span>%s</span>" % w for w in words)
    body = hero(None, "Roofers · Dublin &amp; 18 Counties", 'Dublin roofers <span class="g">raising the standard</span>',
                "Roof repairs, new roofs, slate and tile, flat roofs, chimneys and leadwork. Clayton Conroy Roofing &amp; Guttering finds the real cause, gives you a fixed price in writing and sends you photos of the finished job.",
                50)
    body += f'<div class="marq" aria-hidden="true"><div>{mq}{mq}</div></div>'
    body += diagram_section()
    body += f'''<section><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">What we do</span><h2>Every part of the roof, <span class="g">one crew</span></h2></div><p>From a single slipped slate to a full strip and re-roof. Domestic and commercial, period houses and new builds, across Dublin and 17 more counties.</p></div>
{svc_cards()}
</div></section>'''
    body += f'''<section class="paper2"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Every stage, photographed</span><h2>What "done properly" <span class="g">looks like</span></h2></div><p>Most of a roof's quality is hidden once the slates go on. That is why we photograph every stage and send you the pictures.</p></div>
<div class="stages">
<div class="stage rv"><figure>{img(60, "(max-width:680px) 100vw, 33vw")}</figure><h3>Stripped back</h3><p>Old slates and battens off, so we can see every rafter. Anything soft or split is cut out and replaced before we go any further.</p></div>
<div class="stage rv"><figure>{img(52, "(max-width:680px) 100vw, 33vw")}</figure><h3>Membrane, battens, lead</h3><p>Breathable membrane, treated battens set to the right gauge and lead dressed into valleys and abutments. The part you never see again.</p></div>
<div class="stage rv"><figure>{img(54, "(max-width:680px) 100vw, 33vw")}</figure><h3>Finished and sealed</h3><p>Slates or tiles laid to clean lines, ridges and hips fixed mechanically, gutters cleared and the site left tidy.</p></div>
</div></div></div></section>'''
    body += f'''<section class="dark"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Why Clayton Conroy</span><h2>A standard you can <span class="g">see from the street</span></h2></div><p>"Raising the standard" is on the side of the van, so we had better mean it. This is what it means in practice.</p></div>
<div class="why rv">
<div><b class="g">18</b><h3>Counties</h3><p>All of Dublin plus Leinster, the midlands, Cavan, Monaghan and the West out to Galway, Mayo and Sligo.</p></div>
<div><b class="g">{total}</b><h3>Towns covered</h3><p>From Dublin 1 to Roscommon Town. If you are on the list, we come to you.</p></div>
<div><b class="g">7</b><h3>Days a week</h3><p>Open every day, with emergency callouts around the clock.</p></div>
<div><b class="g">1</b><h3>Standard</h3><p>The same care on a single slate as on a whole roof.</p></div>
</div>
<div style="margin-top:50px" class="rv">{std_list()}</div>
</div></section>'''
    body += f'''<section><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Our work</span><h2>Real roofs. <span class="g">Our photos.</span></h2></div></div>
<div class="rv">{mason(fill([57, 5, 1, 21, 24, 16, 7, 44, 36, 54, 42, 50, 15, 27, 30, 40], 12, seed="home"))}</div>
<p style="margin-top:26px"><a class="btn btn-line on-light" href="/our-work/">See all our work</a></p>
</div></section>'''
    body += f'''<section class="paper2"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Areas we cover</span><h2>Based in Dublin. <span class="g">On roofs across 18 counties.</span></h2></div><p>Pick your county to see every town we cover and what we most often fix there.</p></div>
{county_cards()}
</div></section>'''
    body += reviews_section()
    body += f'''<section class="paper2"><div class="wrap two"><div class="rv"><span class="eyebrow">Questions</span><h2>Straight answers</h2><p class="lead">If yours is not here, ring us. You will get a person who works on roofs.</p></div><div class="rv">{faq_html(HOME_FAQS)}</div></div></section>'''
    body += quote_section()
    page("/", "Roofers Dublin | Roof Repairs, New Roofs & Guttering | Clayton Conroy",
         "Clayton Conroy Roofing & Guttering. Dublin roofers for roof repairs, new roofs, slate, flat roofs, chimneys, guttering and fascia across Dublin and 17 more counties. Free written quotes, 24/7 callouts.",
         body, [faq_ld(HOME_FAQS)], cur="/", prio=1.0)


STRICT = {"guttering", "fascia-soffits"}   # only ever show matching photos


def build_services():
    for s in SERVICES:
        url = "/%s/" % s["slug"]
        trail = [("Home", "/"), (s["name"], url)]
        body = hero(trail, s["kw"] + " · Dublin &amp; 18 Counties", e(s["h1"]), e(s["intro"][0]), s["hero"],
                    form_h="Free quote for " + e(s["kw"].lower()), svc=s["name"])
        pics = by_cat(s["cats"], 5 if s["slug"] in STRICT else 8, s["slug"])
        if len(pics) < 8 and s["slug"] not in STRICT:
            pics += by_cat(["newroof", "repair", "slate"], 8 - len(pics), s["slug"], exclude=tuple(pics))
        body += f'''<section><div class="wrap two">
<div class="prose rv"><span class="eyebrow">{e(s["name"])}</span><h2>What is going on up there</h2><p>{e(s["intro"][1])}</p>
<p>We carry out {e(s["kw"].lower())} for homeowners, landlords and businesses across Dublin, Leinster, the midlands, Cavan, Monaghan, Galway, Mayo, Sligo, Leitrim and Roscommon. Every job gets the same routine: a proper inspection, a fixed written price and photos of the finished work.</p>
<p><a class="btn btn-fire" href="#quote">Book a free inspection</a></p></div>
<div class="rv"><h3 style="text-transform:uppercase;margin-bottom:16px">Signs you need us</h3><ul class="signs">{"".join("<li>%s</li>" % e(x) for x in s["signs"])}</ul></div>
</div></section>'''
        body += f'''<section class="dark"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">How we do it</span><h2>Four steps, <span class="g">no shortcuts</span></h2></div></div>
<ol class="steps rv">{"".join("<li><h3>%s</h3><p>%s</p></li>" % (e(a), e(b)) for a, b in s["steps"])}</ol>
</div></section>'''
        body += f'''<section><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">The detail</span><h2>{e(s["name"])}, <span class="g">explained</span></h2></div></div>
<div class="cols3 rv">{"".join('<div class="box"><h3>%s</h3><p>%s</p></div>' % (e(a), e(b)) for a, b in s["body"])}</div>
</div></section>'''
        body += f'''<section class="paper2"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Recent work</span><h2>{e(s["kw"])} <span class="g">we have done</span></h2></div><p>Our own photos from our own jobs.</p></div>
<div class="rv">{mason(pics)}</div></div></section>'''
        body += band()
        body += f'''<section><div class="wrap two"><div class="rv"><span class="eyebrow">Questions</span><h2>{e(s["kw"])} FAQ</h2></div><div class="rv">{faq_html(s["faqs"])}</div></div></section>'''
        towns = "".join('<li><a href="/%s/%s/">%s %s</a></li>' % (s["slug"], c["slug"], e(s["kw"]), c["name"]) for c in COUNTIES)
        others = "".join('<li><a href="/%s/">%s</a></li>' % (o["slug"], e(o["name"])) for o in SERVICES if o["slug"] != s["slug"])
        body += f'''<section class="paper2"><div class="wrap two">
<div class="rv"><span class="eyebrow">Where</span><h2>{e(s["kw"])} near you</h2><ul class="towns">{towns}</ul></div>
<div class="rv"><span class="eyebrow">Also</span><h2>Other services</h2><ul class="towns">{others}</ul></div>
</div></section>'''
        body += quote_section("Need %s?" % e(s["kw"].lower()), svc=s["name"])
        ld = [crumbs_ld(trail), faq_ld(s["faqs"]),
              {"@type": "Service", "name": s["name"], "serviceType": s["kw"], "url": BASE + url, "description": s["desc"],
               "provider": {"@id": BASE + "/#business"}, "areaServed": [{"@type": "AdministrativeArea", "name": "County " + c["name"]} for c in COUNTIES]}]
        page(url, s["title"], s["desc"], body, ld, prio=0.9, og=big(s["hero"]))


TAG_CATS = {"c": ["lead", "ridge"], "v": ["slate", "chimney"], "p": ["tile", "repair"], "m": ["newroof", "ridge"],
            "r": ["newroof", "farm", "fascia"], "u": ["ridge", "slate"], "w": ["gutter", "fascia", "flat"]}
INTROS = [
 "Need a roofer in {t}? Clayton Conroy Roofing &amp; Guttering repairs, replaces and maintains roofs in {t} and across Co. {c}. One call gets you a proper look at the roof, photos of what we find and a fixed price in writing.",
 "Clayton Conroy Roofing &amp; Guttering looks after roofs in {t}, Co. {c}. Leaks, slipped slates, tired flat roofs, chimneys, gutters and full re-roofs. We tell you what is wrong, show you the photos and put the price on paper before anything starts.",
 "If your roof in {t} is leaking, losing slates or just overdue a check, we can help. We cover {t} and the rest of Co. {c} for repairs, re-roofing, flat roofs, guttering and roofline work, with free written quotes.",
 "Roof trouble in {t}? We work across Co. {c} every week. You get an honest inspection, a clear written quote and photos of the finished work, whether it is one slate or the whole roof.",
]


LOCAL_LINES = [
 "We cover {t} and the rest of {c} for {k}, with a fixed written price before any work starts.",
 "Ask about {k} in {t} and we will arrange a time to inspect, photograph and price the job.",
 "Homeowners in {t} get the same routine as every customer: an inspection, photos and a written quote.",
 "Every {k} job in {t} is photographed before, during and after, so you can see exactly what was done.",
 "For {k} around {t}, call or WhatsApp us a photo and we will tell you honestly what it needs.",
 "Landlords and businesses in {t} use us for {k} too, with the same written quote and tidy finish.",
 "Not sure if you need {k}? We will look at the roof in {t} and tell you straight, with no charge for the quote.",
 "Our crews are in {c} every week, so {k} in {t} is never an out-of-the-way job for us.",
 "The price for {k} in {t} is agreed in writing first, and it only changes if you ask for extra work.",
 "We leave every {t} site tidy after {k}: debris bagged, gutters cleared and the garden as we found it.",
 "From terraces to detached houses, we handle {k} on every kind of property in {t}.",
]


def town_name(raw):
    return re.sub(r"\s*\(.*?\)", "", raw)


def build_areas():
    # hub
    trail = [("Home", "/"), ("Areas we cover", "/roofers/")]
    blocks = ""
    for c in COUNTIES:
        lis = "".join('<li><a href="/roofers/%s/%s/">%s</a></li>' % (c["slug"], slug(t), e(town_name(t))) for t, _ in c["towns"])
        blocks += f'<div class="rv" style="margin-bottom:46px"><h2 style="font-size:1.7rem"><a href="/roofers/{c["slug"]}/" style="text-decoration:none">Roofers in Co. {c["name"]} <span class="g">→</span></a></h2><ul class="towns">{lis}</ul></div>'
    total = sum(len(c["towns"]) for c in COUNTIES)
    body = hero(trail, "Areas we cover", 'Roofers across <span class="g">18 counties</span>',
                f"We are based in Dublin and work across {len(COUNTIES)} counties and {total} towns. Find yours below for local roofing information and a free quote.", 8)
    body += f'<section><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">By county</span><h2>Choose your <span class="g">county</span></h2></div></div>{county_cards()}</div></section>'
    body += f'<section class="paper2"><div class="wrap">{blocks}</div></section>'
    body += quote_section()
    page("/roofers/", "Areas We Cover | Roofers in Dublin & 18 Counties | Clayton Conroy",
         f"Clayton Conroy Roofing & Guttering covers {total} towns across Dublin, Wicklow, Kildare, Meath, Louth, Westmeath, Laois, Offaly, Longford, Cavan and Roscommon.",
         body, [crumbs_ld(trail)], cur="/roofers/", prio=0.8)

    for c in COUNTIES:
        cn, cs = c["name"], c["slug"]
        curl = "/roofers/%s/" % cs
        ctrail = [("Home", "/"), ("Areas", "/roofers/"), ("Co. " + cn, curl)]
        lis = "".join('<li><a href="%s%s/">Roofers %s</a></li>' % (curl, slug(t), e(town_name(t))) for t, _ in c["towns"])
        faqs = [(q.format(t="Co. " + cn, c=cn), a.format(t="Co. " + cn, c=cn).replace("Co. Co.", "Co.").replace("part of our regular Co. %s area" % cn, "part of our regular service area")) for q, a in TOWN_FAQS[:5]]
        body = hero(ctrail, "Roofers · Co. " + cn, f'Roofers in <span class="g">Co. {cn}</span>', e(c["intro"]), c["photo"],
                    form_h=f"Free roofing quote in Co. {cn}", place="Co. " + cn)
        body += f'''<section><div class="wrap two">
<div class="prose rv"><span class="eyebrow">Roofing in {cn}</span><h2>What {cn} roofs need</h2><p class="note">{e(c["note"])}</p>
<p>Clayton Conroy Roofing &amp; Guttering carries out roof repairs, full re-roofs, slate and tile work, flat roofing, chimney repairs, leadwork, guttering, fascia and soffit, roof windows and attic insulation throughout Co. {cn}.</p>
<p>Every job starts with an inspection and photos, and every quote is fixed and in writing.</p>
<p><a class="btn btn-fire" href="#quote">Get a free quote in {cn}</a></p></div>
<div class="rv"><h3 style="text-transform:uppercase;margin-bottom:16px">Towns we cover in Co. {cn}</h3><ul class="towns">{lis}</ul></div>
</div></section>'''
        body += f'<section class="paper2"><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Services</span><h2>Roofing services in <span class="g">Co. {cn}</span></h2></div></div>{svc_cards(county=cs)}</div></section>'
        body += f'<section><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Our work</span><h2>Jobs like <span class="g">yours</span></h2></div></div><div class="rv">{mason(by_cat(["newroof", "slate", "repair", "flat", "chimney", "tile"], 8, cs))}</div></div></section>'
        body += band(f"Need a roofer in Co. {cn}?")
        body += f'<section><div class="wrap two"><div class="rv"><span class="eyebrow">Questions</span><h2>Roofing in {cn}: FAQ</h2></div><div class="rv">{faq_html(faqs)}</div></div></section>'
        others = "".join('<li><a href="/roofers/%s/">Roofers %s</a></li>' % (o["slug"], o["name"]) for o in COUNTIES if o is not c)
        body += f'<section class="paper2"><div class="wrap rv"><span class="eyebrow">Other counties</span><ul class="towns">{others}</ul></div></section>'
        body += quote_section(f"Free roofing quote in Co. {cn}", place="Co. " + cn)
        page(curl, f"Roofers {cn} | Roof Repairs & New Roofs in Co. {cn}",
             f"Roofers in Co. {cn}. Roof repairs, re-roofing, slate, flat roofs, chimneys, guttering and fascia across {', '.join(town_name(t) for t, _ in c['towns'][:3])} and more. Free written quotes.",
             body, [crumbs_ld(ctrail), faq_ld(faqs)], prio=0.8, og=big(c["photo"]))

        towns = c["towns"]
        for i, (raw, tags) in enumerate(towns):
            t = town_name(raw)
            ts = slug(raw)
            url = "%s%s/" % (curl, ts)
            trail = ctrail + [(t, url)]
            seed = cs + ts
            is_pc = raw in POSTCODES
            where = t if (is_pc or t.startswith("Dublin")) else "%s, Co. %s" % (t, cn)
            intro = INTROS[h(seed, len(INTROS))].format(t=t, c=cn)
            paras = []
            if is_pc:
                paras.append(f"{t} takes in {POSTCODES[raw]}. We are in and out of the district all the time, so getting someone to you for a look is rarely a long wait.")
            if "side)" in raw or "area)" in raw:
                paras.append(f"We cover the {raw[raw.index('(')+1:-1].replace(' area', '')} side of {t} as part of our Co. {cn} runs, along with the rest of the town.")
            for j, tg in enumerate(tags[:3]):
                v = TAG_TEXT[tg]
                paras.append(v[h(seed + tg, len(v))].format(t=t))
            cats = []
            for tg in tags:
                cats += TAG_CATS[tg]
            fresh()
            hp = by_cat(cats, 1, seed)[0]
            fq = [TOWN_FAQS[0]] + sorted(TOWN_FAQS[1:], key=lambda x: h(seed + x[0]))[:3]
            faqs = [(q.format(t=t, c=cn), a.format(t=t, c=cn)) for q, a in fq]
            order = sorted(SERVICES, key=lambda s: h(seed + s["slug"]))
            forms = ["{s} in {t}", "{t} {sl}", "{s}, {t}"]
            links = ""
            for k, s in enumerate(SERVICES):
                dest = "/roof-repairs/%s/%s/" % (cs, ts) if s["slug"] == "roof-repairs" else "/%s/%s/" % (s["slug"], cs)
                links += '<li><a href="%s">%s</a></li>' % (dest, e(forms[(k + h(seed, 3)) % 3].format(s=s["kw"], sl=s["kw"].lower(), t=t)))
            near = [towns[(i + d) % len(towns)] for d in (-3, -2, -1, 1, 2, 3, 4, 5)]
            seen, nl = set(), ""
            for nr, _ in near:
                if nr == raw or nr in seen:
                    continue
                seen.add(nr)
                nl += '<li><a href="%s%s/">Roofers %s</a></li>' % (curl, slug(nr), e(town_name(nr)))
            nl += '<li><a href="%s">All of Co. %s</a></li>' % (curl, cn)
            body = hero(trail, "Roofers · " + e(where), f'Roofers in <span class="g">{e(t)}</span>', intro, hp,
                        chips=["Google Verified", "Fully insured", "10-year guarantee", "Free written quotes", "24/7 callouts in " + e(t)],
                        form_h="Free roofing quote in " + e(t), place=where)
            body += f'''<section><div class="wrap two">
<div class="prose rv"><span class="eyebrow">Roofing in {e(t)}</span><h2>What we see on {e(t)} roofs</h2>{"".join("<p>%s</p>" % e(x) for x in paras)}
<p class="note">{e(c["note"])}</p></div>
<div class="rv"><h3 style="text-transform:uppercase;margin-bottom:16px">What we do in {e(t)}</h3><ul class="linklist">{links}</ul>
<p style="margin-top:22px"><a class="btn btn-fire" href="#quote">Free quote in {e(t)}</a></p></div>
</div></section>'''
            cname = "Dublin" if cn == "Dublin" else "Co. " + cn
            tsv = ""
            off = h(seed + "ll", len(LOCAL_LINES))
            for k2, s2 in enumerate(order):
                kl = s2["kw"].lower()
                line = LOCAL_LINES[(off + k2) % len(LOCAL_LINES)].format(t=t, c=cname, k=kl)
                tsv += f'<div class="tsvc"><h3><a href="{"/roof-repairs/%s/%s/" % (cs, ts) if s2["slug"] == "roof-repairs" else "/%s/%s/" % (s2["slug"], cs)}">{e(s2["kw"])} in {e(t)}</a></h3><p>{e(s2["blurb"])} {e(line)}</p></div>'
            body += f'''<section class="paper2"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">Services in {e(t)}</span><h2>Roofing services <span class="g">in {e(t)}</span></h2></div><p>Everything from a single slipped slate to a full new roof, for houses, landlords and businesses in {e(where)}.</p></div>
<div class="tsvcs rv">{tsv}</div></div></section>'''
            body += f'''<section class="dark"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">How it works</span><h2>From first call to <span class="g">finished roof</span></h2></div></div>
<ol class="steps rv"><li><h3>You call</h3><p>Tell us what you can see. Send a photo on WhatsApp if you can.</p></li><li><h3>We inspect</h3><p>We come to {e(t)}, get up on the roof and photograph what is wrong.</p></li><li><h3>Fixed quote</h3><p>A written price with what is included. No pressure and no charge.</p></li><li><h3>Done properly</h3><p>Work carried out to spec, site left tidy, photos of the finished job sent to you.</p></li></ol>
</div></section>'''
            body += f'<section><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Our work</span><h2>The kind of work we do <span class="g">around {e(t)}</span></h2></div><p>Photos from our own jobs. Ask us for examples closest to your type of roof.</p></div><div class="strip4 rv">{"".join(img(p, "(max-width:680px) 50vw, 25vw") for p in by_cat(cats + ["newroof", "tile", "slate"], 4, seed + "g"))}</div></div></section>'
            body += f'<section class="paper2"><div class="wrap two"><div class="rv"><span class="eyebrow">Questions</span><h2>Roofers {e(t)}: FAQ</h2><p class="lead">The Standard: {STANDARD[h(seed, 6)][1]}</p></div><div class="rv">{faq_html(faqs)}</div></div></section>'
            body += f'<section><div class="wrap rv"><span class="eyebrow">Nearby</span><h2 style="font-size:1.7rem">Also covering</h2><ul class="towns">{nl}</ul></div></section>'
            body += quote_section(f"Free roofing quote in {e(t)}", place=where)
            title = f"Roofers {t} | Roof Repairs {t}" + ("" if (is_pc or t.startswith("Dublin")) else ", Co. " + cn)
            dupname = sum(town_name(x) == t for o in COUNTIES for x, _ in o["towns"]) > 1
            if len(title) > 62:
                title = f"Roofers {t}, Co. {cn} | Roof Repairs" if dupname else f"Roofers {t} | Roof Repairs {t}"
            if len(title) > 62:
                title = f"Roofers {t}, Co. {cn} | Roof Repairs"
            if len(title) <= 46:
                title += " | Clayton Conroy"
            desc = f"Roofers in {where}: roof repairs, new roofs, flat roofs, chimneys, guttering and fascia. Fixed written quotes and photos of every job. Open 24/7."
            if len(desc) > 160:
                desc = desc.replace(" Open 24/7.", "")
            ld = [crumbs_ld(trail), faq_ld(faqs),
                  {"@type": "Service", "name": "Roofers in " + t, "serviceType": "Roofing", "url": BASE + url, "provider": {"@id": BASE + "/#business"},
                   "areaServed": {"@type": "Place", "name": where + ", Ireland"},
                   "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Roofing services in " + t, "itemListElement": [
                       {"@type": "Offer", "itemOffered": {"@type": "Service", "name": x["kw"] + " in " + t, "url": BASE + "/" + x["slug"] + "/"}} for x in SERVICES]}}]
            page(url, title, desc, body, ld, prio=0.6, og=big(hp))


# ---------------------------------------------------------------- service x area landing pages
REPAIR_INTROS = [
 "Roof leaking in {t}? Clayton Conroy Roofing &amp; Guttering repairs roofs across {t} and {c}. We find where the water is really getting in, give you a fixed written price and send you photos of the finished repair.",
 "Fast, proper roof repairs in {t}. Slipped slates, cracked tiles, loose ridges, leaking valleys and chimney flashings, fixed by roofers who work in {c} every week. Free written quotes, 24/7 callouts.",
 "Need a roof repair in {t}? Call us, send a photo on WhatsApp, and we will come out, get up on the roof and tell you straight what it needs. Fixed prices in writing, photos of every job.",
 "From one broken slate to a storm-damaged roof, we carry out roof repairs all over {t}. Emergency callouts 24/7, free written quotes and a tidy site when we leave.",
]
REPAIR_TYPES = [
 ("Leak detection", "We trace the leak back to its source on your {t} roof, not just the stain on the ceiling."),
 ("Slipped &amp; broken slates", "Slates refixed with copper nails or hooks and matched to the rest of the roof."),
 ("Cracked &amp; missing tiles", "Concrete and clay tiles replaced in a matching profile and colour."),
 ("Ridge &amp; hip repairs", "Loose ridge tiles re-bedded, or upgraded to a screwed-down dry ridge that stays put in a storm."),
 ("Valley repairs", "Blocked or split valleys cleared, relined and re-dressed so water runs into the gutter."),
 ("Chimney &amp; flashing leaks", "Lead flashings re-dressed or replaced, and chimney caps and pointing made good."),
 ("Flat roof leaks", "Blisters, splits and failed joints on felt and fibreglass flat roofs repaired or overlaid."),
 ("Storm damage", "Emergency make-safe in {t}, then a full repair with dated photos for your insurer."),
 ("Gutter &amp; roofline leaks", "Leaking joints, sagging runs and rotten fascia boards fixed at the same visit."),
]
REPAIR_FAQS = [
 ("How quickly can you repair a roof in {t}?", "For active leaks in {t} we aim to come out the same day and make the roof watertight. Planned repairs are usually booked within the week."),
 ("How much does a roof repair in {t} cost?", "It depends on what has failed and how easy the roof is to reach, so we do not guess over the phone. We inspect the roof in {t} and give you a fixed written price, free of charge."),
 ("Do you repair all types of roof in {t}?", "Yes. Natural and fibre-cement slate, concrete and clay tile, flat roofs, chimneys, leadwork, valleys, ridges and guttering."),
 ("Can you match my existing slates or tiles?", "We carry common slate sizes and tile profiles and match size, profile and colour as closely as the weathering allows."),
 ("Is it a repair or do I need a new roof?", "If the damage is in one area and the rest of the roof is sound, a repair is the right call and we will say so. We show you photos either way."),
]


def build_local_services():
    for s in SERVICES:
        kw, kl, ss = " ".join(w if w in ("and", "of") else w[:1].upper() + w[1:] for w in s["kw"].split()), s["kw"].lower(), s["slug"]
        for c in COUNTIES:
            cn, cs = c["name"], c["slug"]
            place = "Dublin" if cn == "Dublin" else "Co. " + cn
            url = "/%s/%s/" % (ss, cs)
            trail = [("Home", "/"), (s["name"], "/%s/" % ss), (place, url)]
            seed = ss + cs
            tdest = (lambda t: "/roof-repairs/%s/%s/" % (cs, slug(t))) if ss == "roof-repairs" else (lambda t: "/roofers/%s/%s/" % (cs, slug(t)))
            tl = "".join('<li><a href="%s">%s %s</a></li>' % (tdest(t), e(kw), e(town_name(t))) for t, _ in c["towns"])
            lead = f"{e(s['blurb'])} Clayton Conroy Roofing &amp; Guttering carries out {e(kl)} right across {place}, with free written quotes and photos of every job."
            fresh()
            body = hero(trail, f"{e(kw)} · {place}", f'{e(kw)} <span class="g">{cn}</span>', lead, s["hero"] if (h(seed, 2) or ss in STRICT) else by_cat(s["cats"], 1, seed)[0],
                        form_h=f"Free quote for {e(kl)} in {cn}", place=place, svc=s["name"])
            body += f'''<section><div class="wrap two">
<div class="prose rv"><span class="eyebrow">{e(kw)} in {cn}</span><h2>{e(kw)} across {place}</h2><p>{e(s["intro"][0])}</p><p>{e(s["intro"][1])}</p>
<p class="note">{e(c["note"])}</p>
<p><a class="btn btn-fire" href="#quote">Get a free quote in {cn}</a></p></div>
<div class="rv"><h3 style="text-transform:uppercase;margin-bottom:16px">{e(kw)}: towns we cover in {place}</h3><ul class="towns">{tl}</ul></div>
</div></section>'''
            body += f'''<section class="paper2"><div class="wrap two"><div class="rv"><span class="eyebrow">Signs</span><h2>When to call us in {cn}</h2><p class="lead">If you notice any of these on a house in {place}, get it looked at before the next spell of bad weather.</p></div>
<div class="rv"><ul class="signs">{"".join("<li>%s</li>" % e(x) for x in s["signs"])}</ul></div></div></section>'''
            body += f'''<section class="dark"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">How we do it</span><h2>{e(kw)} in {cn}, <span class="g">step by step</span></h2></div></div>
<ol class="steps rv">{"".join("<li><h3>%s</h3><p>%s</p></li>" % (e(a), e(b)) for a, b in s["steps"])}</ol>
</div></section>'''
            body += f'''<section><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">The detail</span><h2>What you get <span class="g">in {cn}</span></h2></div></div>
<div class="cols3 rv">{"".join('<div class="box"><h3>%s</h3><p>%s</p></div>' % (e(a), e(b)) for a, b in s["body"])}</div>
</div></section>'''
            body += f'''<section class="paper2"><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Recent work</span><h2>{e(kw)} <span class="g">we have done</span></h2></div></div>
<div class="rv">{mason(fill([], 5 if ss in STRICT else 8, cats=tuple(s["cats"]) + (() if ss in STRICT else ("newroof", "repair", "slate")), seed=seed))}</div></div></section>'''
            faqs = [(q, a) for q, a in s["faqs"]] + [("Do you cover all of %s?" % place, "Yes. We work across %s, including %s and the surrounding areas. If you are unsure, call us and ask." % (place, ", ".join(town_name(t) for t, _ in c["towns"][:4])))]
            body += band(f"Need {e(kl)} in {cn}?")
            body += f'<section><div class="wrap two"><div class="rv"><span class="eyebrow">Questions</span><h2>{e(kw)} {cn}: FAQ</h2></div><div class="rv">{faq_html(faqs)}</div></div></section>'
            osv = "".join('<li><a href="/%s/%s/">%s %s</a></li>' % (o["slug"], cs, e(o["kw"]), cn) for o in SERVICES if o is not s)
            oco = "".join('<li><a href="/%s/%s/">%s %s</a></li>' % (ss, o["slug"], e(kw), o["name"]) for o in COUNTIES if o is not c)
            body += f'''<section class="paper2"><div class="wrap two">
<div class="rv"><span class="eyebrow">Also in {cn}</span><h2>Other services</h2><ul class="towns">{osv}<li><a href="/roofers/{cs}/">Roofers {cn}</a></li></ul></div>
<div class="rv"><span class="eyebrow">Other counties</span><h2>{e(kw)} elsewhere</h2><ul class="towns">{oco}</ul></div>
</div></section>'''
            body += quote_section(f"Free quote for {e(kl)} in {cn}", place=place, svc=s["name"])
            title = f"{kw} {cn} | Free Quotes, Open 7 Days"
            if len(title) > 62:
                title = f"{kw} {cn} | Free Written Quotes"
            if len(title) > 62:
                title = f"{kw} {cn} | Clayton Conroy"
            desc = f"{kw} in {place} by Clayton Conroy Roofing & Guttering. {s['blurb']} Free written quotes, 24/7 callouts."
            if len(desc) > 165:
                desc = f"{kw} across {place}: {', '.join(town_name(t) for t, _ in c['towns'][:3])} and more. Fixed written quotes, photos of every job, 24/7 callouts."
            ld = [crumbs_ld(trail), faq_ld(faqs),
                  {"@type": "Service", "name": f"{kw} {cn}", "serviceType": kw, "url": BASE + url, "provider": {"@id": BASE + "/#business"},
                   "areaServed": {"@type": "AdministrativeArea", "name": "County " + cn + ", Ireland"}}]
            page(url, title, desc, body, ld, prio=0.7, og=big(s["hero"]))

    # roof repairs in every town
    s = SERVICES[0]
    for c in COUNTIES:
        cn, cs = c["name"], c["slug"]
        towns = c["towns"]
        for i, (raw, tags) in enumerate(towns):
            t = town_name(raw)
            ts = slug(raw)
            is_pc = raw in POSTCODES
            where = t if (is_pc or t.startswith("Dublin")) else "%s, Co. %s" % (t, cn)
            cname = "Dublin" if cn == "Dublin" else "Co. " + cn
            url = "/roof-repairs/%s/%s/" % (cs, ts)
            trail = [("Home", "/"), ("Roof Repairs", "/roof-repairs/"), (cname, "/roof-repairs/%s/" % cs), (t, url)]
            seed = "rr" + cs + ts
            fresh()
            cats = ["repair", "ridge", "lead"]
            for tg in tags:
                cats += TAG_CATS[tg]
            hp = by_cat(["repair", "ridge"], 1, seed)[0]
            body = hero(trail, "Roof repairs · " + e(where), f'Roof repairs <span class="g">{e(t)}</span>', REPAIR_INTROS[h(seed, 4)].format(t=e(t), c=cname), hp,
                        chips=["Google Verified", "Fully insured", "10-year guarantee", "Same-day leak callouts", "Free written quotes"],
                        form_h="Free roof repair quote in " + e(t), place=where, svc=s["name"])
            paras = []
            if is_pc:
                paras.append(f"{t} takes in {POSTCODES[raw]}, and we repair roofs right across the district.")
            for tg in tags[:3]:
                v = TAG_TEXT[tg]
                paras.append(v[(h(seed + tg, len(v)) + 1) % len(v)].format(t=t))
            types = sorted(REPAIR_TYPES, key=lambda x: h(seed + x[0]))
            cards = "".join(f'<div class="tsvc"><h3>{a} in {e(t)}</h3><p>{b.format(t=e(t))}</p></div>' for a, b in types)
            body += f'''<section><div class="wrap two">
<div class="prose rv"><span class="eyebrow">Roof repairs in {e(t)}</span><h2>Why roofs in {e(t)} start to leak</h2>{"".join("<p>%s</p>" % e(x) for x in paras)}
<p>{e(s["intro"][0])}</p><p class="note">{e(c["note"])}</p></div>
<div class="rv"><h3 style="text-transform:uppercase;margin-bottom:16px">Signs you need a roof repair</h3><ul class="signs">{"".join("<li>%s</li>" % e(x) for x in s["signs"])}</ul>
<p style="margin-top:22px"><a class="btn btn-fire" href="#quote">Book a free inspection in {e(t)}</a></p></div>
</div></section>'''
            body += f'''<section class="paper2"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">What we fix</span><h2>Roof repairs we carry out <span class="g">in {e(t)}</span></h2></div><p>Every repair in {e(where)} comes with a fixed written price and photos of the finished work.</p></div>
<div class="tsvcs rv">{cards}</div></div></section>'''
            body += f'''<section class="dark"><div class="wrap">
<div class="sec-head rv"><div><span class="eyebrow">How it works</span><h2>Your roof repair in {e(t)}, <span class="g">start to finish</span></h2></div></div>
<ol class="steps rv">{"".join("<li><h3>%s</h3><p>%s</p></li>" % (e(a), e(b)) for a, b in s["steps"])}</ol>
</div></section>'''
            body += f'<section><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Our work</span><h2>Recent roof repairs</h2></div></div><div class="strip4 rv">{"".join(img(p, "(max-width:680px) 50vw, 25vw") for p in by_cat(cats + ["tile", "slate"], 4, seed + "g"))}</div></div></section>'
            fq = sorted(REPAIR_FAQS, key=lambda x: h(seed + x[0]))[:4]
            faqs = [(q.format(t=t), a.format(t=t)) for q, a in fq]
            body += f'<section class="paper2"><div class="wrap two"><div class="rv"><span class="eyebrow">Questions</span><h2>Roof repairs {e(t)}: FAQ</h2></div><div class="rv">{faq_html(faqs)}</div></div></section>'
            near = [towns[(i + d) % len(towns)] for d in (-3, -2, -1, 1, 2, 3, 4, 5)]
            seen, nl = {raw}, ""
            for nr, _ in near:
                if nr in seen:
                    continue
                seen.add(nr)
                nl += '<li><a href="/roof-repairs/%s/%s/">Roof repairs %s</a></li>' % (cs, slug(nr), e(town_name(nr)))
            more = "".join('<li><a href="/%s/%s/">%s %s</a></li>' % (o["slug"], cs, e(o["kw"]), cn) for o in SERVICES[1:])
            body += f'''<section><div class="wrap two">
<div class="rv"><span class="eyebrow">Nearby</span><h2>Roof repairs near {e(t)}</h2><ul class="towns">{nl}<li><a href="/roof-repairs/{cs}/">Roof repairs {cn}</a></li></ul></div>
<div class="rv"><span class="eyebrow">More in {e(t)}</span><h2>Other roofing work</h2><ul class="towns"><li><a href="/roofers/{cs}/{ts}/">Roofers {e(t)}</a></li>{more}</ul></div>
</div></section>'''
            body += quote_section(f"Free roof repair quote in {e(t)}", place=where, svc=s["name"])
            title = f"Roof Repairs {t} | Leaks, Slates & Tiles Fixed"
            if sum(town_name(x) == t for o in COUNTIES for x, _ in o["towns"]) > 1:
                title = f"Roof Repairs {t}, Co. {cn} | Free Quotes"
            if len(title) > 62:
                title = f"Roof Repairs {t} | Free Quotes"
            if len(title) > 62:
                title = f"Roof Repairs {t}"
            desc = f"Roof repairs in {where}. Leaks, slipped slates, broken tiles, ridges, valleys and chimney flashings fixed. Same-day leak callouts, free written quotes."
            if len(desc) > 165:
                desc = f"Roof repairs in {where}. Leaks, slates, tiles, ridges and flashings fixed. Same-day leak callouts, free written quotes."
            ld = [crumbs_ld(trail), faq_ld(faqs),
                  {"@type": "Service", "name": "Roof Repairs " + t, "serviceType": "Roof repair", "url": BASE + url, "provider": {"@id": BASE + "/#business"},
                   "areaServed": {"@type": "Place", "name": where + ", Ireland"}}]
            page(url, title, desc, body, ld, prio=0.6, og=big(hp))


CAT_LABEL = [("all", "All"), ("newroof", "New roofs"), ("slate", "Slate"), ("tile", "Tile"), ("repair", "Repairs"), ("flat", "Flat roofs"),
             ("chimney", "Chimneys"), ("lead", "Leadwork"), ("fascia", "Fascia & gutters"), ("window", "Roof windows"), ("progress", "In progress"), ("team", "On site")]


def build_static():
    # gallery
    trail = [("Home", "/"), ("Our work", "/our-work/")]
    order = [12, 8, 25, 4, 46, 0, 17, 5, 57, 1, 52, 21, 7, 24, 16, 50, 48, 11, 27, 30, 15, 3, 22, 10, 19, 44, 47, 42, 36, 32, 49, 51, 29, 34, 35, 38, 6, 60, 54, 40, 39, 33, 31, 23, 2, 56, 58, 14, 41, 43, 55, 37, 59, 28, 20, 18, 53, 13]
    order = [p for p in order if p in PHOTOS]
    order += [p for p in IMG if p not in order]
    flt = "".join('<button type="button" data-f="%s" aria-pressed="%s">%s</button>' % (k, "true" if k == "all" else "false", e(v)) for k, v in CAT_LABEL)
    body = hero(trail, "Our work", 'Real roofs. <span class="g">Our own photos.</span>',
                "Every picture here was taken on one of our jobs. Finished roofs, and the stages in between that most roofers would rather you did not see.", 12, nslides=0)
    body += f'<section><div class="wrap"><div class="filters" role="group" aria-label="Filter photos">{flt}</div>{mason(order)}</div></section>'
    body += band("Want yours to look like these?") + quote_section()
    ld = [crumbs_ld(trail), {"@type": "ImageGallery", "name": "Roofing work by " + BIZ["name"], "url": BASE + "/our-work/",
          "image": [{"@type": "ImageObject", "contentUrl": BASE + big(p), "caption": IMG[p]["alt"]} for p in order[:40]]}]
    page("/our-work/", "Our Work | Roofing Photos From Real Jobs | Clayton Conroy Roofing",
         "Photos of real roofing work by Clayton Conroy Roofing & Guttering. New roofs, slate, tile, flat roofs, chimneys, leadwork, fascia and guttering.", body, ld, cur="/our-work/", prio=0.8)

    # about
    trail = [("Home", "/"), ("About", "/about/")]
    body = hero(trail, "About us", 'Roofers who think the <span class="g">details matter</span>',
                "Clayton Conroy Roofing &amp; Guttering works on roofs across Dublin and 17 more counties, from Wexford to Mayo. Same name on the van on every job, same standard on every roof.", 0,
                chips=["Google Verified", "Fully insured", "10-year guarantee", "18 counties covered", "24/7 callouts"])
    body += f'''<section><div class="wrap two center">
<div class="prose rv"><span class="eyebrow">Who we are</span><h2>Raising the standard is the <span class="g">whole idea</span></h2>
<p>Roofing has a trust problem. Most people cannot see their own roof, so they cannot check what they are told is wrong with it or what was done to fix it. That makes it easy for poor work to hide.</p>
<p>Our answer is simple. We show you. You get photos of the problem before we quote and photos of the finished job when we are done. The price is fixed and written down. And the work is done the way the slate, tile and lead manufacturers say it should be, not the quick way.</p>
<p>We are Google Verified and fully insured, and our roofing work comes with a 10-year guarantee. If something we did is not right, we come back and put it right.</p>
<p>We work on everything from a single slipped slate on a terrace to full re-roofs, new builds, flat roofs and farm buildings. If it keeps the rain out, we do it.</p>
<p><a class="btn btn-fire" href="#quote">Get a free quote</a></p></div>
<div class="rv"><div class="strip3" style="grid-template-columns:1fr 1fr">{img(23, "(max-width:680px) 100vw, 25vw")}{img(56, "(max-width:680px) 100vw, 25vw")}{img(2, "(max-width:680px) 100vw, 25vw")}{img(14, "(max-width:680px) 100vw, 25vw")}</div></div>
</div></section>'''
    body += f'<section class="dark"><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">How we work</span><h2>The standard, <span class="g">written down</span></h2></div><p>Six things you can hold us to on every job.</p></div><div class="rv">{std_list()}</div></div></section>'
    body += f'<section><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Services</span><h2>What we <span class="g">do</span></h2></div></div>{svc_cards(limit=5)}<p style="margin-top:26px"><a class="btn btn-line on-light" href="/our-work/">See our work</a></p></div></section>'
    body += reviews_section().replace("<section>", '<section class="paper2">', 1)
    body += f'<section><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Where</span><h2>Areas we <span class="g">cover</span></h2></div></div>{county_cards()}</div></section>'
    body += quote_section()
    page("/about/", "About Clayton Conroy Roofing & Guttering | Dublin Roofers",
         "About Clayton Conroy Roofing & Guttering. Dublin based roofers working across 18 counties, with photos of every job, fixed written prices and work done to manufacturer standard.",
         body, [crumbs_ld(trail), {"@type": "AboutPage", "url": BASE + "/about/", "name": "About " + BIZ["name"]}], cur="/about/", prio=0.7)

    # contact
    trail = [("Home", "/"), ("Contact", "/contact/")]
    body = hero(trail, "Contact", 'Talk to a <span class="g">roofer</span>, not a call centre',
                "Ring, WhatsApp or send the form. For leaks and storm damage, call. It is the quickest way to get someone moving.", 21,
                chips=["Call or text", "WhatsApp photos", "Free quotes", "24/7 callouts"])
    body += quote_section("Get in touch")
    body += f'<section><div class="wrap"><div class="sec-head rv"><div><span class="eyebrow">Areas</span><h2>Where we <span class="g">work</span></h2></div><p>Based in Dublin, covering 18 counties.</p></div>{county_cards()}</div></section>'
    page("/contact/", "Contact Clayton Conroy Roofing & Guttering | Free Roofing Quotes Dublin",
         "Contact Clayton Conroy Roofing & Guttering for a free written roofing quote in Dublin and 17 more counties. Call, WhatsApp or send the form. 24/7 callouts.",
         body, [crumbs_ld(trail), {"@type": "ContactPage", "url": BASE + "/contact/"}], cur="/contact/", prio=0.7)

    # privacy
    trail = [("Home", "/"), ("Privacy", "/privacy/")]
    body = f'''<section class="dark slates" style="padding-bottom:60px"><div class="wrap">{crumbs_html(trail)}<h1 style="font-size:clamp(2rem,4vw,3.2rem)">Privacy notice</h1></div></section>
<section><div class="wrap prose" style="max-width:820px">
<p>This notice explains how {e(BIZ["legal"])} ("we") handles personal information collected through this website.</p>
<h3>What we collect</h3><p>When you contact us by phone, WhatsApp, email or the quote form, we receive the details you choose to give us, such as your name, phone number, address or Eircode and a description of the work.</p>
<h3>Why we use it</h3><p>Only to reply to your enquiry, prepare a quote and carry out and guarantee any work you ask us to do. We do not sell your details or use them for marketing lists.</p>
<h3>How long we keep it</h3><p>Enquiries that do not become jobs are deleted within twelve months. Records of completed work are kept for as long as needed for tax, insurance and guarantee purposes.</p>
<h3>Who sees it</h3><p>Our own team, and service providers who help us run the business such as our email and phone providers. The quote form on this site is delivered to our email through Web3Forms, a form-handling service. If you choose to send it on WhatsApp instead, it is sent from your own WhatsApp account directly to us.</p>
<h3>Cookies</h3><p>We use Google Ads cookies to measure which ads bring enquiries, only if you click Accept on our cookie banner. If you click Reject, no advertising cookies are set. You can change your choice by clearing this site\'s data in your browser.</p>
<h3>Your rights</h3><p>Under GDPR you can ask to see, correct or delete the information we hold about you. Email <a href="mailto:{BIZ["email"]}">{BIZ["email"]}</a>. You also have the right to complain to the Data Protection Commission at dataprotection.ie.</p>
<p>Last updated {datetime.date.today().strftime("%B %Y")}.</p>
</div></section>''' + quote_section("Need a roofer?", sid="quote")
    page("/privacy/", "Privacy Notice | Clayton Conroy Roofing & Guttering", "How Clayton Conroy Roofing & Guttering handles personal information collected through this website.", body, [crumbs_ld(trail)], prio=0.2)

    # 404
    body = f'''<section class="dark slates" style="min-height:60vh;display:grid;place-items:center;text-align:center"><div class="wrap"><span class="eyebrow">404</span><h1>That page has <span class="g">blown off</span></h1><p class="lead" style="margin-inline:auto">The page you were after is not here. The roof is still on, though.</p><div class="cta-row" style="justify-content:center;margin-top:26px"><a class="btn btn-fire" href="/">Back to home</a><a class="btn btn-line" href="/roofers/">Find your area</a></div></div></section>'''
    body += quote_section("Need a roofer?", sid="quote")
    page("/404.html", "Page not found | Clayton Conroy Roofing & Guttering", "Page not found.", body, noindex=True)


def build_meta():
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, p in PAGES:
        sm.append("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%.1f</priority></url>" % (BASE, u, TODAY, p))
    sm.append("</urlset>")
    write("/sitemap.xml", "\n".join(sm))
    write("/robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE)
    write("/favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="g" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#ffc21a"/><stop offset="1" stop-color="#ff5a1f"/></linearGradient></defs><rect width="64" height="64" rx="14" fill="#0c0d0f"/><path fill="url(#g)" d="M8 44 32 16l24 28h-9L32 27 17 44z"/><path fill="url(#g)" d="M41 17h7v12l-7-8z"/></svg>')
    # apple touch icon
    from PIL import ImageDraw
    im = Image.new("RGB", (180, 180), "#0c0d0f")
    d = ImageDraw.Draw(im)
    d.polygon([(22, 124), (90, 45), (158, 124), (133, 124), (90, 76), (47, 124)], fill="#ff8a12")
    d.polygon([(115, 48), (135, 48), (135, 82), (115, 60)], fill="#ff8a12")
    im.save(os.path.join(OUT, "apple-touch-icon.png"))
    write("/vercel.json", json.dumps({
        "cleanUrls": True, "trailingSlash": True,
        "headers": [
            {"source": "/assets/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]},
            {"source": "/img/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]},
            {"source": "/(.*)", "headers": [{"key": "X-Content-Type-Options", "value": "nosniff"}, {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"}, {"key": "X-Frame-Options", "value": "SAMEORIGIN"}]},
        ]}, indent=1))


def main():
    global VER
    for d in os.listdir(OUT) if os.path.isdir(OUT) else []:
        if d not in ("img", ".vercel"):
            p = os.path.join(OUT, d)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    css = open(os.path.join(SRC, "site.css"), encoding="utf8").read()
    js = open(os.path.join(SRC, "site.js"), encoding="utf8").read()
    VER = hashlib.md5((css + js).encode()).hexdigest()[:8]
    css_min = re.sub(r"\s*([{};:,>])\s*", r"\1", re.sub(r"/\*.*?\*/", "", css, flags=re.S))
    css_min = re.sub(r"\s+", " ", css_min).replace(";}", "}")
    write("/assets/site.css", css_min)
    write("/assets/site.js", js)
    shutil.copy(os.path.join(SRC, "fonts", "archivo-var.woff2"), os.path.join(OUT, "assets", "archivo-var.woff2"))
    build_images()
    build_home(); build_services(); build_areas(); build_local_services(); build_static(); build_meta()
    print("built %d pages, %d photos" % (len(PAGES), len(IMG)))


if __name__ == "__main__":
    main()
