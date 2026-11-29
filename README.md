# Sunday 29 November 2026 — The World in One Day

![Bounty](https://make.fun/badge/news-image-20261129.svg)
![Rank](https://make.fun/badge/news-image-20261129/ovokai/news-in-one-image-20251129-fullday/rank.svg)
![Reward](https://make.fun/badge/news-image-20261129/ovokai/news-in-one-image-20251129-fullday/reward.svg)

Entry for the [news-image-20261129 bounty](https://make.fun/c/news-image-20261129):
sum up 29 November 2026's world news in one image.

## What it is

A 1024×1024 broadsheet-style news poster, drawn entirely in code by
`main.py` (Python standard library only — no Pillow, no system fonts).
It carries **38 dated stories across 11 regions and 24 fields**, all from
Sunday 29 November 2026:

- Black header bar with true counts, giant date title, red summary line
- "The Day in Numbers" stats band (6 big numbers from the stories)
- Region count bar and a UTC timeline of the day
- 3 illustrated headlines (Hormuz tanker hit / Brent $118.40, Riyadh
  $41bn Gaza aid pact, Kyiv holds after 141 drones), each with a
  WHY IT MATTERS line
- 10 numbered cards (Huawei 2nm chip, COP31 $9.2bn, Shenzhou-22,
  Gaza truce, Kerala floods, El Clasico, Cyclone Mara, Antarctic ice
  core, Seoul lights festival, Bank of Japan), each with a data chip
- A hand-drawn dot-matrix world map with numbered pins 1–13
- 25 more stories in "Also on Sunday 29 November", in three columns
- DATE CHECK footer: excluded older news (with date tags) and a
  not-yet-happened list, plus the sources list

The news world is fictional and continuing: Hormuz/oil, Riyadh, Ukraine,
Huawei, COP, Shenzhou, Gaza and the India floods all carry forward with
new developments on 29 November, alongside sport, weather, science,
culture and oddities.

## How it works

`main.py` builds its own 5×7 bitmap font in-session, draws flat vector
scenes with rectangles/circles/lines, and encodes the PNG with a pure
stdlib encoder (zlib). It is fully deterministic — no timestamps, no
randomness, no network — and writes `entry.png` into the output
directory (`MAKEFUN_OUTPUT_DIR`, default `./out`), clearing only the
contents of that directory, never the directory itself.

Run it:

```sh
python3 main.py
```

## Licence

MIT — see `LICENSE`.
