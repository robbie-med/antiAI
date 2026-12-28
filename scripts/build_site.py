#!/usr/bin/env python3
"""Build index.html from the essay markdown.

The Notes section at the end of the markdown becomes the footnotes. If index.html
was edited directly (it often is, on GitHub), run backport_html_to_md.py first or
this will overwrite those edits.
"""

import html
import re
from pathlib import Path

import markdown as md

ROOT = Path(__file__).resolve().parent.parent
ESSAY = ROOT / "its-2005-all-over-again-v3.md"
OUT = ROOT / "index.html"


# A plate whose icon is this sentinel renders as a full-bleed photograph
# instead of an icon on a colour field.
PHOTO = ("photo", "assets/robbiemed-2005.jpg", "The author, 2005")

# One plate per section: a nuoveXT2 desktop icon centred on a solid field.
# Keyed by section heading; the empty key is the untitled opening.
# Icons are nuoveXT2 by Alexandre Moore, LGPL-3+ — see assets/icons/.
PLATES = {
    "": ("#8e8b83", "01-folder.png"),
    # The promise runs on a photo instead of an icon: the author in 2005.
    "The promise": ("#6b7f99", PHOTO),
    "The staircase": ("#7f7a92", "03-up.png"),
    "The bill": ("#9a6f5c", "04-clock.png"),
    "5:40": ("#6f8a72", "05-home.png"),
    "The check that has to clear": ("#8a7a4f", "06-warning.png"),
    "Who pays the difference": ("#9c6f72", "07-users.png"),
    # The recording itself keeps the audio icon; the closing section gets the
    # multimedia icon, for playback / replay.
    "The record at stake": ("#5f7078", "08-audio.png"),
    "It's 2005 all over again": ("#7a6a86", "10-multimedia.png"),
    "Where this goes": ("#7a6a86", "09-next.png"),
}


def plate_html(heading):
    if heading not in PLATES:
        return ""
    colour, icon = PLATES[heading]
    if isinstance(icon, tuple) and icon[0] == "photo":
        _, src, alt = icon
        return (
            f'<div class="plate plate-photo" style="background:{colour}">'
            f'<img src="{html.escape(src)}" alt="{html.escape(alt)}" loading="lazy">'
            "</div>"
        )
    return (
        f'<div class="plate" style="background:{colour}">'
        f'<img src="assets/icons/{icon}" width="128" height="128" alt="">'
        "</div>"
    )


def markers(sup_inner, seen):
    """<sup>[18](#fn18),[19](#fn19)</sup> -> linked superscript numbers.

    The first marker for note 18 gets id ref18, later ones ref18-2, ref18-3...
    """
    links = []
    for n in re.findall(r"\[(\d+)\]\(#fn\d+\)", sup_inner):
        seen[n] = seen.get(n, 0) + 1
        ref = f"ref{n}" if seen[n] == 1 else f"ref{n}-{seen[n]}"
        links.append(f'<a href="#fn{n}" id="{ref}">{n}</a>')
    return f"<sup>{', '.join(links)}</sup>" if links else ""


def build_notes(md_text):
    """The markdown Notes section -> <li> items."""
    items = re.findall(
        r'^<a name="fn(\d+)"></a>\d+\. (.+)$', md_text.split("### Notes")[1], flags=re.M
    )
    if [int(n) for n, _ in items] != list(range(1, len(items) + 1)):
        raise SystemExit("notes are not numbered 1..n in order")
    out = []
    for n, text in items:
        inner = re.sub(r"^<p>|</p>$", "", md.markdown(text))
        out.append(
            f'<li id="fn{n}">{inner}&nbsp;'
            f'<a class="back" href="#ref{n}" aria-label="Back to text">\u2191</a></li>'
        )
    return "\n".join(out)


def build_body(md_text):
    """Essay markdown -> HTML. Notes are built separately."""
    body = md_text.split("### Notes")[0]
    body = re.sub(r"\n---\s*$", "", body.rstrip())
    # The masthead already carries the title; drop the essay's own H1.
    body = re.sub(r"\A#\s+.*?\n", "", body, count=1)

    # Protect footnote markers from the markdown pass.
    slots, seen_refs = [], {}

    def stash(m):
        slots.append(markers(m.group(1), seen_refs))
        return f"\x00MARK{len(slots) - 1}\x00"

    body = re.sub(r"<sup>(.*?)</sup>", stash, body, flags=re.S)

    out = md.markdown(body, extensions=["extra", "sane_lists"])

    for i, s in enumerate(slots):
        out = out.replace(f"\x00MARK{i}\x00", s)

    # A plate before every section heading, and one opening the essay.
    def put_plate(m):
        heading = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        heading = html.unescape(heading)
        return plate_html(heading) + m.group(0)

    out = re.sub(r"<h2[^>]*>(.*?)</h2>", put_plate, out, flags=re.S)
    out = plate_html("") + out

    unplated = [
        re.sub(r"<[^>]+>", "", h).strip()
        for h in re.findall(r"<h2[^>]*>(.*?)</h2>", out, flags=re.S)
    ]
    seen = set()
    for h in unplated:
        h = html.unescape(h)
        if h not in PLATES:
            print(f"  WARNING: no plate defined for section {h!r}")
        if h in seen:
            print(f"  WARNING: duplicate section heading {h!r} — both get the same plate")
        seen.add(h)
    return out


CSS = """
:root{
  --measure:48rem; --size:1.15rem;
  --paper:#fdfdfb; --ink:#16161a; --muted:#5c5c66; --rule:#d6d4cd;
  --link:#1a3fa0; --target:#fff3c4;
}
@media (prefers-color-scheme:dark){
  :root{
    --paper:#131316; --ink:#e6e5e1; --muted:#9a99a2; --rule:#33333a;
    --link:#8fb0ff; --target:#3a3420;
  }
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--paper); color:var(--ink);
  font:var(--size)/1.6 Charter,"Bitstream Charter",Georgia,"Times New Roman",serif;
}
.wrap{max-width:var(--measure); margin:0 auto; padding:0 1.5rem 4rem}
header{border-bottom:2px solid var(--ink); margin-bottom:2rem; padding:3rem 0 1rem}
h1{font-size:2.35rem; line-height:1.1; margin:0; font-weight:600}
h2{font-size:1.5rem; line-height:1.25; margin:3rem 0 1rem; font-weight:600}
p{margin:0 0 1.15rem}
strong{font-weight:600}
a{color:var(--link)}
blockquote{margin:1.6rem 0; padding-left:1.15rem; border-left:2px solid var(--ink); font-size:1rem}
blockquote p:last-child{margin-bottom:0}

.plate{
  display:flex; align-items:center; justify-content:center;
  height:11rem; margin:3.5rem 0 1.6rem
}
.plate:first-child{margin-top:0}
.plate img{width:128px; height:128px; display:block}
.plate-photo{height:auto}
.plate-photo img{width:100%; height:auto}
.plate + h2{margin-top:1.2rem}

sup{font-size:.7em; line-height:0; font-variant-numeric:lining-nums}
sup a{text-decoration:none; padding:.4em .1em}
sup a:hover{text-decoration:underline}

.notes{border-top:1px solid var(--rule); margin-top:3.5rem; font-size:.9rem; line-height:1.5}
.notes h2{font-size:1.2rem; margin:1.5rem 0 1rem}
.notes ol{margin:0; padding-left:2rem}
.notes li{margin-bottom:.6rem; overflow-wrap:break-word}
.notes .back{text-decoration:none; padding:0 .3em}
:target{background:var(--target); scroll-margin-top:4rem}

footer{margin-top:2.5rem; font-size:.8rem; color:var(--muted)}
@media (max-width:34rem){
  h1{font-size:1.85rem}
  .wrap{padding:0 1rem 3rem}
}
@media print{.back{display:none}}
"""

# A note can be cited several times. Point its back arrow at the marker the
# reader came from; without JS it goes to the first one.
JS = """
document.querySelectorAll('sup a').forEach(function(a){
  a.addEventListener('click', function(){
    document.querySelector(a.hash + ' .back').hash = a.id;
  });
});
"""


def main():
    text = ESSAY.read_text()
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>It's 2005 All Over Again</title>
<meta name="description" content="A doctor on AI scribes, billing, and what happened the last time we were promised an escape from the chart.">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">

<header>
  <h1>It&rsquo;s 2005 All Over Again</h1>
</header>

<article>
{build_body(text)}
</article>

<section class="notes">
<h2>Notes</h2>
<ol>
{build_notes(text)}
</ol>
</section>

<footer>
  <p>Icons: nuoveXT2 by Alexandre Moore, <a href="assets/icons/LGPL-3.txt">LGPL-3+</a>.</p>
</footer>

</div>
<script>{JS}</script>
</body>
</html>
"""
    OUT.write_text(page)
    print(f"wrote {OUT.relative_to(ROOT)}  ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
