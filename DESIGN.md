# Design

Blind Test Arena is a public ledger of forecasts and a leaderboard that grades them. This file is the look. It was written before any figure or page, and every figure in the repo follows it.

## Direction

A lab notebook that happens to be public. Think Tufte's small multiples and a NASA technical memo: a plain sheet, a narrow column of serif text, thin rules, numbers in a tabular sans, no ornament. A reader should see in ten seconds which forecasters were tested and how many calls each has, and in two minutes how the lock works and how much to trust the table (so far: not much, the samples are small).

Rules the whole repo keeps:

1. One accent colour. Everything else is ink, grey or paper.
2. Two typefaces only.
3. A fixed type scale and a fixed spacing scale (below). No other sizes.
4. No shadows, glows, gradients, emoji, rounded cards or taglines.
5. Every number on a page comes from a file in `ledger/` or `reports/`. Nothing is typed in by hand.
6. A chart carries its own caption and its own sample size. A result of "not distinguishable from chance" is written in the caption in those words.
7. Losses are drawn as large as wins. Nothing is hidden, greyed out or sorted away.
8. Handwritten margin notes are the only decoration. They are rendered with Ductus in my own hand and say something a reader needs (a warning, a caveat, a pointer). They are images, never fonts. At most one per figure.

## Colour

| Token | Light | Dark | Job |
| --- | --- | --- | --- |
| `paper` | `#F6F2EA` | `#141311` | Page ground |
| `paper-2` | `#EDE7DA` | `#1E1C19` | Table header band, plot area |
| `ink` | `#1B1A18` | `#EFEAE0` | Text, data marks |
| `muted` | `#5D5A53` | `#A9A398` | Secondary text, axes |
| `rule` | `#D2CBBC` | `#3A3731` | Hairlines |
| `accent` | `#A3123A` | `#E2486E` | The one focal element in a figure |

The accent is the same as in Herd of Top Traders and the sentiment meter, so the repos read as one family. Wins and losses are told apart by sign, position and words, never by a second colour, so every figure reads in greyscale.

## Type

| Role | Family | Weight | Size |
| --- | --- | --- | --- |
| Title | Source Serif 4 | 600 | 40 px |
| Section | Source Serif 4 | 600 | 24 px |
| Body | Source Serif 4 | 400 | 17 px, line height 1.55 |
| Caption, table, axis | IBM Plex Sans (tabular figures) | 400/500 | 13 px |
| Small label | IBM Plex Sans | 500 | 11 px, letter spacing .06em, upper case |

Both families are SIL Open Font License. Inter, Roboto and Space Grotesk are not used. Figures name the families with safe fallbacks, so a reader without them still gets a serif and a sans.

## Spacing

An 8 px base. Allowed steps: 4, 8, 16, 24, 40, 64. Hairlines are 1 px (figures use 1.5 px strokes for marks).

## Figures

- Charts and diagrams are editorial SVG, drawn by `scripts/make_figures.py` from the data files, in a light and a dark version. They follow the diagram-design rules: accent on one or two elements, no shadows, at most nine nodes, right-angle connectors only, a mask behind every connector label, a 4 px structural grid.
- Dot plots show each cell as a dot with its interval and the n written next to it. A cell with too few calls is drawn hollow.
- A figure about historical calls says "historical, not blind" in its caption. Blind and historical results are never in the same plot.

## Page (static site)

One column. Order: the counts (blind, historical, graded); the blind table, or a note that no blind call has reached its horizon; the historical table and the two charts that go with it; how the lock works; caveats. The page reads `data/leaderboard.json` in the browser. Dark mode follows the system setting. Coin and direction of a locked call are not shown.

## Wording

Plain sentences. No em dashes. No claim of an edge. A forecaster is "not distinguishable from chance" until the preregistered rule says otherwise, and nothing here is advice.
