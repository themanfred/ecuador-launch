"""Build the self-contained essay HTML (figures embedded as data URIs).

Usage: python scripts/build_essay_html.py <output.html>
Markdown figure syntax: ![alt|caption](figures/name.png)
"""

import base64
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MD = ROOT / "docs/blog/ecuador_spaceport_aeon.md"


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    # [text](https://url) -> anchor (before bold/italic; urls carry no asterisks)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)",
               r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    return s


def img_b64(rel: str) -> str:
    p = ROOT / "docs/blog" / rel
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()


def build() -> str:
    lines = MD.read_text(encoding="utf-8").split("\n")
    out, in_p = [], []
    title = subtitle = byline = None

    def flush():
        nonlocal in_p
        if in_p:
            t = " ".join(in_p).strip()
            if t:
                out.append(f"<p>{t}</p>")
            in_p = []

    fig_re = re.compile(r"^!\[(.+?)\|(.+?)\]\((.+?)\)$")
    for ln in lines:
        m = fig_re.match(ln.strip())
        if m:
            flush()
            alt, cap, path = m.groups()
            out.append(
                f'<figure><img src="{img_b64(path)}" alt="{html.escape(alt)}">'
                f"<figcaption>{inline(cap)}</figcaption></figure>"
            )
            continue
        if ln.startswith("# ") and title is None:
            title = inline(ln[2:])
            continue
        if ln.startswith("## "):
            flush()
            out.append(f"<h2>{inline(ln[3:])}</h2>")
            continue
        if ln.startswith("**By ") and byline is None:
            byline = inline(ln.strip("*"))
            continue
        if ln.startswith("*") and subtitle is None and title and not ln.startswith("**"):
            subtitle = inline(ln.strip("*"))
            continue
        if ln.strip() == "---":
            flush()
            out.append("<hr>")
            continue
        if ln.startswith("> "):  # blockquote -> styled callout box
            flush()
            out.append(f'<div class="repo-callout">{inline(ln[2:].strip())}</div>')
            continue
        if ln.strip() == "":
            flush()
            continue
        in_p.append(inline(ln))
    flush()
    body = "\n".join(out)
    return f"""<title>The equator is not a business plan</title>
<style>
:root {{ --paper:#fdfdfb; --ink:#232a31; --muted:#6b7680; --line:#e3e6e2; --accent:#33627a; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --paper:#191f24; --ink:#e6e9e4; --muted:#98a4ad; --line:#333c43; --accent:#8fbcd4; }}
}}
:root[data-theme="dark"] {{ --paper:#191f24; --ink:#e6e9e4; --muted:#98a4ad; --line:#333c43; --accent:#8fbcd4; }}
:root[data-theme="light"] {{ --paper:#fdfdfb; --ink:#232a31; --muted:#6b7680; --line:#e3e6e2; --accent:#33627a; }}
body {{ background:var(--paper); color:var(--ink); margin:0;
  font:19px/1.72 Charter, Georgia, "Times New Roman", serif; }}
main {{ max-width:42rem; margin:0 auto; padding:4rem 1.4rem 6rem; }}
header {{ margin-bottom:3rem; }}
.kicker {{ font:600 .72rem/1 system-ui, sans-serif; letter-spacing:.16em; text-transform:uppercase; color:var(--accent); margin-bottom:1.2rem; }}
h1 {{ font-size:2.35rem; line-height:1.15; margin:0 0 1rem; font-weight:700; text-wrap:balance; }}
.sub {{ font-size:1.15rem; line-height:1.5; color:var(--muted); font-style:italic; margin:0 0 1.4rem; text-wrap:balance; }}
.byline {{ font:600 .8rem/1 system-ui, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:var(--ink); }}
h2 {{ font-size:1.35rem; margin:2.8rem 0 .2rem; font-weight:700; text-wrap:balance; }}
p {{ margin:1.1rem 0; }}
hr {{ border:0; border-top:1px solid var(--line); margin:2.6rem auto; width:38%; }}
figure {{ margin:2.2rem 0; }}
figure img {{ width:100%; height:auto; border-radius:4px; background:#fff; border:1px solid var(--line); }}
figcaption {{ font:0.82rem/1.55 system-ui, sans-serif; color:var(--muted); margin-top:.6rem; }}
a {{ color:var(--accent); text-underline-offset:2px; }}
main > p:last-of-type {{ font-size:.88rem; line-height:1.6; color:var(--muted); }}
.repo-callout {{ font:0.95rem/1.6 system-ui, sans-serif; background:color-mix(in srgb, var(--accent) 8%, transparent);
  border:1px solid var(--line); border-radius:8px; padding:1rem 1.2rem; margin:2.4rem 0; }}
.repo-callout a {{ font-weight:600; }}
</style>
<main>
<header>
  <div class="kicker">Essay &middot; Space &amp; Economics</div>
  <h1>{title}</h1>
  <p class="sub">{subtitle}</p>
  <div class="byline">{byline}</div>
</header>
{body}
</main>"""


if __name__ == "__main__":
    out_path = Path(sys.argv[1])
    out_path.write_text(build(), encoding="utf-8")
    print("wrote", out_path, out_path.stat().st_size, "bytes")
