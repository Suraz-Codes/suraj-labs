#!/usr/bin/env python3
"""
og_image.py - Generate Open Graph images (PNG, 1200x630) with no dependencies.

Uses only the standard library: zlib + struct for PNG encoding, and a minimal
TrueType glyph rasteriser for text. Pure Python, no Pillow, no npm.

Usage:
    python og_image.py                  # writes static/og-default.png
    python og_image.py --out x.png --title "..." --subtitle "..."
"""
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
W, H = 1200, 630

# ---------------------------------------------------------------- PNG writer


def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path, pixels, w, h):
    """pixels: bytearray of RGB rows, length w*h*3."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter type 0
        raw.extend(pixels[y * stride:(y + 1) * stride])

    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- TrueType

class Font:
    """Minimal TrueType parser: glyph outlines as quadratic curves, filled flat."""

    def __init__(self, path):
        with open(path, "rb") as f:
            self.data = f.read()
        self.tables = {}
        self._parse_dir()
        self._parse_head()
        self._parse_maxp()
        self._parse_loca()
        self._parse_glyf()
        self._parse_hmtx()
        self._parse_cmap()
        self.scale = 1.0 / self.units_per_em

    def _parse_dir(self):
        d = self.data
        num = struct.unpack(">H", d[4:6])[0]
        for i in range(num):
            off = 12 + i * 16
            tag = d[off:off + 4].decode("latin-1")
            toff, tlen = struct.unpack(">II", d[off + 8:off + 16])
            self.tables[tag] = (toff, tlen)

    def _table(self, tag):
        off, ln = self.tables[tag]
        return self.data[off:off + ln]

    def _parse_head(self):
        h = self._table("head")
        self.units_per_em = struct.unpack(">H", h[18:20])[0]
        self.index_to_loc = struct.unpack(">h", h[50:52])[0]

    def _parse_maxp(self):
        m = self._table("maxp")
        self.num_glyphs = struct.unpack(">H", m[4:6])[0]

    def _parse_loca(self):
        lo = self._table("loca")
        n = self.num_glyphs + 1
        if self.index_to_loc == 0:
            self.loca = [x * 2 for x in struct.unpack(">%dH" % n, lo[:n * 2])]
        else:
            self.loca = list(struct.unpack(">%dI" % n, lo[:n * 4]))

    def _parse_glyf(self):
        self.glyf = self._table("glyf")

    def _parse_hmtx(self):
        h = self._table("hmtx")
        self.advances = []
        for i in range(self.num_glyphs):
            if i * 4 + 2 <= len(h):
                self.advances.append(struct.unpack(">H", h[i * 4:i * 4 + 2])[0])
            else:
                self.advances.append(0)

    def _parse_cmap(self):
        c = self._table("cmap")
        n = struct.unpack(">H", c[2:4])[0]
        best = None
        for i in range(n):
            pid, eid, off = struct.unpack(">HHI", c[4 + i * 8:12 + i * 8])
            fmt = struct.unpack(">H", c[off:off + 2])[0]
            if fmt in (4, 12):
                best = (fmt, off)
                if fmt == 12:
                    break
        self.cmap = {}
        if not best:
            return
        fmt, off = best
        if fmt == 4:
            segx2 = struct.unpack(">H", c[off + 6:off + 8])[0]
            seg = segx2 // 2
            ends = struct.unpack(">%dH" % seg, c[off + 14:off + 14 + segx2])
            s_off = off + 16 + segx2
            starts = struct.unpack(">%dH" % seg, c[s_off:s_off + segx2])
            d_off = s_off + segx2
            deltas = struct.unpack(">%dh" % seg, c[d_off:d_off + segx2])
            r_off = d_off + segx2
            ranges = struct.unpack(">%dH" % seg, c[r_off:r_off + segx2])
            for i in range(seg):
                for ch in range(starts[i], min(ends[i], 0xFFFF) + 1):
                    if ranges[i] == 0:
                        g = (ch + deltas[i]) & 0xFFFF
                    else:
                        gi = r_off + i * 2 + ranges[i] + (ch - starts[i]) * 2
                        if gi + 2 > len(c):
                            continue
                        g = struct.unpack(">H", c[gi:gi + 2])[0]
                        if g:
                            g = (g + deltas[i]) & 0xFFFF
                    if g:
                        self.cmap[ch] = g
        else:
            ngroups = struct.unpack(">I", c[off + 12:off + 16])[0]
            for i in range(min(ngroups, 20000)):
                go = off + 16 + i * 12
                s, e, sg = struct.unpack(">III", c[go:go + 12])
                for ch in range(s, min(e, s + 2000) + 1):
                    self.cmap[ch] = sg + (ch - s)

    def glyph_contours(self, gid):
        """Return list of contours; each contour is a list of (x, y, on_curve)."""
        if gid + 1 >= len(self.loca):
            return []
        start, end = self.loca[gid], self.loca[gid + 1]
        if start >= end:
            return []
        g = self.glyf[start:end]
        ncont = struct.unpack(">h", g[0:2])[0]
        if ncont <= 0:
            return []
        endpts = struct.unpack(">%dH" % ncont, g[10:10 + ncont * 2])
        npts = endpts[-1] + 1
        p = 10 + ncont * 2
        ilen = struct.unpack(">H", g[p:p + 2])[0]
        p += 2 + ilen
        flags = []
        while len(flags) < npts:
            f = g[p]
            p += 1
            flags.append(f)
            if f & 8:
                r = g[p]
                p += 1
                flags.extend([f] * r)
        flags = flags[:npts]
        xs, v = [], 0
        for f in flags:
            if f & 2:
                dx = g[p]
                p += 1
                v += dx if (f & 16) else -dx
            elif not (f & 16):
                v += struct.unpack(">h", g[p:p + 2])[0]
                p += 2
            xs.append(v)
        ys, v = [], 0
        for f in flags:
            if f & 4:
                dy = g[p]
                p += 1
                v += dy if (f & 32) else -dy
            elif not (f & 32):
                v += struct.unpack(">h", g[p:p + 2])[0]
                p += 2
            ys.append(v)
        contours, s = [], 0
        for e in endpts:
            pts = [(xs[i], ys[i], bool(flags[i] & 1)) for i in range(s, e + 1)]
            contours.append(pts)
            s = e + 1
        return contours


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg=(255, 255, 255)):
        self.w, self.h = w, h
        self.px = bytearray()
        for _ in range(w * h):
            self.px.extend(bg)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = rgb[0]
            self.px[i + 1] = rgb[1]
            self.px[i + 2] = rgb[2]

    def blend(self, x, y, rgb, a):
        if not (0 <= x < self.w and 0 <= y < self.h) or a <= 0:
            return
        a = min(1.0, a)
        i = (y * self.w + x) * 3
        self.px[i] = int(self.px[i] * (1 - a) + rgb[0] * a)
        self.px[i + 1] = int(self.px[i + 1] * (1 - a) + rgb[1] * a)
        self.px[i + 2] = int(self.px[i + 2] * (1 - a) + rgb[2] * a)

    def rect(self, x0, y0, x1, y1, rgb, a=1.0):
        x0, y1 = int(x0), int(y1)
        for y in range(int(y0), y1):
            for x in range(x0, x1):
                self.blend(x, y, rgb, a)

    def vgrad(self, y0, y1, c0, c1):
        for y in range(int(y0), int(y1)):
            t = (y - y0) / max(1, (y1 - y0 - 1))
            c = (int(c0[0] + (c1[0] - c0[0]) * t),
                 int(c0[1] + (c1[1] - c0[1]) * t),
                 int(c0[2] + (c1[2] - c0[2]) * t))
            self.rect(0, y, self.w, y + 1, c)

    def radial(self, cx, cy, radius, rgb, strength=0.5):
        for y in range(max(0, int(cy - radius)), min(self.h, int(cy + radius))):
            for x in range(max(0, int(cx - radius)), min(self.w, int(cx + radius))):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d < radius:
                    t = (1 - d / radius) ** 2
                    self.blend(x, y, rgb, t * strength)


# ---------------------------------------------------------------- text

def fill_polygon(cv, pts, rgb, alpha=1.0):
    """Even-odd scanline fill of a polygon given as [(x,y), ...]."""
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(cv.h - 1, int(max(ys)) + 1)
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                t = (yc - ay) / (by - ay)
                xs.append(ax + t * (bx - ax))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa, xb = xs[i], xs[i + 1]
            for x in range(max(0, int(xa)), min(cv.w, int(xb) + 1)):
                cv.blend(x, y, rgb, alpha)


def draw_glyph(cv, font, gid, ox, oy, size, rgb, alpha=1.0):
    """Render one glyph with its baseline at oy, left edge at ox."""
    contours = font.glyph_contours(gid)
    if not contours:
        return
    s = size * font.scale

    def to_px(p):
        return (ox + p[0] * s, oy - p[1] * s)

    polys = []
    for c in contours:
        # build on/off curve point list with implied midpoints
        pts = []
        for (x, y, on) in c:
            pts.append((x, y, on))
        # rotate so we start on an on-curve point
        start = next((i for i, p in enumerate(pts) if p[2]), None)
        if start is None:
            continue
        pts = pts[start:] + pts[:start]
        # expand implied midpoints
        exp = []
        m = len(pts)
        for i in range(m):
            x, y, on = pts[i]
            if on:
                exp.append((x, y, True))
            else:
                nx, ny, non = pts[(i + 1) % m]
                if non:
                    exp.append(((x + nx) / 2, (y + ny) / 2, True))
                else:
                    exp.append((x, y, False))
        # quadratic bezier segments
        segs = []
        i = 0
        cur = exp[0]
        i = 1
        while i <= len(exp):
            p = exp[i % len(exp)]
            if p[2]:
                segs.append((cur, p, None))
                cur = p
                i += 1
            else:
                nxt = exp[(i + 1) % len(exp)]
                segs.append((cur, p, nxt))
                cur = nxt
                i += 2
        # flatten
        poly = []
        for (a, b, c2) in segs:
            a2 = to_px((a[0], a[1]))
            if c2 is None:
                b2 = to_px((b[0], b[1]))
                poly.append(a2)
                poly.append(b2)
            else:
                b2 = to_px((b[0], b[1]))
                c2b = to_px((c2[0], c2[1]))
                for t in [k / 12.0 for k in range(13)]:
                    mt = 1 - t
                    px = mt * mt * a2[0] + 2 * mt * t * b2[0] + t * t * c2b[0]
                    py = mt * mt * a2[1] + 2 * mt * t * b2[1] + t * t * c2b[1]
                    poly.append((px, py))
        if len(poly) >= 3:
            polys.append(poly)
    for poly in polys:
        fill_polygon(cv, poly, rgb, alpha)


def text_width(font, text, size):
    total = 0
    for ch in text:
        gid = font.cmap.get(ord(ch), 0)
        total += font.advances[gid] if gid < len(font.advances) else 0
    return total * size * font.scale


def draw_text(cv, font, text, x, y, size, rgb, alpha=1.0, max_width=None):
    """Draw text with baseline at y. If max_width given, shrink size to fit."""
    if max_width:
        w = text_width(font, text, size)
        if w > max_width:
            size = max(8, int(size * max_width / w))
    cx = x
    for ch in text:
        gid = font.cmap.get(ord(ch), 0)
        if ch != " ":
            draw_glyph(cv, font, gid, cx, y, size, rgb, alpha)
        adv = font.advances[gid] if gid < len(font.advances) else 0
        cx += adv * size * font.scale
    return cx - x


def wrap_text(font, text, size, max_width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_width(font, trial, size) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- main

FONTS = {
    "bold": "C:/Windows/Fonts/arialbd.ttf",
    "regular": "C:/Windows/Fonts/arial.ttf",
}


def build(title, subtitle, kicker, out_path):
    bold = Font(FONTS["bold"])
    reg = Font(FONTS["regular"])

    cv = Canvas(W, H, (11, 13, 18))
    cv.vgrad(0, H, (14, 16, 24), (8, 9, 14))
    cv.radial(240, 90, 620, (99, 102, 241), 0.34)
    cv.radial(1010, 180, 540, (168, 85, 247), 0.22)

    # brand mark
    cv.rect(80, 74, 80 + 56, 74 + 56, (99, 102, 241))
    draw_text(cv, bold, "SL", 80 + 12, 74 + 40, 30, (255, 255, 255))

    draw_text(cv, bold, kicker, 156, 104, 22, (165, 180, 252))
    draw_text(cv, reg, "surajchaudhary.com.np", 156, 132, 17, (120, 128, 150))

    # title
    size = 66
    while text_width(bold, title, size) > W - 160 and size > 30:
        size -= 2
    lines = wrap_text(bold, title, size, W - 160)
    y = 250
    for ln in lines[:3]:
        draw_text(cv, bold, ln, 80, y, size, (255, 255, 255))
        y += int(size * 1.18)

    # accent underline
    cv.rect(80, y + 14, 80 + 92, y + 20, (99, 102, 241))
    y += 66

    if subtitle:
        ssize = 26
        while text_width(reg, subtitle, ssize) > W - 160 and ssize > 15:
            ssize -= 1
        for ln in wrap_text(reg, subtitle, ssize, W - 160)[:3]:
            draw_text(cv, reg, ln, 80, y, ssize, (154, 161, 180))
            y += int(ssize * 1.45)

    # footer bar
    cv.rect(0, H - 8, W, H, (99, 102, 241))
    draw_text(cv, reg, "AI tools, plugins and workflows worth your time", 80, H - 44, 19, (110, 118, 138))

    write_png(out_path, cv.px, cv.w, cv.h)
    return out_path


if __name__ == "__main__":
    args = sys.argv[1:]
    out = os.path.join(ROOT, "static", "og-default.png")
    title = "AI tools and plugins worth your time."
    subtitle = "Hand-tested notes on the tools I actually use."
    kicker = "Suraj Labs"
    i = 0
    while i < len(args):
        if args[i] == "--out":
            out = args[i + 1]
            i += 2
        elif args[i] == "--title":
            title = args[i + 1]
            i += 2
        elif args[i] == "--subtitle":
            subtitle = args[i + 1]
            i += 2
        elif args[i] == "--kicker":
            kicker = args[i + 1]
            i += 2
        else:
            i += 1
    p = build(title, subtitle, kicker, out)
    print("wrote %s (%d bytes)" % (p, os.path.getsize(p)))
