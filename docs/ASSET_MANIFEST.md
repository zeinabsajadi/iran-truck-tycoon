# Asset manifest

Root: `frontend/public/assets/`. Components refer to asset keys in `assets.config.ts`, so replacing a file needs no code change. Development uses placeholders. All production assets must be replaced with licensed or original art with no manufacturer marks.

| Asset | Path | Size px | Format | Transparent | Description | Used in |
|---|---|---|---|---|---|---|
| app icon | icons/app-1024.png | 1024² | PNG | no | cab front, tile colour | stores, launcher |
| maskable icon | icons/maskable-512.png | 512² | PNG | no | subject inside centre 80% | manifest |
| PWA icons | icons/icon-{192,512}.png | 192², 512² | PNG | no | same mark | manifest |
| adaptive foreground | icons/fg-432.png | 432² | PNG | yes | mark only | Android |
| splash | brand/splash.webp | 1242×2688 | WebP | no | road at dawn, centre safe | splash |
| onboarding 1–3 | art/onboard-{n}.webp | 1080×1200 | WebP | no | first truck, depot, fleet | onboarding |
| starter truck | trucks/kavir-used.webp | 1200×800 | WebP | yes | worn tractor, side 3/4 | garage, details |
| dealer trucks ×3 | trucks/{code}.webp | 1200×800 | WebP | yes | same angle and light | dealer |
| trailers ×2 | trailers/{tipper,flatbed}.webp | 1200×600 | WebP | yes | side view | garage |
| cargo icons ×3 | cargo/{code}.svg | 64 grid | SVG | yes | ore, gravel, rebar | waybills |
| sites ×4 | sites/{code}.webp | 1080×600 | WebP | no | mine, plant, terminal, quarry | details, map |
| map | map/iran.svg | 1000×1000 box | SVG | yes | stylised; needs licensed or public-domain source | map |
| event art ×8 | events/{code}.webp | 1080×720 | WebP | no | one per event | event sheet |
| avatars ×6 | avatars/{n}.webp | 512² | WebP | yes | diverse operators | creation, profile |
| coin, energy | ui/{coin,energy}.svg | 48 grid | SVG | yes | flat marks | shop, header |

Budget: each raster ≤150 KB (splash ≤250 KB). Truck model names (Kavir, Zagros) are placeholders and need a trademark check.

## Negotiation
| Asset | Path | Size px | Format | Transparent | Description | Used in |
|---|---|---|---|---|---|---|
| seller avatars 6 × 3 moods | npc/s{n}-{mood}.webp | 384² | WebP | yes | distinct faces, not labelled by type; calm, irritated, leaving | profile, chat |
| buyer avatars 6 × 3 moods | npc/b{n}-{mood}.webp | 384² | WebP | yes | same style | chat |
| deal stamp | ui/stamp-deal.svg | 200 grid | SVG | yes | original bill-of-sale stamp | success |
| component icons ×4 | ui/part-{code}.svg | 48 grid | SVG | yes | engine, gearbox, chassis, tyre | report |

Avatar files are assigned to people, not personality types, in shipped builds so filenames reveal nothing.
