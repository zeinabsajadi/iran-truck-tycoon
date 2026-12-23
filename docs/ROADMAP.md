# Roadmap

| M | Phases | Exit criterion |
|---|---|---|
| M0 | Planning | done |
| M1 | 1, 2 | app and API run; RTL navigation; CI green; Myket/Capacitor spike builds an APK |
| M2 | 3, 4 | register, character, world; data survives logout |
| M3 | economy, 5 | trucks with components; buy by negotiation and inspection; ledger reconciles |
| M4 | 5B, 6 | freight market with estimates; accept order |
| M5 | 7 | haul loop playable; defects affect trips |
| M6 | 7B, 8, 9 | sell by negotiation; progression; mock billing |
| M7 | 10 | installable PWA; Android build |
| M8 | 11, 12 | acceptance criteria 1–30 signed off |

## Dependency graph
```mermaid
flowchart TD
  FND1[FND-01 backend] --> PLY[PLY accounts, wallet, ledger, clock]
  FND2[FND-02 frontend] --> UI[UI design system]
  FND2 --> SPK[SPK Android + Myket]
  FND1 --> ECO[ECO haul formulas]
  PLY --> WLD[WLD world and industries]
  WLD --> VEH[VEH trucks, components, defects]
  ECO --> VAL[MKT valuation and listings]
  VEH --> VAL
  VAL --> ENG[NEG engine]
  CNT[NEG dialogue content] --> ENG
  ENG --> BUY[NEG buy, inspection, settlement]
  PLY --> BUY
  UI --> CHAT[NEG chat UI]
  BUY --> CHAT
  BUY --> FRT[FRT freight market]
  ECO --> FRT
  FRT --> TRP[TRP trips, events, maintenance]
  VEH --> TRP
  TRP --> SELL[NEG sell flow and day advance]
  CHAT --> SELL
  SELL --> SIM[NEG and economy simulator]
  SIM --> PRG[PRG progression and energy]
  PRG --> SHP[SHP shop and billing]
  SPK --> SHP
  SHP --> REL[PWA, Android, QA, release]
```

## Risks
| Risk | Impact | Response |
|---|---|---|
| Myket SDK incompatible with new Capacitor, Gradle or R8 | blocks billing | spike in Phase 1; keep rules; Capacitor 8 fallback |
| Capacitor 9 only weeks old | plugin breakage | same spike |
| Maven host unreachable from CI | no APK | spike; build locally as fallback |
| No Myket credentials | production billing unverifiable | mock provider; report as blocked |
| Economy boring or exploitable | core failure | simulator and targets in ECONOMY.md |
| Soft-lock when broke | churn | safety nets and test |
| Scope: 19 screens in chat sessions | stall | small batches, HANDOFF.md every batch |
| Context lost between chats | inconsistency | you keep the repo in GitHub and attach HANDOFF.md plus touched files |
| Unlicensed map, font or art | store rejection | manifest and licence check |
| Negotiation adds 10 screens and a content system | schedule grows noticeably | build engine first; one shared chat component |
| Persian dialogue quality or repetition | feels like a form | variants, native review, owner playtest at M3 |
| Players solve the price formula | negotiation becomes rote | hidden parameters, personality spread, patience; playtest and simulate |
