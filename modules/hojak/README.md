# Hojak: DERPYBase's marks, after the folk tiger and magpie

The Derpy tiger has an older ancestor. Joseon-era Korean folk painters made **hojakdo** (호작도, "tiger and magpie", also *jakhodo* or *kkachi horangi*): a big, wide-eyed, slightly ridiculous tiger under a pine, with a magpie on the branch above bringing good news. They were *minhwa*, "people's paintings", mostly by painters whose names nobody wrote down, hung in ordinary homes for luck and a laugh. DERPYBase's logos and icons are drawn after that tradition. The film still at the top of the main README stays as long as it can; everything else comes from here, and the banner below can stand in for it if it ever has to go.

**See it:** [`preview.html`](preview.html) shows every mark at real sizes (16 px to 1280 px) on the paper and ink grounds, with the contrast rows under it.

| Direction | Mark | For |
|---|---|---|
| A seal | <img src="out/seal-favicon-light.svg" width="48"> <img src="out/seal-studio-light.svg" width="64"> | favicon (the tiger in a cinnabar seal ring) and the Studio app icon (the curator tiger under the pine, magpie on the branch) |
| B messenger | <img src="out/messenger-hearth-light.svg" width="64"> | Hearth and the communications side: the magpie, the folk messenger |
| C peek | <img src="out/peek-desktop-light.svg" width="64"> | Derpy Desktop: the folk tiger peeking over a blue-grey rock, paws first |
| C pair | <img src="out/pair-banner-light.svg" width="360"> | README banner drop-in (gently animated) and the social preview (`out/png/social-preview.png`, 1280 x 640) |
| D striped D | <img src="out/d-favicon-light.svg" width="32"> | the simplest favicon: the D as a striped coat with one wide folk eye, built for 16 px |

## Where the marks are in use

Will's pick (16 December): the **seal** is the favicon and the Studio app icon. The film still stays as the README banner for now.

- Favicon: `rows/wired.csv` lists each page that carries a mark (Studio's `app.html`, so the built `studio.html` too, and the site's `index.html`). `build` writes one `<link rel="icon">` line with the auto-theme SVG inline, after the page's `<title>`, marked `<!-- hojak:icon -->`. `test_wired_pages_carry_the_mark` fails if a page is stale.
- Studio desktop app icon: `modules/desktop/src-tauri/icons/icon.png` (256 px) and `icon.ico` (16 to 256 px), each size rendered from `seal-studio` at its own `px`, so small sizes drop fine detail by row.

## Made of rows

Nothing is drawn by hand in an editor. [`hojak.py`](hojak.py) (about 250 lines, standard library) turns these rows into SVG and checks them:

| Rows | What they hold |
|---|---|
| `palette` | Colour tokens with a light (aged hanji paper) and a dark (sumi ink) value: ochre coat, stripe ink, the yellow eye, cinnabar, magpie black with its blue sheen, pine, rock. |
| `parts` | Every shape of the tiger, magpie, pine, seal, tile, rock and D: kind, geometry, fill and stroke tokens, mirror, and `min_px`, the smallest size at which the part is still worth drawing. Whiskers and ringed forehead spots drop out at favicon size by row, not by a separate drawing. |
| `marks`, `placements`, `texts` | Each mark's canvas and use, where each group sits, and any words. |
| `anims` | The banner's small motions: the tiger glances back at you, the magpie bobs its head and flicks its tail. Off for anyone who asks for reduced motion. |
| `checks` | 13 contrast rows (25 checks over both grounds), run through [Swatch](../swatch/swatch.py). Inner detail lines got their own always-dark `line` token after the first run failed C7 on the dark ground. |
| `sources` | What we looked at, who holds it, its rights, and what we took from it. |

```
python modules/hojak/hojak.py check            # 25 contrast checks + row sanity
python modules/hojak/hojak.py build            # out/*.svg, out/favicon.svg (follows the viewer's scheme), preview.html
python -m unittest modules/hojak/test_hojak.py # 9 tests, 4 planted breaks caught
```

PNG and ICO copies in `out/png/` and `out/favicon.ico` are rendered from the SVGs with headless Chrome and ImageMagick, for places that won't take SVG (GitHub's social preview, Apple touch icons, Windows).

## Thank you to the tradition

Minhwa were painted mostly by anonymous folk artists, and the tiger-and-magpie is theirs. These marks are new drawings in that spirit: no historical painting was traced, no museum photo is reused, and nothing comes from the film's character. Works we studied for the style:

- *Painting: Tiger, Magpie, Pine, and Sacred Fungus (Songho-do)*, late 19th century, collected in Seoul, [Smithsonian National Museum of Natural History](https://si.edu/object/painting-tiger-magpie-pine-and-sacred-fungus-songho-do:nmnhanthropology_8940038) (record CC0).
- *Tiger, Magpies, and Pine*, unknown artist, Joseon dynasty, 18th century, [LACMA M.2000.15.49](https://collections.lacma.org/node/199480).
- The Leeum Museum of Art's 2025 [*Magpie and Tiger*](https://www.koreatimes.co.kr/amp/lifestyle/koreanheritage/20250912/tigers-and-magpies-korean-folk-arts-odd-couple-in-spotlight-at-leeum) exhibition, and [Minhwa on Wikipedia](https://en.wikipedia.org/wiki/Minhwa).

Will found the link from the film's tiger back to *jakhodo* in [this article in The Direct](https://thedirect.com/article/kpop-demon-hunters-derpy-tiger-meaning-origins).

## What the first pass found

- The magpie-only Hearth icon turns to mush below 32 px. A tighter crop (head, white shoulder, tail) is the next fork if Hearth needs a favicon.
- Will (12-14): folk tigers are all asymmetrical. The tiger now has a near eye bigger and lower than the far one, ears of two sizes, three stripes on one cheek and two on the other, a lopsided grin with one big fang, and scattered spots. Each side is its own row; nothing is mirrored. Then "Derpier!": tiny mismatched pupils (one rolled up at the magpie, one wandered toward the nose), a hiked brow against a slumped one, a tongue out of the crooked corner, and a 7 degree head tilt (a `rotate` column in placements).
- The seal and the striped D both hold at 16 px. The seal keeps more character, and the D is cleaner in a crowded tab bar.
- On the dark ground a light outline around the coat reads like a sticker edge. It passes contrast; whether it's the look we want is a taste call.
- The folk paintings' brush texture and paper grain aren't here yet. The stripes are tapered wedges as a first step toward a brushed look.
