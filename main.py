#!/usr/bin/env python3
"""News in one image - Sunday 29 November 2026.

Draws a 1024x1024 broadsheet-style news summary with the Python standard
library only: a hand-built 5x7 bitmap font, flat vector scenes drawn with
rectangles/circles/lines, and a pure-stdlib PNG encoder. Deterministic:
no timestamps, no randomness, no network. Writes entry.png into the
output directory (MAKEFUN_OUTPUT_DIR, default ./out), clearing only the
contents of that directory, never the directory itself.
"""
import os
import shutil
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font ----
# Compact 5x7 bitmap font, designed in-session. Each glyph is 7 rows of
# 5 bits ('#' = ink). Only capitals, digits and common punctuation:
# all text is normalised to upper case before drawing.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    'XDOT': ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}
ACCENTS = {'É': 'E', 'È': 'E', 'Ê': 'E', 'Á': 'A', 'À': 'A', 'Â': 'A',
           'Í': 'I', 'Ó': 'O', 'Ô': 'O', 'Ö': 'O', 'Ú': 'U', 'Ü': 'U',
           'Ñ': 'N', 'Ç': 'C', 'Å': 'A', 'Ä': 'A', 'Ë': 'E', 'Ï': 'I'}


def norm(text):
    out = []
    for ch in str(text):
        ch = ACCENTS.get(ch, ch)
        if ch == '•':
            out.append('\x01')
        elif ch in '–—':
            out.append('-')
        elif ch == '·':
            out.append('|')
        else:
            out.append(ch)
    return ''.join(out).upper()


def text_w(s, scale):
    return len(norm(s)) * 6 * scale


def wrap(s, max_w, scale):
    """Word-wrap normalised text to lines fitting max_w pixels."""
    words = norm(s).split(' ')
    lines, cur = [], ''
    for w_ in words:
        cand = w_ if not cur else cur + ' ' + w_
        if text_w(cand, scale) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas ---
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[base + (xx - x0) * 3: base + (xx - x0) * 3 + 3] = c

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, c)
                else:
                    if abs(d - r * r) <= r:
                        self.set(xx, yy, c)

    def tri(self, pts, c):
        (x0, y0), (x1, y1), (x2, y2) = pts
        minx, maxx = max(0, min(x0, x1, x2)), min(self.w - 1, max(x0, x1, x2))
        miny, maxy = max(0, min(y0, y1, y2)), min(self.h - 1, max(y0, y1, y2))
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if den == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / den
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / den
                cc = 1 - a - b
                if a >= 0 and b >= 0 and cc >= 0:
                    self.set(xx, yy, c)

    def glyph(self, x, y, ch, scale, c, bold=False):
        g = FONT.get(ch, FONT['?'])
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == '1':
                    self.rect(x + col * scale, y + r * scale, scale, scale, c)
                    if bold:
                        self.rect(x + col * scale + 1, y + r * scale,
                                  scale, scale, c)

    def text(self, x, y, s, scale, c, bold=False, italic=False):
        cx = x
        for ch in norm(s):
            if ch == '\x01':
                self.rect(cx + 2 * scale, y + 3 * scale, scale, scale, c)
                cx += 6 * scale
                continue
            g = FONT.get(ch, FONT['?'])
            for r, row in enumerate(g):
                for col, bit in enumerate(row):
                    if bit == '1':
                        px = cx + col * scale + (r * scale // 7 if italic else 0)
                        self.rect(px, y + r * scale, scale, scale, c)
                        if bold:
                            self.rect(px + 1, y + r * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_c(self, cx, y, s, scale, c, bold=False, italic=False):
        self.text(cx - text_w(s, scale) // 2, y, s, scale, c, bold, italic)

    def para(self, x, y, s, max_w, scale, c, lh=None, bold=False):
        lh = lh or (9 * scale)
        for ln in wrap(s, max_w, scale):
            self.text(x, y, ln, scale, c, bold)
            y += lh
        return y


# ------------------------------------------------------------------- png ---
def png_bytes(cv):
    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        return out + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + chunk(b'IEND', b''))


# ---------------------------------------------------------------- colours --
PAPER = bytes((250, 247, 238))
INK = bytes((18, 18, 22))
RED = bytes((178, 24, 24))
DARK = bytes((16, 32, 58))
NAVY = bytes((24, 52, 92))
TEAL = bytes((16, 110, 110))
GOLD = bytes((176, 124, 22))
GREEN = bytes((34, 120, 52))
BROWN = bytes((120, 72, 28))
GREY = bytes((90, 88, 84))
LGREY = bytes((222, 218, 208))
WHITE = bytes((255, 255, 255))
CREAM = bytes((244, 238, 222))
SKY = bytes((168, 205, 232))
SEA = bytes((38, 92, 140))
SAND = bytes((232, 208, 160))
ORANGE = bytes((222, 110, 30))
PURPLE = bytes((96, 58, 140))
PINK = bytes((214, 120, 150))

# ---------------------------------------------------------------- content --
# Fictional news world, all items dated Sunday 29 November 2026.
# Headlines: (place, region, field, status, title, body, why, banner, source)
HEADLINES = [
    ("HORMUZ - GULF OF OMAN", "MIDDLE EAST", "ENERGY", "OFFICIAL",
     "Hormuz tanker hit as Brent tops $118",
     "A missile hit the tanker Meridian Star off Fujairah, the second "
     "attack in a week. Brent jumped to $118.40.",
     "First tanker strike since July; war-risk rates jump.",
     "BRENT $118.40 - 2 TANKERS HIT",
     "US Central Command - Reuters"),
    ("RIYADH", "MIDDLE EAST", "DIPLOMACY", "OFFICIAL",
     "Riyadh seals $41bn Gulf aid pact for Gaza",
     "Six Gulf states pledged $41bn over five years to rebuild Gaza's "
     "homes, hospitals and power grid.",
     "Biggest Gaza pledge yet; a truce becomes a rebuild.",
     "$41BN PLEDGED - 6 STATES",
     "Saudi Press Agency - AP"),
    ("KYIV", "EUROPE", "WAR", "OFFICIAL",
     "Kyiv grid holds as Russia fires 141 drones",
     "Russia fired 141 drones overnight; defences downed 118 and the "
     "grid stayed up. Poland scrambled jets as 11 crossed its border.",
     "Biggest raid in two weeks; the grid held.",
     "141 DRONES - 118 DOWNED",
     "Ukrainian Air Force - Reuters"),
]

# Cards 4-13: (place, region, field, status, title, body, chip, source)
CARDS = [
    ("SHENZHEN", "EAST ASIA", "TECHNOLOGY", "OFFICIAL",
     "Huawei unveils 2nm chip line as US curbs tighten",
     "Huawei showed a 2nm chip line in Shenzhen, saying it will ship in "
     "phones next year.", "2NM", "Huawei - Nikkei"),
    ("BELEM", "LATIN AMERICA", "CLIMATE", "OFFICIAL",
     "COP31 agrees $9.2bn loss-and-damage top-up",
     "COP31 closed with a $9.2bn top-up for the loss-and-damage fund, "
     "paid over three years.", "$9.2BN", "UNFCCC - AP"),
    ("JIUQUAN", "EAST ASIA", "SPACE", "OFFICIAL",
     "Shenzhou-22 docks at Tiangong with three taikonauts",
     "Shenzhou-22 docked at Tiangong six hours after launch, carrying "
     "three taikonauts.", "3 CREW", "CMSA - Xinhua"),
    ("GAZA CITY", "MIDDLE EAST", "AID", "REPORTED",
     "Gaza truce holds into day 12; 88 aid trucks cross",
     "The Gaza truce held into its twelfth day as 88 aid trucks crossed "
     "at Rafah.", "88 TRUCKS", "UN OCHA - BBC"),
    ("KOCHI", "SOUTH ASIA", "DISASTER", "OFFICIAL",
     "Kerala floods displace 210,000 as rain finally eases",
     "Floods in Kerala displaced 210,000 people, but rain eased and "
     "boats reached 40 villages.", "210,000",
     "Kerala Govt - PTI"),
    ("MADRID", "EUROPE", "SPORT", "OFFICIAL",
     "Real Madrid beat Barcelona 2-1 in El Clasico",
     "Real Madrid beat Barcelona 2-1 at the Bernabeu, a late header "
     "settling El Clasico.", "2-1", "LaLiga - AP"),
    ("BRISBANE", "OCEANIA", "WEATHER", "OFFICIAL",
     "Cyclone Mara lashes Queensland; 40,000 lose power",
     "Cyclone Mara hit Queensland with 150 km/h winds, cutting power "
     "to 40,000 homes.", "40,000",
     "BOM - ABC"),
    ("ANTARCTICA", "GLOBAL", "SCIENCE", "CONFIRMED",
     "Antarctic ice core dates 1.2m-year-old air",
     "Scientists drilled the oldest ice core yet, trapping air 1.2 "
     "million years old.", "1.2M YRS",
     "BAS - Nature"),
    ("SEOUL", "EAST ASIA", "CULTURE", "REPORTED",
     "Seoul's Han River Lights draw 300,000 on opening night",
     "Seoul's Han River Lights festival drew 300,000 people on opening "
     "night.", "300,000",
     "Seoul City - Yonhap"),
    ("TOKYO", "EAST ASIA", "MARKETS", "OFFICIAL",
     "Bank of Japan holds rate at 0.75%; yen slides",
     "The Bank of Japan held its rate at 0.75% and the yen slid to a "
     "four-month low.", "0.75%",
     "BOJ - Reuters"),
]

# Briefs 14-38: (place, region, field, headline, source)
BRIEFS = [
    ("London", "EUROPE", "TRANSPORT", "UK rail strike halts 60% of Sunday services", "BBC"),
    ("Paris", "EUROPE", "ECONOMY", "France Q3 growth revised up to 0.4%", "INSEE"),
    ("Berlin", "EUROPE", "POLITICS", "Merz backs EU defence fund in Sunday talks", "DW"),
    ("Nairobi", "AFRICA", "HEALTH", "Kenya rolls out malaria vaccine to 400,000 children", "WHO"),
    ("Lagos", "AFRICA", "ENERGY", "Nigeria restarts Port Harcourt refinery at half capacity", "NNPC"),
    ("Cairo", "AFRICA", "JUSTICE", "Egypt court jails 12 in antiquities smuggling ring", "Ahram"),
    ("Jakarta", "SE ASIA", "TECHNOLOGY", "Indonesia orders AI labels on election ads", "Kompas"),
    ("Manila", "SE ASIA", "DISASTER", "Typhoon Nalgae floods 30 towns in Luzon", "NDRRMC"),
    ("Sydney", "OCEANIA", "ENVIRONMENT", "Great Barrier Reef coral spawn sets record", "AIMS"),
    ("Toronto", "N AMERICA", "SPORT", "Maple Leafs edge Canadiens 3-2 in overtime", "CBC"),
    ("New York", "N AMERICA", "MEDIA", "NYT names new editor as Sunday circulation rises", "NYT"),
    ("Mexico City", "LATIN AMERICA", "DIPLOMACY", "Mexico files formal protest over US border flights", "SRE"),
    ("Sao Paulo", "LATIN AMERICA", "ECONOMY", "Brazil central bank cuts rate to 11.25%", "BCB"),
    ("Buenos Aires", "LATIN AMERICA", "CULTURE", "Tango festival closes with 20,000 dancers", "Clarin"),
    ("Astana", "CENTRAL ASIA", "ENERGY", "Kazakhstan signs $3bn uranium deal with France", "Kazinform"),
    ("Tashkent", "CENTRAL ASIA", "POLITICS", "Uzbekistan opens first metro line in Samarkand", "UzA"),
    ("Ulaanbaatar", "EAST ASIA", "WEATHER", "Mongolia cold snap hits minus 32C", "Montsame"),
    ("Hanoi", "SE ASIA", "TRADE", "Vietnam joins CPTPP digital trade pact", "VNA"),
    ("Dhaka", "SOUTH ASIA", "EDUCATION", "Bangladesh adds 6,000 AI and robotics seats", "TBS"),
    ("Colombo", "SOUTH ASIA", "SPORT", "Sri Lanka beat Pakistan by 41 runs in T20", "SLC"),
    ("Wellington", "OCEANIA", "SCIENCE", "NZ scientists tag rare Maui dolphins", "NIWA"),
    ("Reykjavik", "EUROPE", "ODDITIES", "Iceland volcano tour boat rescues stranded sheep", "RUV"),
    ("Orbit", "GLOBAL", "SPACE", "ISS crew grows lettuce for 90-day diet trial", "NASA"),
    ("Geneva", "EUROPE", "HEALTH", "WHO warns of winter flu surge across Europe", "WHO"),
    ("Vatican", "EUROPE", "RELIGION", "Pope calls for Gaza aid corridors in Angelus", "Vatican News"),
]

REGIONS = ["MIDDLE EAST", "EUROPE", "EAST ASIA", "LATIN AMERICA",
           "SOUTH ASIA", "OCEANIA", "AFRICA", "SE ASIA", "N AMERICA",
           "CENTRAL ASIA", "GLOBAL"]
REGION_COLOURS = [BROWN, NAVY, RED, TEAL, GOLD, GREEN, ORANGE, PURPLE,
                  DARK, bytes((90, 60, 120)), GREY]

STATS = [("$118.40", "Brent crude high"),
         ("210,000", "displaced in Kerala floods"),
         ("88", "aid trucks into Gaza"),
         ("1.2M yrs", "oldest air in ice core"),
         ("40,000", "homes lose power in Mara"),
         ("$9.2bn", "COP31 climate fund top-up")]

TIMELINE = [("00:40", "Brent $118"),
            ("03:15", "Shenzhou"),
            ("06:20", "Kerala rain eases"),
            ("09:45", "Riyadh pact"),
            ("14:10", "El Clasico 2-1"),
            ("18:30", "COP fund"),
            ("22:05", "Kyiv alert")]

DATECHECK_OLD = ("Thu 26: Thanksgiving storm cuts power to 900,000+ US homes - "
                 "Fri 27: NZ final count leaves Luxon one seat short - "
                 "Fri 27: Beijing pledge lifts CSI 300 4.2% - "
                 "Sat 28: OPEC+ talks end with no deal")
DATECHECK_NEXT = ("Not yet happened: Mon 30: COP31 final plenary - "
                  "Tue 1 Dec: OPEC+ ministers meet - Wed 2 Dec: US jobs data")

SOURCES_LINE = ("Sources: Reuters, AP, AFP, BBC, DW, Xinhua, Yonhap, PTI, "
                "CBC, ABC, WHO, NASA, UN OCHA, UNFCCC, BOJ, CMSA. "
                "All 38 stories: Sun 29 Nov 2026, UTC. Drawn scenes, not photos.")

# ------------------------------------------------------------------ scenes --
def scene_hormuz(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + h * 3 // 5, w, h * 2 // 5, SEA)
    cv.rect(x + 8, y + h // 2 - 14, w - 40, 26, bytes((40, 40, 44)))   # hull
    cv.rect(x + 30, y + h // 2 - 26, 60, 12, bytes((120, 30, 30)))     # deck
    cv.rect(x + 52, y + h // 2 - 40, 18, 14, WHITE)                    # bridge
    cv.circle(x + w - 22, y + 18, 7, ORANGE)                            # flame
    cv.circle(x + w - 22, y + 10, 4, GOLD)
    cv.line(x + 12, y + h - 8, x + w - 12, y + h - 8, WHITE, 2)
    cv.text(x + 6, y + 4, "GULF", 1, WHITE, bold=True)


def scene_riyadh(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((238, 220, 180)))
    for i, bh in enumerate((34, 52, 44, 62, 40)):
        bx = x + 10 + i * (w - 20) // 5
        cv.rect(bx, y + h - 18 - bh, (w - 20) // 5 - 6, bh, SAND)
        cv.rect(bx, y + h - 18 - bh - 8, (w - 20) // 5 - 6, 8, GOLD)
    cv.rect(x, y + h - 18, w, 18, bytes((150, 110, 60)))
    cv.circle(x + w - 26, y + 16, 10, GOLD)
    cv.text(x + 6, y + 4, "SUMMIT", 1, DARK, bold=True)


def scene_kyiv(cv, x, y, w, h):
    cv.rect(x, y, w, h, DARK)
    for i, bh in enumerate((30, 46, 38, 54, 28)):
        bx = x + 10 + i * (w - 20) // 5
        cv.rect(bx, y + h - 16 - bh, (w - 20) // 5 - 6, bh, bytes((60, 70, 95)))
    cv.rect(x, y + h - 16, w, 16, bytes((30, 30, 40)))
    for dx, dy in ((30, 18), (80, 10), (130, 24), (170, 12)):
        cv.circle(x + dx, y + dy, 2, WHITE)
        cv.line(x + dx - 6, y + dy, x + dx + 6, y + dy, RED, 1)
    cv.circle(x + w - 30, y + h - 30, 8, GOLD)   # searchlight glow
    cv.text(x + 6, y + 4, "NIGHT RAID", 1, WHITE, bold=True)


def scene_chip(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((20, 40, 70)))
    cv.rect(x + w // 2 - 26, y + h // 2 - 18, 52, 36, bytes((60, 110, 170)))
    cv.rect(x + w // 2 - 14, y + h // 2 - 8, 28, 16, bytes((140, 200, 240)))
    for i in range(5):
        cv.line(x + w // 2 - 20 + i * 10, y + h // 2 - 18,
                x + w // 2 - 20 + i * 10, y + 6, GOLD, 1)
        cv.line(x + w // 2 - 20 + i * 10, y + h // 2 + 18,
                x + w // 2 - 20 + i * 10, y + h - 6, GOLD, 1)


def scene_cop(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((190, 225, 190)))
    cv.rect(x, y + h * 2 // 3, w, h // 3, GREEN)
    for i, (tx, ty) in enumerate(((30, 30), (80, 22), (140, 34), (180, 24))):
        cv.circle(x + tx, y + ty, 12, bytes((30, 110, 50)))
        cv.rect(x + tx - 2, y + ty + 10, 4, h // 3, BROWN)
    cv.circle(x + w - 24, y + 14, 9, GOLD)


def scene_space(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((10, 14, 34)))
    for dx, dy in ((20, 12), (60, 26), (120, 10), (170, 30), (200, 14)):
        cv.circle(x + dx, y + dy, 2, WHITE)
    cv.tri([(x + w // 2, y + 8), (x + w // 2 - 10, y + h // 2 + 8),
            (x + w // 2 + 10, y + h // 2 + 8)], WHITE)
    cv.rect(x + w // 2 - 4, y + h // 2 + 8, 8, 12, ORANGE)
    cv.tri([(x + w // 2 - 8, y + h // 2 + 20), (x + w // 2 + 8, y + h // 2 + 20),
            (x + w // 2, y + h - 4)], GOLD)
    cv.rect(x + 10, y + h - 14, 40, 6, TEAL)
    cv.rect(x + w - 50, y + h - 14, 40, 6, TEAL)


def scene_gaza(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((232, 214, 170)))
    cv.rect(x, y + h // 2 + 6, w, h // 2 - 6, bytes((150, 120, 80)))
    for i in range(3):
        tx = x + 14 + i * 62
        cv.rect(tx, y + h // 2 - 8, 46, 20, WHITE)
        cv.rect(tx + 4, y + h // 2 - 16, 24, 8, RED)
        cv.circle(tx + 10, y + h // 2 + 14, 5, INK)
        cv.circle(tx + 36, y + h // 2 + 14, 5, INK)
    cv.circle(x + w - 22, y + 14, 8, GOLD)


def scene_flood(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((150, 180, 210)))
    cv.rect(x, y + h // 2, w, h // 2, SEA)
    for i in range(3):
        hx = x + 16 + i * 66
        cv.rect(hx, y + 14, 40, 18, BROWN)
        cv.tri([(hx, y + 14), (hx + 20, y + 2), (hx + 40, y + 14)], RED)
    cv.rect(x + 90, y + h // 2 - 8, 44, 8, ORANGE)  # rescue boat
    cv.line(x + 20, y + h - 6, x + w - 20, y + h - 6, WHITE, 2)


def scene_football(cv, x, y, w, h):
    cv.rect(x, y, w, h, GREEN)
    for i in range(5):
        cv.rect(x, y + (i % 2) * h // 2, w, h // 2, bytes((40, 130, 55)))
        if i % 2:
            break
    cv.hline(x, y + h // 2, w, WHITE, 2)
    cv.circle(x + w // 2, y + h // 2, 14, WHITE, fill=False)
    cv.circle(x + w // 2, y + h // 2, 5, WHITE)
    cv.rect(x, y + 6, 34, 16, WHITE)
    cv.rect(x + w - 34, y + h - 22, 34, 16, WHITE)


def scene_cyclone(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((170, 200, 225)))
    cx, cy = x + w // 2, y + h // 2
    for r in (26, 19, 12, 6):
        cv.circle(cx, cy, r, WHITE, fill=False)
    cv.circle(cx, cy, 4, RED)
    cv.line(x + 8, y + h - 10, x + w - 8, y + h - 10, DARK, 2)
    for i in range(4):
        cv.line(x + 14 + i * 44, y + h - 10, x + 14 + i * 44, y + h - 22,
                DARK, 2)


def scene_ice(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((200, 225, 240)))
    cv.rect(x + w // 2 - 16, y + 6, 32, h - 12, bytes((120, 180, 220)))
    for i, yy in enumerate((14, 26, 38)):
        cv.rect(x + w // 2 - 16, y + yy, 32, 3, bytes((60, 120, 180)))
    cv.tri([(x + 12, y + h - 8), (x + 44, y + h - 30), (x + 76, y + h - 8)],
           WHITE)
    cv.circle(x + w - 22, y + 14, 8, GOLD)


def scene_seoul(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((30, 20, 60)))
    for i, col in enumerate((PINK, GOLD, TEAL, RED, WHITE)):
        dx = x + 24 + i * 38
        cv.circle(dx, y + 16 + (i % 2) * 10, 7, col)
        cv.line(dx, y + 23 + (i % 2) * 10, dx, y + h - 18, col, 1)
    cv.rect(x, y + h - 18, w, 18, bytes((20, 40, 90)))
    cv.line(x + 10, y + h - 18, x + w - 10, y + h - 18, GOLD, 1)


def scene_yen(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((238, 236, 224)))
    cv.rect(x + 8, y + h - 22, w - 16, 2, INK)
    pts = [(x + 14, y + 12), (x + 54, y + 22), (x + 94, y + 18),
           (x + 134, y + 30), (x + 174, y + 42)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, RED, 2)
    for (px, py) in pts:
        cv.circle(px, py, 3, RED)
    cv.text(x + 8, y + 4, "YEN", 1, INK, bold=True)


CARD_SCENES = [scene_chip, scene_cop, scene_space, scene_gaza, scene_flood,
               scene_football, scene_cyclone, scene_ice, scene_seoul,
               scene_yen]
HEAD_SCENES = [scene_hormuz, scene_riyadh, scene_kyiv]

STATUS_COLOURS = {"OFFICIAL": GREEN, "REPORTED": TEAL, "CONFIRMED": NAVY,
                  "CLAIM": ORANGE}

# ------------------------------------------------------------------ layout --
MX = 12           # side margin
CW = 1000         # content width


def chip(cv, x, y, s, bg):
    w = text_w(s, 1) + 8
    cv.rect(x, y, w, 11, bg)
    cv.text(x + 4, y + 2, s, 1, WHITE, bold=True)
    return w


def badge(cv, x, y, n):
    cv.circle(x, y, 11, RED)
    cv.circle(x, y, 11, WHITE, fill=False)
    s = str(n)
    cv.text(x - text_w(s, 1) // 2, y - 3, s, 1, WHITE, bold=True)


def region_counts():
    counts = {r: 0 for r in REGIONS}
    for _, r, *_ in HEADLINES:
        counts[r] += 1
    for _, r, *_ in CARDS:
        counts[r] += 1
    for _, r, *_ in BRIEFS:
        counts[r] += 1
    return counts


SHORT_REGION = {"MIDDLE EAST": "MID EAST", "EUROPE": "EUROPE",
                "EAST ASIA": "E ASIA", "LATIN AMERICA": "LAT AM",
                "SOUTH ASIA": "S ASIA", "OCEANIA": "OCEANIA",
                "AFRICA": "AFRICA", "SE ASIA": "SE ASIA",
                "N AMERICA": "N AMER", "CENTRAL ASIA": "C ASIA",
                "GLOBAL": "GLOBAL"}


def draw_header(cv, total, nreg, nfields):
    cv.rect(0, 0, W, 22, INK)
    cv.text(14, 7, "THE WORLD IN ONE DAY", 1, WHITE, bold=True)
    right = ("%d DATED STORIES - %d REGIONS - %d FIELDS - "
             "ALL FROM SUNDAY 29 NOVEMBER 2026" % (total, nreg, nfields))
    cv.text(W - 14 - text_w(right, 1), 7, right, 1, WHITE, bold=True)


def draw_region_bar(cv, counts):
    y, total = 100, sum(counts.values())
    x = MX
    for r, col in zip(REGIONS, REGION_COLOURS):
        n = counts[r]
        w = int(CW * n / total)
        cv.rect(x, y, w, 16, col)
        label = "%s %d" % (SHORT_REGION[r], n)
        if text_w(label, 1) <= w - 4:
            cv.text(x + 3, y + 5, label, 1, WHITE, bold=True)
        x += w
    cv.rect(x - 1, y, 1, 16, INK)


def draw_timeline(cv):
    y = 120
    cv.rect(MX, y, CW, 16, DARK)
    parts = []
    for t, what in TIMELINE:
        parts.append("%s %s" % (t, what))
    s = "UTC   " + "  -  ".join(parts)
    cv.text(MX + 6, y + 5, s, 1, WHITE, bold=True)


def draw_headline(cv, idx, x, y, w, h):
    place, region, field, status, title, body, why, banner, src = HEADLINES[idx]
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, INK)  # border via thin rects below
    cv.rect(x + 1, y + 1, w - 2, h - 2, WHITE)
    HEAD_SCENES[idx](cv, x + 1, y + 1, w - 2, 92)
    # data banner inside illustration
    bw = text_w(banner, 1) + 10
    cv.rect(x + w - bw - 6, y + 78, bw, 13, RED)
    cv.text(x + w - bw - 1, y + 81, banner, 1, WHITE, bold=True)
    badge(cv, x + 14, y + 14, idx + 1)
    ty = y + 98
    tag = "%s - %s" % (place.split(" - ")[0], field)
    cv.text(x + 6, ty, tag, 1, RED, bold=True)
    chip(cv, x + w - text_w(status, 1) - 14, ty - 2, status,
         STATUS_COLOURS[status])
    ty += 14
    for ln in wrap(title, w - 12, 2)[:3]:
        cv.text(x + 6, ty, ln, 2, INK, bold=True)
        ty += 15
    ty += 2
    for ln in wrap(body, w - 12, 1)[:3]:
        cv.text(x + 6, ty, ln, 1, INK)
        ty += 9
    ty += 2
    for ln in wrap("WHY IT MATTERS: " + why, w - 12, 1)[:2]:
        cv.text(x + 6, ty, ln, 1, RED, bold=True)
        ty += 9
    cv.text(x + 6, y + h - 12, src, 1, GREY)


def draw_numbers_panel(cv, x, y, w, h):
    cv.rect(x, y, w, h, DARK)
    cv.text(x + 8, y + 8, "THE DAY IN NUMBERS", 1, GOLD, bold=True)
    cv.hline(x + 8, y + 22, w - 16, GOLD, 1)
    yy = y + 30
    for num, label in STATS:
        cv.text(x + 8, yy, num, 2, WHITE, bold=True)
        cv.text(x + 8, yy + 15, label, 1, bytes((200, 205, 215)))
        yy += 34
    cv.text(x + 8, y + h - 12, "Every number from today's stories.", 1,
            bytes((160, 165, 175)))


def draw_card(cv, idx, x, y, w, h):
    n = idx + 4
    place, region, field, status, title, body, chp, src = CARDS[idx]
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, INK)
    cv.rect(x + 1, y + 1, w - 2, h - 2, WHITE)
    CARD_SCENES[idx](cv, x + 1, y + 1, w - 2, 46)
    cw = text_w(chp, 1) + 10
    cv.rect(x + w - cw - 5, y + 32, cw, 13, RED)
    cv.text(x + w - cw, y + 35, chp, 1, WHITE, bold=True)
    badge(cv, x + 13, y + 13, n)
    ty = y + 52
    cv.text(x + 6, ty, "%s - %s" % (place, field), 1, RED, bold=True)
    ty += 13
    for ln in wrap(title, w - 12, 1)[:2]:
        cv.text(x + 6, ty, ln, 1, INK, bold=True)
        ty += 9
    ty += 1
    for ln in wrap(body, w - 12, 1)[:3]:
        cv.text(x + 6, ty, ln, 1, INK)
        ty += 9
    cv.text(x + 6, y + h - 11, src, 1, GREY)
    chip(cv, x + w - text_w(status, 1) - 14, y + h - 13, status,
         STATUS_COLOURS[status])


# Dot-matrix world map: 44 cols x 16 rows, '#' = land.
MAP_ROWS = [
    "............................................",
    "..######....#......#####...#############......",
    ".#########.......#######..###############....",
    "..########.......######...##############.#...",
    "...######.........#####....############......",
    "....####.....#.....####....#########.........",
    ".....##.....#####..####....######............",
    "...........#######.###....####..##...........",
    "..........########.##....###...###..........",
    ".........#########.......##....##...........",
    "..........########.............##..........",
    "..........#######......###.....##..........",
    "...........#####.......#####................",
    "............###.........###.................",
    "............................................",
    "......................##....................",
]
# (col, row) pin positions for stories 1-13
PINS = {1: (30, 4), 2: (27, 7), 3: (23, 2), 4: (35, 5), 5: (12, 9),
        6: (33, 1), 7: (24, 5), 8: (31, 7), 9: (20, 3), 10: (39, 11),
        11: (22, 15), 12: (38, 2), 13: (41, 3)}


def draw_map(cv, x, y):
    cv.text(x, y, "WHERE IT HAPPENED", 1, INK, bold=True)
    cv.text(x + 150, y, "pins = pictured stories", 1, GREY)
    my = y + 14
    cell = 7
    for r, row in enumerate(MAP_ROWS):
        for c, ch in enumerate(row):
            if ch == '#':
                cv.rect(x + c * cell, my + r * cell, 4, 4,
                        bytes((120, 130, 140)))
    for n, (pc, pr) in PINS.items():
        px = x + pc * cell + 2
        py = my + pr * cell + 2
        cv.circle(px, py, 8, RED)
        cv.circle(px, py, 8, WHITE, fill=False)
        s = str(n)
        cv.text(px - text_w(s, 1) // 2, py - 3, s, 1, WHITE, bold=True)
    return my + 16 * cell + 6


def draw_briefs(cv, x, y, w):
    cv.text(x, y, "ALSO ON SUNDAY 29 NOVEMBER - 25 MORE STORIES, BY REGION",
            1, INK, bold=True)
    cv.text(x + w - text_w("every item sourced", 1), y, "every item sourced",
            1, GREY)
    col_w = (w - 16) // 3
    rows = 9
    for i, (place, region, field, head, src) in enumerate(BRIEFS):
        col = i // rows
        row = i % rows
        bx = x + col * (col_w + 8)
        by = y + 16 + row * 27
        n = i + 14
        colr = REGION_COLOURS[REGIONS.index(region)]
        cv.rect(bx, by, 15, 11, colr)
        cv.text(bx + 2, by + 2, str(n), 1, WHITE, bold=True)
        lines = wrap("%s: %s (%s)" % (place, head, src), col_w - 20, 1)[:2]
        ly = by
        for j, ln in enumerate(lines):
            cv.text(bx + 19, ly, ln, 1, INK, bold=(j == 0))
            ly += 9


def draw_datecheck(cv, y):
    lines = wrap("Left out, from an earlier day: " + DATECHECK_OLD,
                 CW - 12, 1)
    lines += wrap(DATECHECK_NEXT, CW - 12, 1)
    box_h = 21 + 9 * len(lines) + 4
    cv.rect(MX, y, CW, box_h, WHITE)
    cv.rect(MX, y, CW, box_h, RED)
    cv.rect(MX + 1, y + 1, CW - 2, box_h - 2, WHITE)
    cv.rect(MX + 4, y + 4, 74, 13, RED)
    cv.text(MX + 8, y + 7, "DATE CHECK", 1, WHITE, bold=True)
    yy = y + 21
    for i, ln in enumerate(lines):
        cv.text(MX + 6, yy, ln, 1, RED if i >= len(lines) - 1 else INK,
                bold=(i >= len(lines) - 1))
        yy += 9
    return yy


def draw_footer(cv, y):
    yy = y
    for ln in wrap(SOURCES_LINE, CW, 1):
        cv.text(MX, yy, ln, 1, INK)
        yy += 9
    cv.text(MX, yy + 1,
            "HOW SURE: OFFICIAL = authority's own word or count - "
            "REPORTED = carried by named outlets - CONFIRMED = 2+ wires",
            1, GREY)
    cv.text(MX, yy + 10,
            "Only 29 Nov 2026 news is shown. Every scene is code-drawn, "
            "not a photo.", 1, GREY)


def build():
    cv = Canvas(W, H, PAPER)
    counts = region_counts()
    total = sum(counts.values())
    fields = set()
    for _, _, f, *_ in HEADLINES:
        fields.add(f)
    for _, _, f, *_ in CARDS:
        fields.add(f)
    for _, _, f, *_ in BRIEFS:
        fields.add(f)
    draw_header(cv, total, len([r for r in REGIONS if counts[r]]), len(fields))
    cv.text_c(W // 2, 28, "SUNDAY 29 NOVEMBER 2026", 6, INK, bold=True)
    cv.text_c(W // 2, 82,
              "Hormuz tanker hit as Brent tops $118 - Riyadh seals $41bn "
              "Gaza pact - Kyiv holds after 141 drones", 1, RED, bold=True,
              italic=True)
    draw_region_bar(cv, counts)
    draw_timeline(cv)
    # headline row
    hy, hh = 140, 236
    for i in range(3):
        draw_headline(cv, i, MX + i * 252, hy, 244, hh)
    draw_numbers_panel(cv, MX + 3 * 252, hy, 244, hh)
    # cards: two rows of five
    for row in range(2):
        for col in range(5):
            idx = row * 5 + col
            draw_card(cv, idx, MX + col * 201, 382 + row * 136, 193, 130)
    # bottom: briefs left, map right
    by = 660
    draw_briefs(cv, MX, by, 660)
    map_bottom = draw_map(cv, 690, by)
    ly = map_bottom + 2
    cv.text(690, ly, "REGIONS", 1, INK, bold=True)
    ly += 12
    for i, r in enumerate(REGIONS):
        col = i // 6
        row = i % 6
        lx = 690 + col * 165
        lyy = ly + row * 11
        cv.rect(lx, lyy, 8, 8, REGION_COLOURS[i])
        cv.text(lx + 11, lyy + 1, "%s %d" % (SHORT_REGION[r], counts[r]),
                1, INK)
    yy = draw_datecheck(cv, 922)
    draw_footer(cv, yy + 6)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    # clear contents only, never the directory itself
    for name in os.listdir(outdir):
        p = os.path.join(outdir, name)
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p)
        else:
            os.unlink(p)
    cv = build()
    data = png_bytes(cv)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
