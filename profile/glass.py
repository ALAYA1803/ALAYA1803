"""Piezas compartidas de las tarjetas "liquid glass" del perfil de GitHub.

Todo el texto se convierte en trazos (paths) con HarfBuzz, así la tarjeta se ve
igual en cualquier navegador sin depender de fuentes externas.
"""
import base64
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")

# Paleta del portafolio (modo noche)
BG = "#0c0f25"
BG2 = "#11142b"
TEXT = "#eef0fa"
MUTED = "#a3a9c9"
AMBER = "#f6b058"
AMBER2 = "#ffd59a"
INDIGO = "#4b4fe0"
VIOLET = "#8a4fff"
TEAL = "#19a89c"
ROSE = "#e05a7a"
GREEN = "#3ddc97"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class Font:
    _cache = {}

    def __init__(self, name):
        path = os.path.join(FONT_DIR, name + ".ttf")
        data = open(path, "rb").read()
        self.face = hb.Face(hb.Blob(data))
        self.hbfont = hb.Font(self.face)
        self.tt = TTFont(path)
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        self.tag = "".join(ch for ch in name if ch.isalpha())[:1].lower() + name.split("-")[-1][:1]

    @classmethod
    def get(cls, name):
        if name not in cls._cache:
            cls._cache[name] = Font(name)
        return cls._cache[name]

    def _shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, {"kern": True, "liga": True})
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text, size, track=0.0):
        infos, pos = self._shape(text)
        s = size / self.upem
        return sum(p.x_advance for p in pos) * s + track * max(len(infos) - 1, 0)

    def glyph_id(self, name):
        """Registra el contorno del glifo una sola vez (en unidades de la fuente) y devuelve su id."""
        key = (self.tag, name)
        if key not in GLYPHS:
            pen = SVGPathPen(self.gs)
            self.gs[name].draw(pen)
            GLYPHS[key] = (f"{self.tag}_{len(GLYPHS)}", pen.getCommands())
        return GLYPHS[key]

    def uses(self, text, x, y, size, track=0.0, anchor="start"):
        """Devuelve los <use> del texto con la línea base en (x, y)."""
        if anchor != "start":
            w = self.width(text, size, track)
            x -= w if anchor == "end" else w / 2
        infos, pos = self._shape(text)
        s = size / self.upem
        out = []
        cx = x
        for info, p in zip(infos, pos):
            gid, d = self.glyph_id(self.order[info.codepoint])
            if d:
                out.append(f'<use href="#{gid}" xlink:href="#{gid}" transform="translate({cx + p.x_offset*s:.2f} {y - p.y_offset*s:.2f}) scale({s:.5f} {-s:.5f})"/>')
            cx += p.x_advance * s + track
        return "".join(out)


GLYPHS = {}


def glyph_defs():
    out = "".join(f'<path id="{gid}" d="{d}"/>' for gid, d in GLYPHS.values() if d)
    GLYPHS.clear()
    return out


def text(t, x, y, size, font="Hanken-500", fill=TEXT, track=0.0, anchor="start", extra=""):
    return f'<g fill="{fill}" {extra}>' + Font.get(font).uses(t, x, y, size, track, anchor) + "</g>"


def width(t, size, font="Hanken-500", track=0.0):
    return Font.get(font).width(t, size, track)


def wrap(t, size, maxw, font="Hanken-400"):
    words, lines, cur = t.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if cur and width(nxt, size, font) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = nxt
    if cur:
        lines.append(cur)
    return lines


def data_uri(path, mime=None):
    mime = mime or {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}[path.rsplit(".", 1)[1].lower()]
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


BASE_CSS = """
.drift1{animation:d1 19s ease-in-out infinite alternate}
.drift2{animation:d2 23s ease-in-out infinite alternate}
.drift3{animation:d3 17s ease-in-out infinite alternate}
.drift4{animation:d4 26s ease-in-out infinite alternate}
@keyframes d1{to{transform:translate(70px,40px) scale(1.12)}}
@keyframes d2{to{transform:translate(-80px,30px) scale(.9)}}
@keyframes d3{to{transform:translate(40px,-50px) scale(1.15)}}
@keyframes d4{to{transform:translate(-50px,-30px) scale(1.08)}}
.drift1,.drift2,.drift3,.drift4{transform-box:fill-box;transform-origin:center}
.shine{animation:shine 9s cubic-bezier(.45,0,.2,1) infinite}
@keyframes shine{0%,62%{transform:translateX(-120%)}100%{transform:translateX(220%)}}
.rise{animation:rise .9s cubic-bezier(.16,1,.3,1) both}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
.pulse{animation:pulse 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.45;transform:scale(1.7)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def svg(w, h, body, defs="", css="", title="", radius=26):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
        f"<title>{esc(title)}</title>"
        f"<style>{BASE_CSS}{css}</style>"
        f'<defs><clipPath id="card"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>{defs}{glyph_defs()}</defs>'
        f'<g clip-path="url(#card)">{body}</g>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{radius-.5}" fill="none" stroke="url(#cardRim)" stroke-width="1"/>'
        "</svg>"
    )


def aura_defs(blobs):
    """blobs = [(cx, cy, r, color, opacity)]. Degradados radiales: suaves sin filtros."""
    out = []
    for i, (_, _, _, c, o) in enumerate(blobs):
        out.append(
            f'<radialGradient id="ab{i}"><stop offset="0" stop-color="{c}" stop-opacity="{o}"/>'
            f'<stop offset=".55" stop-color="{c}" stop-opacity="{o*0.35:.3f}"/>'
            f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
        )
    out.append(
        '<linearGradient id="cardRim" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity=".14"/></linearGradient>'
        '<linearGradient id="glassFill" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".13"/><stop offset=".45" stop-color="#fff" stop-opacity=".05"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity=".07"/></linearGradient>'
        '<linearGradient id="glassRim" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".7"/><stop offset=".28" stop-color="#fff" stop-opacity=".12"/>'
        '<stop offset=".7" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity=".38"/></linearGradient>'
        '<linearGradient id="shineG" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".16"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="amberText" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{AMBER2}"/><stop offset=".55" stop-color="{AMBER}"/><stop offset="1" stop-color="#e98a3c"/></linearGradient>'
        '<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="18"/></filter>'
    )
    return "".join(out)


def aura(w, h, blobs, gid="aura"):
    cls = ["drift1", "drift2", "drift3", "drift4"]
    parts = [f'<rect width="{w}" height="{h}" fill="{BG}"/>']
    for i, (cx, cy, r, _, _) in enumerate(blobs):
        parts.append(f'<circle class="{cls[i % 4]}" cx="{cx}" cy="{cy}" r="{r}" fill="url(#ab{i})"/>')
    return f'<g id="{gid}">' + "".join(parts) + "</g>"


def glass(x, y, w, h, r, uid, aura_id="aura", shine=True, strength=1.0):
    """Panel de vidrio: refracta el aura (copia ampliada), brillo de borde y reflejo que pasa."""
    cx, cy = x + w / 2, y + h / 2
    k = 1.18
    clip = f'<clipPath id="gc{uid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
    body = [
        # sombra suave debajo
        f'<rect x="{x+10}" y="{y+18}" width="{w-20}" height="{h-8}" rx="{r}" fill="#02030c" opacity="{.55*strength:.2f}" filter="url(#soft)"/>',
        f'<g clip-path="url(#gc{uid})">',
        # refracción: el fondo se ve ampliado y más claro a través del vidrio
        f'<use href="#{aura_id}" xlink:href="#{aura_id}" transform="translate({cx:.1f} {cy:.1f}) scale({k}) translate({-cx:.1f} {-cy:.1f})" opacity=".9"/>',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#0d1030" opacity=".28"/>',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#glassFill)"/>',
    ]
    if shine:
        body.append(
            f'<g transform="translate({x} {y})"><rect class="shine" x="0" y="-20" width="{w*0.45:.0f}" height="{h+40}" '
            f'fill="url(#shineG)" transform="skewX(-18)"/></g>'
        )
    body.append("</g>")
    body.append(f'<rect x="{x+.5}" y="{y+.5}" width="{w-1}" height="{h-1}" rx="{r}" fill="none" stroke="url(#glassRim)" stroke-width="1.2"/>')
    # brillo especular fino en el borde superior
    body.append(
        f'<path d="M{x+r} {y+1.6} H{x+w-r}" stroke="#fff" stroke-opacity=".45" stroke-width="1" stroke-linecap="round"/>'
    )
    return clip, "".join(body)


def pill(x, y, label, size=13, font="Hanken-600", fill=TEXT, pad=14, h=30, dot=None, icon=None, bg_op=0.08):
    """Píldora pequeña de vidrio. Devuelve (svg, ancho)."""
    tw = width(label, size, font)
    extra = 0
    inner = ""
    if dot:
        inner += f'<circle cx="{x+pad+4}" cy="{y+h/2}" r="4" fill="{dot}"/><circle class="pulse" cx="{x+pad+4}" cy="{y+h/2}" r="4" fill="{dot}" opacity=".6"/>'
        extra = 16
    if icon:
        inner += icon(x + pad, y + (h - 16) / 2)
        extra = 22
    w = tw + pad * 2 + extra
    out = (
        f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="#fff" fill-opacity="{bg_op}" '
        f'stroke="#fff" stroke-opacity=".16"/>' + inner + text(label, x + pad + extra, y + h / 2 + size * 0.36, size, font, fill)
    )
    return out, w
