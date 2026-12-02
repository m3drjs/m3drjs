# Aayut Digital Heritage — Companion Prompts & Execution Schedule

This file accompanies `MASTER_SPEC.md` so you have every follow-up prompt and the exact execution order saved in one place.

---

## Step-by-Step Execution Order

1. **Blueprint & Foundation:** Run `MASTER_SPEC.md` -> Completes **Phase 0 & Phase 1** (Architecture, Governance, 35+ table PostgreSQL Schema & ERD).
2. **Fieldwork Preparation (Run Early!):** Run **Prompt C** -> Generates your Odia + English oral consent script, `WAV` recording protocol, and first 250-word + story elicitation kit so you can start recording your mother and elders immediately.
3. **Phase 2 Build:** Run **Prompt A** (`Phase 2`) -> Core Backend, Auth, RBAC/Consent Engine & OAIS Master Storage.
4. **Phase 3 Build:** Run **Prompt A** (`Phase 3`) -> Dictionary, Audio/Video Vault, Corpus, Grammar, Phonology & Offline Fieldwork Modules.
5. **Phase 4 Build:** Run **Prompt A** (`Phase 4`) -> Verification Workflow, Evidence Graph, Aayut <-> Aawe Comparison & 4 Live Dashboards.
6. **Phase 5 Build:** Run **Prompt A** (`Phase 5`) -> Public Heritage Portal, Orthography Sandbox, Learning Hub & Private Workbench UI.
7. **Audit Checkpoint #1:** Run **Prompt B** -> Catches dead UI buttons, mock stats, Unicode bugs, or privacy leaks across Phases 1–5 before building exports.
8. **Phase 6 Build:** Run **Prompt A** (`Phase 6`) -> SHA-256 Fixity Scrubber, CLDF/BagIt Exports & Backup/Restore Verification Tests.
9. **Phase 7 Build:** Run **Prompt A** (`Phase 7`) -> End-to-End Test Suite & All 22 Institutional Manuals Synchronized.
10. **Audit Checkpoint #2 (Final Sign-Off):** Run **Prompt B** -> Confirms 100% production readiness before uploading real family and community recordings.

---

## Companion Prompt A: Phase-by-Phase Builder (Use for Phases 1 -> 7)

*(Replace `[X]` with the phase number, e.g., `Phase 2`, `Phase 3`, etc.)*

```markdown
Read `MASTER_SPEC.md` and `docs/22-IMPLEMENTATION_LOG_AND_RISK_REGISTER.md` first.

Execute ONLY **Phase [X]** right now at 100% production depth.

Strict rules for this turn:
1. Zero placeholders, zero `TODO` stubs, zero mocked/hardcoded dashboard numbers, and zero fabricated Aayut or Aawe linguistic data.
2. Every feature in Phase [X] must be wired end-to-end (database migration -> backend validation & RBAC/consent enforcement -> API -> frontend UI, where applicable).
3. Write and run real automated tests proving every deliverable in Phase [X] works, including negative tests (e.g., unauthorized access blocked, missing consent rejected, non-NFC Unicode normalized, Aayut vs. Aawe kept separate).
4. Fix all failing tests, type errors, and lint errors before finishing.
5. Update `docs/22-IMPLEMENTATION_LOG_AND_RISK_REGISTER.md` with exact files built, test results, and exit-criteria verification for Phase [X].
```

---

## Companion Prompt B: Ruthless Security, Privacy & Anti-Shortcut Auditor

*(Run immediately AFTER Phase 5, and again AFTER Phase 7)*

```markdown
Act as an independent Principal Security, Archival & Linguistic QA Auditor. Inspect the entire codebase against `MASTER_SPEC.md`—do NOT trust previous summaries or documentation claims; verify the actual source code and SQL queries.

Audit and fix any violations across these 7 checks:
1. **Fake/Seeded Data Check:** Search the entire repo and database migrations for any invented Aayut/Aawe words, fake speakers, fake citations, or hardcoded dashboard numbers. Remove any non-test fixtures immediately.
2. **Stub & Dead-UI Check:** Find every button, form, API route, export action, or search filter that is unimplemented, returns mock JSON, or silently swallows errors. Implement them fully.
3. **Zero-Leakage Privacy & Consent Audit:** Verify at the SQL/ORM query layer that `PRIVATE_OR_WITHDRAWN`, `CULTURALLY_SENSITIVE`, `EMBARGOED`, `RESEARCHER_RESTRICTED`, and `COMMUNITY_ONLY` records, unapproved drafts, private speaker names, and exact coordinates of protected villages NEVER leak through public APIs, search endpoints, autocomplete, pagination counts, or SSR payloads. Add automated tests proving this.
4. **Master Media Immutability & Fixity:** Verify original uploads are never overwritten, `SHA-256` checksums are computed on raw master bytes, and `PREMIS` events are logged.
5. **Unicode & Linguistic Integrity:** Verify UTF-8 NFC normalization runs on all text inputs/searches (IPA + Odia + Latin) and `Aayut` and `Aawe` records cannot be conflated.
6. **Standards Export Verification:** Run an end-to-end test exporting and validating a `CLDF` dataset and a `BagIt (RFC 8493)` package.
7. **Documentation Sync:** Verify every file in `/docs/` accurately reflects the real code and commands as built.
```

---

## Companion Prompt C: Ground-Zero Kashipur Fieldwork & Recording Starter Kit

*(Run right away or right after Phase 1—before sitting down to record your mother and elders)*

```markdown
Using the ethical and linguistic standards of **Aayut Digital Heritage** (Kashipur, Rayagada, Odisha; Aayut and Aawe varieties; zero prior documentation), generate a practical, printable **Day-1 Fieldwork & Mother-Tongue Documentation Starter Kit** in **English and Odia** (`docs/fieldwork-kit/`):

1. **Oral Informed Consent Script (Odia + English):** A warm, respectful, plain-language spoken consent script to read aloud and record on audio at the start of every session with my mother and village elders, covering each granular permission clearly without legal jargon.
2. **Speaker & Session Metadata Sheet:** Printable 1-page checklist (speaker code, village, upbringing variety Aayut vs. Aawe, multilingual background, recorder/phone settings, environment check).
3. **Smartphone / Field Recorder Acoustic Protocol:** Exact practical steps to capture archival-grade `48kHz / 24-bit WAV` audio in a village home (mic distance, wind/fan/rain noise control, file naming convention matching `ADH` archival IDs, 3-2-1 backup rule before internet upload).
4. **First 250-Item Culturally Grounded Elicitation Guide (English + Odia prompts):** Organized from easiest/warmest topics first—kinship & family, body parts, household items, Kashipur highland landscape/rivers/forests, millets & farming, cooking/food, numbers, pronouns, everyday actions, and simple sentence frames—specifically flagging potential Aayut vs. Aawe differences and regional Odia loanword traps without assuming any forms in advance.
5. **First Oral History & Conversation Prompts:** Natural questions that invite elders to speak continuous, living Aayut stories rather than only isolated word translations.
```
