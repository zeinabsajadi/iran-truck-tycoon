# UI guidelines

## Direction: the waybill (بارنامه)
The freight order is the game's central object, so it looks like a transport waybill: route stripe at the top, ruled fields, tear-off edge where the money is. Accepting it tears the stub. This is the one bold element; everything else stays quiet.

## Colour
| Token | Hex | Use |
|---|---|---|
| asphalt | #23303A | dark surfaces, navigation |
| concrete | #E6E4DE | page background (light) |
| ink | #14191F | text |
| tile | #0F7C80 | primary action, map routes |
| amber | #E8A317 | deadlines, warnings (with dark text) |
| brick | #A4472F | loss, damage, danger |

Status is never colour alone: icon and word too. Contrast is checked in Phase 2 (WCAG 2.2 AA).

## Type
- Lalezar for screen titles and big amounts.
- Vazirmatn for everything else, tabular figures for money.
- Both are open-licensed (OFL; confirm licence files when bundling) and self-hosted.

## RTL
`dir="rtl"`, CSS logical properties only, Persian digits for display, ASCII digits in data. Route direction on waybills reads right (origin) to left (destination).

## Layout (360 × 800 baseline)
```
┌──────────────────────┐
│ energy   coins  cash │
│ Screen title         │
│ ┌ waybill ─────────┐ │
│ │ Yazd ◄──── Kerman│ │
│ │ cargo, weight    │ │
│ │ deadline, risk   │ │
│ ┆┄┄┄┄ tear ┄┄┄┄┄┄┄┆ │
│ │ profit           │ │
│ └──────────────────┘ │
│ Home Market Garage … │
└──────────────────────┘
```
Touch targets at least 48 dp. Motion only in response to actions; respect reduced motion.

## Negotiation chat
The second showcase surface, sharing the waybill's ruled-paper language: an agreement ends as a stamped bill of sale.
```
┌──────────────────────┐
│ avatar  name   mood  │
│ truck, price 208→202 │
├──────────────────────┤
│        seller bubble │
│ player bubble        │
├──────────────────────┤
│ [ask] [inspect]      │
│ [make an offer]      │
│ end conversation     │
└──────────────────────┘
```
- RTL: the counterparty's bubbles start at the right, the player's at the left, with tails mirrored.
- Price changes show arrow, difference and words, not colour alone.
- Mood uses avatar expression plus a short word.
- Replies appear after a typing indicator of at most 600 ms; tap skips; none with reduced motion.
- At most 4 options visible; questions are grouped under one button. Offers use a bottom sheet with stepper and quick chips, no typing.
- The transcript is virtualised only if profiling requires it; new messages are announced to screen readers.
