# Tasks

Status: [ ] todo, [x] done, [!] blocked. Each batch is one chat-sized, testable unit.

## Phase 0
- [x] PLN-01 planning package
- [x] PLN-02 add negotiation to planning
- [x] PLN-03 owner approved with changes; documents updated

## Phase 1: foundations
- [x] FND-01 (Batch 1) monorepo, Django project, settings, PostgreSQL via Compose, health endpoint, Pytest, lint, CI
- [ ] FND-01a owner: push to GitHub, confirm CI is green, try Compose
- [ ] FND-02 (Batch 2) Nuxt app, strict TS, Tailwind, Pinia, RTL shell, Vitest, API client
- [ ] SPK-01 (Batch 3) Capacitor shell + empty Kotlin plugin + Myket dependency; APK built in GitHub Actions

## Phase 2–4
- [ ] UI-01 tokens, fonts, base components; UI-02 navigation and waybill
- [ ] PLY-01 auth; PLY-02 character, wallet, ledger, idempotency
- [ ] WLD-01 world schema and seed; WLD-02 industries and daily tick; WLD-03 verify distances

## Trucks and buying (phase 5)
- [ ] ECO-01 haul formulas (after FND-01)
- [ ] VEH-01 truck instances, components, defects, history, trailers (after WLD-01)
- [ ] MKT-01 valuation, listings, NPC parties (after VEH-01, ECO-01)
- [ ] NEG-01 pure engine and personality presets
- [ ] NEG-02 dialogue schema, validator, Persian content (needs native review)
- [ ] NEG-03 buy sessions, settlement, idempotency (after NEG-01, NEG-02, PLY-02)
- [ ] NEG-04 inspection, knowledge, seller statements, honesty levels
- [ ] NEG-05 listing, profile, chat, counteroffer, report, success and failure screens (after UI-02)

## Freight and trips (phases 5B–7)
- [ ] FRT-01 order generation; FRT-02 market UI and accept
- [ ] TRP-01 state machine; TRP-02 events incl. defect effects; TRP-03 settlement; TRP-04 screens; MNT-01 maintenance and repairs

## Selling (phase 7B)
- [ ] NEG-06 sale listing, inquiries, buyer sessions, day advance
- [ ] NEG-07 sale screens and report
- [ ] NEG-08 simulator, resale-economics and balance tuning; ECO-02 economy simulator

## Finish
- [ ] PRG-01 XP, reputation, achievements; PRG-02 energy
- [ ] SHP-01 purchase state machine and mock provider; [!] SHP-02 real Myket (needs credentials)
- [ ] PWA-01; AND-01
- [ ] QA-01 E2E and device checklist; REL-01
