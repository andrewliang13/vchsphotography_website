#!/usr/bin/env python3
"""Build the homepage, /work, /headshots, /partnerships and the NOVAworks case study.

Content comes from data/site-content.json (photos, testimonials, collaborations),
data/impact.json (statistics) and data/photographers.json (people).
Run after editing any of those:  python3 scripts/build_pages.py
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_site import ROOT, load, person_card, shell  # noqa: E402

from PIL import Image, ImageOps  # noqa: E402

OPT = ROOT / "assets" / "opt"
WEBP_LONG_EDGE = 2000
esc = html.escape


# ---------- images ----------

def resolve(ref: str) -> Path:
    """'folder/fragment' -> assets/club/folder/web/<first file containing fragment>."""
    folder, frag = ref.split("/", 1)
    web = ROOT / "assets" / "club" / folder / "web"
    hits = sorted(p for p in web.glob(f"*{frag}*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"} and " 2." not in p.name)
    if not hits:
        raise SystemExit(f"Photo not found for '{ref}' in {web}")
    return hits[0]


def _webp(src: Path, out: Path, long_edge: int | None) -> tuple[int, int]:
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        with Image.open(out) as im:
            return im.size
    out.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        if long_edge and max(im.size) > long_edge:
            im.thumbnail((long_edge, long_edge), Image.LANCZOS)
        im.save(out, "WEBP", quality=80, method=6)
        return im.size


_CACHE: dict[str, dict] = {}


def photo(ref: str) -> dict:
    """Return paths, dimensions and WebP variants for a photo reference."""
    if ref in _CACHE:
        return _CACHE[ref]
    web = resolve(ref)
    full = web.parent.parent / "full" / web.name
    if not full.exists():
        full = web
    folder = web.parent.parent.name
    with Image.open(web) as im:
        w, h = ImageOps.exif_transpose(im).size
    small = OPT / folder / f"{web.stem}-s.webp"
    large = OPT / folder / f"{web.stem}-l.webp"
    sw, sh = _webp(web, small, None)
    lw, lh = _webp(full, large, WEBP_LONG_EDGE)
    rel = lambda p: p.relative_to(ROOT).as_posix()
    info = {
        "web": rel(web), "full": rel(full), "w": w, "h": h,
        "srcset": f"{rel(small)} {sw}w, {rel(large)} {lw}w" if lw > sw else f"{rel(small)} {sw}w",
        "large": rel(large),
    }
    _CACHE[ref] = info
    return info


def picture(ref: str, alt: str, sizes: str, prefix: str = "", eager: bool = False, cls: str = "", style: str = "") -> str:
    p = photo(ref)
    srcset = ", ".join(prefix + part.strip() for part in p["srcset"].split(","))
    load_attr = 'fetchpriority="high"' if eager else 'loading="lazy"'
    cls_attr = f' class="{cls}"' if cls else ""
    style_attr = f' style="{style}"' if style else ""
    return (
        f'<picture><source type="image/webp" srcset="{srcset}" sizes="{sizes}" />'
        f'<img{cls_attr} src="{prefix}{p["web"]}" alt="{esc(alt)}" width="{p["w"]}" height="{p["h"]}" {load_attr} decoding="async"{style_attr} /></picture>'
    )


def lightbox_item(ref: str, alt: str, caption: str, sizes: str, prefix: str = "", tag_cls: str = "") -> str:
    p = photo(ref)
    cls = "gallery-item" + (f" {tag_cls}" if tag_cls else "")
    return (
        f'<a class="{cls}" href="{prefix}{p["full"]}" data-full="{prefix}{p["full"]}" data-caption="{esc(caption)}">'
        f'{picture(ref, alt, sizes, prefix)}'
        f'<span class="photo-caption">{esc(caption)}</span></a>'
    )


def og_image(ref: str, name: str, focus_y: float = 0.4) -> str:
    """1200x630 social preview cropped from a photo's full-size file."""
    out = ROOT / "assets" / "og" / f"{name}.jpg"
    src = ROOT / photo(ref)["full"]
    if not (out.exists() and out.stat().st_mtime >= src.stat().st_mtime):
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            ImageOps.fit(im, (1200, 630), Image.LANCZOS, centering=(0.5, focus_y)).save(out, "JPEG", quality=84, optimize=True)
    return out.relative_to(ROOT).as_posix()


# ---------- shared sections ----------

def label(n: int, text: str) -> str:
    return f'<div class="wrap section-label-row"><p class="section-label"><span>{n:02d}</span>{esc(text)}</p></div>'


def testimonials_html(content: dict, n: int, heading: str = "In their words.") -> str:
    t = content["testimonials"]
    if not t.get("publish") or not t.get("items"):
        return ""
    quotes = "\n".join(
        f'''          <figure class="quote">
            <blockquote><p>“{esc(q)}”</p></blockquote>
            <figcaption>{esc(t["attribution"])}</figcaption>
          </figure>'''
        for q in t["items"]
    )
    return f'''    <section data-label="Testimonials" class="page-section" id="testimonials">
      {label(n, "Testimonials")}
      <div class="wrap reveal">
        <h2>{heading}</h2>
        <div class="quote-grid">
{quotes}
        </div>
      </div>
    </section>
'''


def stats_html(n: int) -> str:
    impact = load("impact.json")
    if not impact.get("publish"):
        return ""
    metrics = [m for m in impact.get("metrics", []) if str(m.get("value", "")).strip()]
    if not metrics:
        return ""
    cells = "\n".join(
        f'          <div class="stat"><strong>{esc(str(m["value"]))}</strong><span>{esc(m["label"])}</span></div>'
        for m in metrics
    )
    return f'''    <section data-label="Impact" class="page-section" id="impact">
      {label(n, "Community impact")}
      <div class="wrap reveal">
        <h2>Community impact.</h2>
        <div class="stat-row">
{cells}
        </div>
      </div>
    </section>
'''


def collaborations_html(content: dict, prefix: str = "") -> str:
    rows = []
    for c in content["collaborations"]:
        logo = ""
        if c.get("logo") and c.get("logoPermission"):
            logo = f'<img class="collab-logo" src="{prefix}{c["logo"]}" alt="{esc(c["name"])} logo" loading="lazy" />'
        status_cls = "status-completed" if c["status"] == "Completed" else "status-scheduled"
        rows.append(
            f'''          <a class="collab-row" href="{prefix}{c["href"]}">
            <strong>{logo}{esc(c["name"])}</strong>
            <span>{esc(c["work"])}</span>
            <span class="collab-when">{esc(c["when"])}</span>
            <em class="status {status_cls}">{esc(c["status"])}</em>
          </a>'''
        )
    return '        <div class="collab-list">\n' + "\n".join(rows) + "\n        </div>"


def cta_band(title: str, text: str, buttons: list[tuple[str, str, str]], prefix: str = "") -> str:
    btns = "".join(f'<a class="btn {cls}" href="{prefix}{href}">{esc(lbl)}</a>' for lbl, href, cls in buttons)
    return f'''    <section data-label="Request" class="page-section cta-band">
      <div class="wrap reveal">
        <h2>{title}</h2>
        <p class="lede">{text}</p>
        <div class="actions">{btns}</div>
      </div>
    </section>
'''


# ---------- pages ----------

HERO_SLIDES = [
    "landing/DSC09799", "landing/IMG_1178", "landing/IMG_7070", "landing/DSC00056",
    "landing/DSC00165", "landing/IMG_1400", "landing/6ACE77B5",
]


def build_home(site, content, people):
    slides = []
    for i, ref in enumerate(HERO_SLIDES):
        p = photo(ref)
        if i == 0:
            slides.append(f'      <img class="is-active" src="{p["large"]}" alt="" fetchpriority="high" decoding="async" />')
        else:
            slides.append(f'      <img data-src="{p["large"]}" alt="" decoding="async" />')

    home_photos = [s for s in content["selected"] if s.get("authorized") and s.get("home")][:6]
    tiles = "\n".join(
        f'''          <a class="select-tile" href="work.html">
            {picture(s["src"], s["alt"], "(max-width: 900px) 50vw, 33vw", style=f'object-position:{s.get("pos", "50% 40%")}')}
            <span class="photo-credit">{esc(s["credit"])}</span>
          </a>'''
        for s in home_photos
    )

    n = 1
    sections = []
    sections.append(f'''    <section data-label="Selected work" class="page-section" id="work">
      {label(n, "Selected photography")}
      <div class="wrap reveal">
        <div class="section-head">
          <h2>Selected photography.</h2>
          <a class="link-quiet" href="work.html">View our work</a>
        </div>
        <div class="select-grid">
{tiles}
        </div>
      </div>
    </section>
''')
    n += 1
    s = stats_html(n)
    if s:
        sections.append(s)
        n += 1
    sections.append(f'''    <section data-label="Collaborations" class="page-section" id="collaborations">
      {label(n, "Previous collaborations")}
      <div class="wrap reveal">
        <h2>Organizations we have worked with.</h2>
{collaborations_html(content)}
      </div>
    </section>
''')
    n += 1
    t = testimonials_html(content, n)
    if t:
        sections.append(t)
        n += 1

    nova_img = picture("projects/novaworks-group", "Club photographers with the NOVAworks team outside Sunnyvale City Hall", "(max-width: 900px) 100vw, 60vw")
    vhs_img = picture("allen-personal/IMG_7039", "Dog photographed for Valley Humane Society adoptions", "(max-width: 900px) 100vw, 30vw")
    ath_img = picture("andrew-personal/DSC00365", "Receiver leaping for a catch at a Valley Christian football game", "(max-width: 900px) 100vw, 30vw")
    sections.append(f'''    <section data-label="Projects" class="page-section" id="projects">
      {label(n, "Featured projects")}
      <div class="wrap reveal">
        <h2>Featured projects.</h2>
        <div class="project-feature">
          <a class="project-feature-main" href="projects/novaworks.html">
            <div class="project-feature-media">{nova_img}</div>
            <div class="project-feature-text">
              <p class="eyebrow">Case study · Completed</p>
              <h3>NOVAworks Job Center</h3>
              <p>Two headshot sessions in October 2026 giving job seekers professional photos for applications and LinkedIn.</p>
              <span class="link-quiet">Read the case study</span>
            </div>
          </a>
          <a class="project-feature-side" href="projects.html#valley-humane">
            <div class="project-feature-media">{vhs_img}</div>
            <p class="eyebrow">Completed</p>
            <h3>Valley Humane Society</h3>
            <p>Adoption photography for shelter animals.</p>
          </a>
          <a class="project-feature-side" href="projects.html#athletics">
            <div class="project-feature-media">{ath_img}</div>
            <p class="eyebrow">Ongoing</p>
            <h3>Valley Christian Athletics</h3>
            <p>Game-day coverage, including Homecoming and Senior Night.</p>
          </a>
        </div>
        <div class="actions"><a class="btn btn-ghost" href="projects.html">All projects</a></div>
      </div>
    </section>
''')
    n += 1
    selected = [p for p in people if p.get("selected")]
    sections.append(f'''    <section data-label="Photographers" class="page-section" id="photographers">
      {label(n, "Meet our photographers")}
      <div class="wrap reveal">
        <h2>Meet our photographers.</h2>
        <div class="person-grid person-grid-five">
{chr(10).join(person_card(p) for p in selected)}
        </div>
        <div class="actions"><a class="btn btn-ghost" href="portfolios.html">All photographers</a></div>
      </div>
    </section>
''')
    n += 1
    sections.append(f'''    <section data-label="Inquiries" class="page-section" id="inquiries">
      {label(n, "Bookings and partnerships")}
      <div class="wrap split reveal">
        <div>
          <h2>Book a shoot.</h2>
          <p class="lede">Headshots, team portraits and event coverage for students, families, school groups and local organizations. Every request goes to the club inbox and an officer replies within 2–3 school days.</p>
          <div class="actions"><a class="btn btn-navy" href="book.html">Book a Shoot</a></div>
        </div>
        <div>
          <h2>Partner with us.</h2>
          <p class="lede">Universities, research labs, companies and nonprofits can bring a team of student photographers on site for headshots, group portraits and event documentation.</p>
          <div class="actions"><a class="btn btn-ghost" href="partnerships.html">Partner With Us</a></div>
        </div>
      </div>
    </section>
''')
    n += 1
    sections.append(f'''    <section data-label="Support" class="page-section" id="support">
      {label(n, "Donations and support")}
      <div class="wrap split reveal">
        <div>
          <h2>Help students access shared gear.</h2>
        </div>
        <div>
          <p class="lede">Donations build a shared equipment library, so cameras and lenses are not a barrier to learning, and help the club offer photography to community organizations.</p>
          <div class="actions"><a class="btn btn-navy" href="donate.html">Support Our Mission</a></div>
        </div>
      </div>
    </section>
''')

    body = f'''    <section data-label="Intro" class="hero" id="home" data-hero>
      <div class="hero-media" aria-hidden="true">
{chr(10).join(slides)}
      </div>
      <div class="hero-copy" data-hero-copy>
        <h1 class="hero-enter" style="--enter-delay:90ms">Student Photography. Real Stories. Community Impact.</h1>
        <p class="lede hero-enter" style="--enter-delay:180ms">A student-led photography collective at Valley Christian High School in San Jose. We photograph our school and serve Bay Area organizations with headshots, team portraits and event coverage.</p>
        <div class="actions hero-enter" style="--enter-delay:270ms">
          <a class="btn btn-navy" href="work.html">View Our Work</a>
          <a class="btn btn-ghost" href="book.html">Book a Shoot</a>
          <a class="link-quiet" href="partnerships.html">Partner With Us</a>
        </div>
      </div>
    </section>
{"".join(sections)}'''
    ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": site["name"],
        "url": "https://www.vchsphotography.com/",
        "email": site["inquiryEmail"],
        "logo": "https://www.vchsphotography.com/assets/favicon.svg",
        "sameAs": [site["instagram"]],
        "address": {"@type": "PostalAddress", "streetAddress": "100 Skyway Drive", "addressLocality": "San Jose", "addressRegion": "CA", "addressCountry": "US"},
        "parentOrganization": {"@type": "HighSchool", "name": site["school"]},
    }
    extra = f'  <script type="application/ld+json">{json.dumps(ld)}</script>\n'
    page = shell(
        site, "VCHS Photography | Student photography collective in San Jose",
        "Student-led photography collective at Valley Christian High School in San Jose. Headshots, team portraits and event photography for our school and Bay Area organizations.",
        "index.html", body, over_hero=True, path="", og_image=og_image("andrew-personal/DSC01465", "vchs-photography", 0.45),
        body_class="home-snap", extra_head=extra,
    )
    # The hero sits outside <main> so the skip link lands on content.
    page = page.replace('<main id="main">\n    <section data-label="Intro"', '<section data-label="Intro"', 1)
    page = page.replace("    </section>\n    <section data-label=\"Selected work\"", "    </section>\n  <main id=\"main\">\n    <section data-label=\"Selected work\"", 1)
    (ROOT / "index.html").write_text(page)


def build_work(site, content):
    items = [s for s in content["selected"] if s.get("authorized")]
    grid = "\n".join(
        "          " + lightbox_item(s["src"], s["alt"], s["credit"], "(max-width: 760px) 100vw, 50vw")
        for s in items
    )
    body = f'''    <section class="page-hero" data-label="Overview">
      <div class="wrap reveal">
        <h1>Selected work.</h1>
        <p class="lede">A curated selection from our photographers: portraits, headshots, sports, animals and the world beyond campus. Select any photograph to view it full screen; use the arrow keys to move between images.</p>
      </div>
    </section>
    <section class="section-tight" data-label="Selected work">
      {label(1, "Selected work")}
      <div class="wrap">
        <div class="work-grid" data-lightbox-group>
{grid}
        </div>
      </div>
    </section>
    <section class="section-tight" data-label="More">
      {label(2, "Full archive")}
      <div class="wrap split reveal">
        <div><h2>Every event, every photographer.</h2></div>
        <div>
          <p class="lede">Complete event galleries and individual portfolios stay online in full.</p>
          <div class="actions">
            <a class="btn btn-ghost" href="gallery.html">Event galleries</a>
            <a class="btn btn-ghost" href="portfolios.html">Photographer portfolios</a>
          </div>
        </div>
      </div>
    </section>
{cta_band("Like what you see?", "Tell us about your event, team or organization. An officer replies within 2–3 school days.", [("Book a Shoot", "book.html", "btn-navy"), ("Partner With Us", "partnerships.html", "btn-ghost")])}'''
    (ROOT / "work.html").write_text(shell(
        site, "Selected work | VCHS Photography",
        "A curated portfolio of portraits, headshots, sports and community photography by VCHS Photography student photographers.",
        "work.html", body, path="work", og_image=og_image("andrew-personal/DSC01465", "vchs-photography", 0.45),
    ))


def build_headshots(site, content):
    hs = content["headshots"]
    hero = picture(hs["hero"], hs["heroAlt"], "(max-width: 900px) 100vw, 45vw", eager=True)
    gallery = "\n".join(
        "          " + lightbox_item(g["src"], g["alt"], g["caption"], "(max-width: 760px) 50vw, 33vw")
        for g in hs["gallery"]
    )
    services = [
        ("Individual professional headshots", "Clean, current portraits for LinkedIn, applications, speaker bios and staff pages."),
        ("Corporate and organizational headshots", "Consistent headshots for a whole team, photographed on site in one session."),
        ("University and research laboratory photography", "Lab members, faculty and researchers, photographed in their working environment or against a neutral backdrop."),
        ("Team and group portraits", "Department, club and staff group photos that keep every face sharp and evenly lit."),
        ("Environmental portraits", "Portraits that show people where they work, teach or serve."),
    ]
    svc = "\n".join(f'          <div class="offer"><h3>{esc(a)}</h3><p>{esc(b)}</p></div>' for a, b in services)
    nova = picture("projects/novaworks-bts", "Club photographers working with a NOVAworks participant beside a pine tree", "(max-width: 900px) 100vw, 50vw")
    n = 4
    t = testimonials_html(content, n, "What participants said.")
    body = f'''    <section class="page-hero headshot-hero" data-label="Overview">
      <div class="wrap split">
        <div class="reveal">
          <h1>Professional portraits. Meaningful impact.</h1>
          <p class="lede">Based in San Jose, our student-led photography collective provides professional headshots and team photography for organizations, researchers, students and community members throughout the Bay Area.</p>
          <div class="actions">
            <a class="btn btn-navy" href="book.html?service=headshots">Request a Session</a>
            <a class="link-quiet" href="projects/novaworks.html">NOVAworks case study</a>
          </div>
        </div>
        <div class="headshot-hero-media">{hero}</div>
      </div>
    </section>
    <section class="section-tight" data-label="Portraits">
      {label(1, "Portraits")}
      <div class="wrap">
        <div class="portrait-grid" data-lightbox-group>
{gallery}
        </div>
      </div>
    </section>
    <section class="page-section" data-label="Services">
      {label(2, "What we photograph")}
      <div class="wrap reveal">
        <h2>What we photograph.</h2>
        <div class="offer-list">
{svc}
        </div>
      </div>
    </section>
    <section class="page-section" data-label="Experience">
      {label(3, "Previous experience")}
      <div class="wrap split reveal">
        <div>
          <h2>NOVAworks Job Center.</h2>
          <p class="lede">In October 2026, seven club photographers ran two headshot sessions for job seekers at NOVAworks Job Center, giving participants professional photos for applications and LinkedIn.</p>
          <div class="actions"><a class="btn btn-ghost" href="projects/novaworks.html">Read the case study</a></div>
        </div>
        <div class="split-media">{nova}</div>
      </div>
    </section>
{t}{cta_band("Request a headshot session.", "Tell us how many people need portraits, where and when. We quote each request under school-approved pricing procedures; some community sessions may be offered free or sponsored, subject to availability and approval.", [("Request a Session", "book.html?service=headshots", "btn-navy")])}'''
    (ROOT / "headshots.html").write_text(shell(
        site, "Professional headshots | VCHS Photography",
        "Professional headshots and team photography from a student-led photography collective in San Jose, for organizations, researchers, students and community members across the Bay Area.",
        "headshots.html", body, path="headshots", og_image=og_image(hs["hero"], "headshots", 0.3),
    ))


def build_partnerships(site, content):
    offers = [
        ("On-site photography", "Our photographers come to your campus, lab, office or event."),
        ("Professional headshots", "Individual portraits for profiles, bios and applications."),
        ("Group portraits", "Teams, departments, cohorts and boards."),
        ("Event documentation", "Talks, workshops, ceremonies and community days."),
        ("Promotional photography", "Images for websites, social media and printed materials."),
        ("Edited digital deliverables", "Selected, edited photographs delivered digitally."),
    ]
    audiences = [
        "Universities and research laboratories",
        "Corporate and startup teams",
        "Nonprofit organizations",
        "Community service organizations",
        "Schools and athletic programs",
        "Professional development events",
    ]
    offer_html = "\n".join(f'          <div class="offer"><h3>{esc(a)}</h3><p>{esc(b)}</p></div>' for a, b in offers)
    aud_html = "\n".join(f"          <li>{esc(a)}</li>" for a in audiences)
    steps = [
        ("Send an inquiry", "Use the booking form and choose “Community service partnership” or “Organization”."),
        ("Officer reply", "A club officer replies within 2–3 school days to discuss scope, dates and team size."),
        ("Approval", "Shoots are confirmed after club and school approval. Quotes follow school-approved pricing procedures."),
        ("Shoot and delivery", "We photograph on site, then deliver edited digital files."),
    ]
    steps_html = "\n".join(f'          <li><h3>{esc(a)}</h3><p>{esc(b)}</p></li>' for a, b in steps)
    hero = picture("projects/novaworks-group", "Club photographers with the NOVAworks team", "100vw", eager=True)
    body = f'''    <section class="page-hero" data-label="Overview">
      <div class="wrap reveal">
        <h1>Partner with a student photography collective.</h1>
        <p class="lede">We work with organizations that need strong photographs and want to support young photographers. Partnerships give your team professional images and give our members real assignments.</p>
        <div class="actions">
          <a class="btn btn-navy" href="book.html?type=partnership">Partner With Us</a>
          <a class="link-quiet" href="work.html">View our work</a>
        </div>
      </div>
      <div class="wrap partner-hero-media reveal">{hero}</div>
    </section>
    <section class="page-section" data-label="What we offer">
      {label(1, "What we offer")}
      <div class="wrap reveal">
        <h2>What we offer.</h2>
        <div class="offer-list offer-list-3">
{offer_html}
        </div>
      </div>
    </section>
    <section class="page-section" data-label="Previous collaborators">
      {label(2, "Previous collaborators")}
      <div class="wrap reveal">
        <h2>Organizations we have worked with.</h2>
        <p class="lede">Completed and ongoing work only.</p>
{collaborations_html(content)}
      </div>
    </section>
    <section class="page-section" data-label="Who we hope to serve">
      {label(3, "Organizations we hope to serve")}
      <div class="wrap split reveal">
        <div>
          <h2>Who we hope to serve.</h2>
          <p class="lede">These are the kinds of organizations we are looking to work with next. They are not past clients.</p>
        </div>
        <ul class="audience-list">
{aud_html}
        </ul>
      </div>
    </section>
    <section class="page-section" data-label="How it works">
      {label(4, "How it works")}
      <div class="wrap reveal">
        <h2>How a partnership works.</h2>
        <ol class="step-list">
{steps_html}
        </ol>
      </div>
    </section>
{cta_band("Start a partnership.", "Tell us about your organization, how many people you need photographed, and how you plan to use the images.", [("Partner With Us", "book.html?type=partnership", "btn-navy")])}'''
    (ROOT / "partnerships.html").write_text(shell(
        site, "Partnerships | VCHS Photography",
        "On-site photography, professional headshots, group portraits and event documentation for universities, research labs, companies and nonprofits in the Bay Area.",
        "partnerships.html", body, path="partnerships", og_image=og_image("projects/novaworks-group", "partnerships", 0.5),
    ))


def build_novaworks(site, content, people):
    nw = content["novaworks"]
    pre = "../"
    by_id = {p["id"]: p for p in people}
    names = "\n".join(
        f'          <li><a href="{pre}portfolios/{pid}.html">{esc(by_id[pid]["name"])}</a></li>' for pid in nw["photographers"] if pid in by_id
    )
    bts = "\n".join(
        "          " + lightbox_item(b["src"], b["alt"], "Behind the scenes", "(max-width: 760px) 100vw, 33vw", pre)
        for b in nw["behindTheScenes"]
    )
    finals = "\n".join(
        "          " + lightbox_item(f, nw["finalsAlt"], "NOVAworks session, October 2026", "(max-width: 760px) 50vw, 20vw", pre)
        for f in nw["finals"]
    )
    hero = picture("projects/novaworks-group", "Club photographers with the NOVAworks team outside Sunnyvale City Hall", "100vw", pre, eager=True)
    t = testimonials_html(content, 7, "What participants said.")
    n_after = 8 if t else 7
    body = f'''    <section class="page-hero case-hero" data-label="Overview">
      <div class="wrap reveal">
        <p class="eyebrow">Case study · <span class="status status-completed">Completed</span></p>
        <h1>NOVAworks Job Center headshots.</h1>
        <dl class="case-facts">
          <div><dt>Partner</dt><dd>NOVAworks Job Center</dd></div>
          <div><dt>Sessions</dt><dd>October 14 and October 29, 2026</dd></div>
          <div><dt>Photographers</dt><dd>Seven club members</dd></div>
          <div><dt>Service</dt><dd>Professional headshots</dd></div>
        </dl>
      </div>
      <div class="wrap case-hero-media reveal">{hero}</div>
    </section>
    <section class="page-section" data-label="Overview">
      {label(1, "Project overview")}
      <div class="wrap split reveal">
        <div><h2>Project overview.</h2></div>
        <div>
          <p class="lede">NOVAworks Job Center helps job seekers prepare for their next role. Our club ran two headshot sessions for NOVAworks participants, photographing each person and delivering professional portraits for their job search.</p>
        </div>
      </div>
    </section>
    <section class="page-section" data-label="Community need">
      {label(2, "Community need")}
      <div class="wrap split reveal">
        <div><h2>The community need.</h2></div>
        <div>
          <p class="lede">A current, professional headshot matters for job applications and LinkedIn, but a studio session is a real cost for someone between jobs. Participants needed good photos without that barrier.</p>
        </div>
      </div>
    </section>
    <section class="page-section" data-label="Approach">
      {label(3, "Our approach")}
      <div class="wrap split reveal">
        <div><h2>Our approach.</h2></div>
        <div>
          <p class="lede">We photographed outdoors in late-afternoon light, using trees and building facades as soft backgrounds, and set up a neutral backdrop for a more traditional studio look. Each participant was photographed in several poses and expressions so they had options to choose from.</p>
        </div>
      </div>
    </section>
    <section class="page-section" data-label="Sessions">
      {label(4, "Sessions")}
      <div class="wrap reveal">
        <h2>Two sessions.</h2>
        <ol class="session-list">
          <li><time datetime="2026-10-14">October 14, 2026</time><span>First headshot session</span></li>
          <li><time datetime="2026-10-29">October 29, 2026</time><span>Follow-up headshot session</span></li>
        </ol>
        <h3 class="sub-head">Participating photographers</h3>
        <ul class="name-list">
{names}
        </ul>
      </div>
    </section>
    <section class="page-section" data-label="Behind the scenes">
      {label(5, "Behind the scenes")}
      <div class="wrap">
        <div class="bts-grid" data-lightbox-group>
{bts}
        </div>
      </div>
    </section>
    <section class="page-section" data-label="Final headshots">
      {label(6, "Selected final headshots")}
      <div class="wrap">
        <h2 class="reveal">Selected final headshots.</h2>
        <div class="finals-grid" data-lightbox-group>
{finals}
        </div>
      </div>
    </section>
{t}    <section class="page-section" data-label="Outcomes">
      {label(n_after, "Impact and outcomes")}
      <div class="wrap split reveal">
        <div><h2>Impact and outcomes.</h2></div>
        <div>
          <p class="lede">Both sessions were completed and participants received professional headshots for job applications and LinkedIn. For our members, it was a real client assignment: working with the public, directing poses and delivering finished images.</p>
          <div class="actions">
            <a class="btn btn-ghost" href="{pre}events/novaworks.html">View the complete gallery</a>
          </div>
        </div>
      </div>
    </section>
{cta_band("Request a similar session.", "We can bring a team of photographers to your organization for headshots or group portraits.", [("Request a Session", "book.html?service=headshots", "btn-navy"), ("Partner With Us", "partnerships.html", "btn-ghost")], pre)}'''
    out = ROOT / "projects"
    out.mkdir(exist_ok=True)
    (out / "novaworks.html").write_text(shell(
        site, "NOVAworks headshot sessions case study | VCHS Photography",
        "How VCHS Photography student photographers ran two headshot sessions for job seekers at NOVAworks Job Center in October 2026.",
        "projects.html", body, prefix=pre, path="projects/novaworks", og_image=og_image("projects/novaworks-group", "novaworks", 0.5),
    ))


def write_roster(people):
    """Names only, for the booking form's optional photographer list (no contact details)."""
    roster = [{"id": p["id"], "name": p["name"]} for p in people]
    (ROOT / "data" / "roster.json").write_text(json.dumps(roster, indent=1) + "\n")


def main():
    site = load("site.json")
    content = load("site-content.json")
    people = load("photographers.json")
    build_home(site, content, people)
    build_work(site, content)
    build_headshots(site, content)
    build_partnerships(site, content)
    build_novaworks(site, content, people)
    write_roster(people)
    print("pages ok:", ", ".join(["index", "work", "headshots", "partnerships", "projects/novaworks"]))


if __name__ == "__main__":
    main()
