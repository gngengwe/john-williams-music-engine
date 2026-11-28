# Visual style — "Score & Light"

The idea: a dark concert hall, with the melody drawn as a line of brass-coloured light over a staff, above warm
parchment reading surfaces. The decoration is the music itself. The hero line is drawn from the passage's real
note table, and a playhead travels along it during playback.

## Tokens (`web/src/styles.css`)
| Role | Token | Value |
|---|---|---|
| Chrome / night hall | `--night`, `--night-2`, `--night-3` | `#0e1a2f`, `#16253f`, `#22355a` |
| Musical line, primary actions | `--brass`, `--brass-hi`, `--brass-deep` | `#c9a14a`, `#f0cf7e`, `#8a6a24` |
| Reading surfaces | `--paper`, `--paper-2`, `--bg` | `#fbf8f1`, `#f3eee2`, `#ece7da` |
| Origins (always shown with a text label too) | computed / rule-based / authored / yours | blue / violet / amber-brown / teal |

- **Type:** a serif (Iowan Old Style, Palatino, Georgia) for headings, the reading paragraph and quotes; a system sans for controls and evidence. No web-font download.
- **Marks:** the logo is a five-line staff with a rising brass contour and a held final note (`web/src/components/Brand.tsx`, `web/public/favicon.svg`).
- **Rules:** colour is never the only signal (badges carry words), contrast stays at AA or better, and no imagery implies that the music shown is by John Williams.

## OpenArt image slots (not yet generated)
The agent had no OpenArt access. Generate these in OpenArt, export them, and drop them at the paths below.
`hero.webp` is already wired in CSS: it is blended at 32% opacity under the hero and simply absent until the file exists.
After adding the file, run `cd web && npm run deploy`.

**Content guardrails for every prompt:**
- No portraits or likeness of John Williams or any real person.
- No film stills, characters, logos, lightsabers, whips, owls, spaceships or other franchise imagery.
- No readable text and no real sheet music.
- Abstract and original only.

### 1. `web/public/brand/hero.webp`: 2400×800, dark, low-detail
> Abstract wide banner, deep midnight-navy concert hall atmosphere, a single flowing ribbon of warm brass-gold light tracing a gentle rising-and-settling melodic curve across five faint horizontal staff-like lines, soft volumetric haze, subtle bokeh of distant stage lights, elegant, minimal, cinematic but abstract, lots of dark negative space on the left for text, no text, no people, no instruments, no logos — color palette #0e1a2f #16253f #c9a14a #f0cf7e

Negative: text, letters, notation symbols, faces, people, film characters, logos, watermark, busy detail

### 2. `web/public/brand/og.png`: 1200×630 social preview (optional; add an `og:image` meta tag when present)
> Same style as the hero, centered composition, the brass light ribbon rising to a bright held point at the right third, navy background with parchment-colored soft glow at the bottom edge, abstract, no text

### 3. `web/public/brand/empty-state.webp`: 800×500, for future "add a source" screens (optional)
> Abstract warm parchment texture with a faint navy five-line staff and a short brass light gesture, calm, minimal, no text, no notation glyphs
