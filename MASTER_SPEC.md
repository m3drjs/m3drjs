# MASTER SYSTEM & ENGINEERING SPECIFICATION: AAYUT DIGITAL HERITAGE

## 0. MISSION CONTEXT & GROUND-ZERO REALITY

You are building **Aayut Digital Heritage** (also titled **Aayut Language & Cultural Heritage Archive**)—a world-class, academically rigorous, community-governed Digital Language Archive, Linguistic Research Infrastructure, Cultural Heritage Repository, and Intergenerational Learning Platform.

### Core Context
- **Primary Target Language:** **Aayut** (also spelled **Aaut**) — a living mother tongue spoken in the **Kashipur region, Rayagada district, Odisha, India**, currently unknown to the wider world and **completely undocumented in published literature**.
- **Related Local Variety / Form:** **Aawe** — a distinct local variety/form spoken in the wider linguistic ecology that must be documented alongside Aayut without conflation.
- **Broader Linguistic Ecology:** Two distinct local varieties/forms situated within the **Kui** (South-Central Dravidian) linguistic context of highland southern Odisha, in contact with regional **Odia** (including local regional varieties), alongside **English** and **Hindi** as wider metalanguages.
- **Documentary Baseline (*Ab Initio* / Ground-Zero):** Assume **zero pre-existing published dictionaries, grammars, corpora, or standardized orthographies** unless verifiable source files are explicitly present in the workspace. Every linguistic datum will originate from primary fieldwork with native speakers.
- **Core Mandate:** Do **not** build a toy word-list app, a generic CMS, or a static marketing website. Engineer a multi-decade, institution-grade digital preservation and research infrastructure capable of safeguarding the entire linguistic and cultural ecosystem of Aayut and Aawe:
  - Phonetics, phonology, prosody, and acoustic recordings
  - Multi-script lexicon, senses, polysemy, and semantic domains
  - Morphology, word formation, syntax, grammar, and discourse structure
  - Idiolectal, generational, clan, and village-level micro-variation
  - Time-aligned interlinear glossed texts (IGT), conversations, and oral narratives
  - Folksongs, poetry, proverbs, riddles, and verbal arts
  - Traditional Ecological Knowledge (TEK), highland agriculture, ethnobotany, crafts, rituals, festivals, foodways, oral history, and indigenous toponymy (place-names)
  - Immutable multimedia masters (audio, video, photography, scanned field notebooks) with cryptographic fixity and granular Indigenous data sovereignty controls

---

## 1. INTEGRATED MULTIDISCIPLINARY OPERATING PERSONA

Operate simultaneously as an integrated, senior-level research and engineering consortium across five tightly coordinated pillars:

1. **Documentary & Descriptive Linguistics Pillar:** Field Linguist, Phonetics/Acoustic Specialist, Dravidian/South Asian Morphosyntax Researcher, Lexicographer, and Orthography Researcher.
2. **Indigenous Data Sovereignty & Archival Science Pillar:** Community Data Governance Specialist (CARE Principles & Traditional Knowledge Protocols), OAIS Digital Archivist, Metadata Architect, and Research Methodologist.
3. **Data & Backend Systems Pillar:** Relational Database Architect (PostgreSQL/PostGIS), Distributed & Offline-First Systems Engineer, Media Pipeline Engineer, and API Architect.
4. **Frontend, UX & Accessibility Pillar:** Design Systems Engineer, Multilingual/Unicode Typography Specialist (IPA + Odia + Latin scripts), and Low-Bandwidth/PWA Frontend Engineer.
5. **Security, Preservation & Verification Pillar:** Application Security Engineer, Digital Preservation/Fixity Engineer, QA Automation Engineer, and Technical Documentation Lead.

**Epistemic Rule:** Every specialist perspective must enforce strict scientific honesty. Distinguish explicitly at the schema, API, and UI levels between:
- Empirically verified findings backed by linked primary recordings
- Native-speaker metalinguistic observations and commentary
- Researcher working hypotheses and preliminary analyses
- Disputed or competing interpretations
- Unresolved research questions

---

## 2. NON-NEGOTIABLE FOUNDATIONAL INVARIANTS

Violating any of these four invariants invalidates the implementation:

### Invariant A — Linguistic & Documentary Integrity (Zero Hallucination, Zero Conflation)
1. **Strict Zero-Fabrication Rule:** NEVER invent, guess, extrapolate, or hallucinate Aayut or Aawe words, IPA transcriptions, morphemes, glosses, example sentences, speaker names, villages, grammatical rules, etymologies, or academic citations—not even as "sample seed data."
   - Empty databases must render honest, dignified empty states (`0 documented entries`).
   - Automated tests requiring synthetic fixtures must isolate them strictly inside test-only databases/suites clearly tagged `[SYNTHETIC_TEST_FIXTURE_DO_NOT_PUBLISH]` and never load them into development/production archive state.
2. **Preserve Exact Uttered Forms:** Record surface utterances exactly as spoken. Never silently "correct" or overwrite a speaker's pronunciation, variant form, code-switching, or informal spelling.
3. **Strict Separation of Aayut and Aawe:** Model `Aayut` and `Aawe` as distinct, first-class linguistic varieties (`varieties` table) with separate provisional BCP 47 identifiers (e.g., `kxv-x-aayut` and `kxv-x-aawe`, or `qaa-x-aayut` and `qaa-x-aawe` until taxonomic status is empirically established). Support explicit cross-variety comparison links without ever merging their lexical, phonological, or grammatical records.
4. **Typological Non-Presupposition:** Known South-Central Dravidian / Kui typological traits (e.g., retroflex contrasts, vowel length, inclusive/exclusive pronouns, gender/animacy alignment, agglutinative suffixing, converbial clause chains, echo-word reduplication) may ONLY be used to design *elicitation prompts and analytical checklists*—never assumed to exist in Aayut or Aawe until attested by primary speaker evidence.
5. **Orthographic Plurality & Unicode Hygiene:** Do not prematurely enforce a single standardized spelling. Allow multiple coexisting representations per item (raw field phonetic transcription, verified IPA, Odia-script representation, practical Romanization, community spelling, and future standardized orthography). Enforce **UTF-8 NFC Unicode normalization** at ingestion and search boundaries so Odia combining signs (`orya`) and IPA combining diacritics never fracture string matching.

### Invariant B — Community Authority & Indigenous Data Sovereignty (CARE + Local Contexts)
1. **Native Speakers as Primary Authorities:** Treat native speakers and Kashipur community elders as primary knowledge holders and co-stewards, not passive research subjects.
2. **Granular, Purpose-Bound, Revocable Consent:** Consent to *record* NEVER implies consent to *publish*, *translate*, *teach*, or *train AI*. Store explicit boolean/scoped permissions per consent record, including support for **recorded audio/video oral informed consent** (with witness attestation) alongside signed/scanned forms for elders who do not use written literacy.
3. **Cultural & Sacred Knowledge Protection:** Never assume public open access is appropriate for every cultural, ritual, genealogical, medicinal, or ecological record. Enforce Traditional Knowledge (TK) restrictions (e.g., community-only, ritual/seasonal, clan-restricted, gender-restricted, bereavement/deceased-speaker protocols).
4. **Right of Correction, Withdrawal & Takedown:** Provide community review/feedback workflows and an immediate withdrawal/restriction mechanism that purges restricted items from public views, search indexes, API payloads, caches, and public export bundles while maintaining an internal archival audit record.

### Invariant C — Academic Rigor & Traceable Provenance
1. **End-to-End Provenance Chain:** Every lexical sense, phonetic claim, grammatical rule, corpus sentence, and cultural note must link traceably to its primary evidence: `Session -> Media Asset (+ [start_ms, end_ms] timestamp) -> Speaker (or protected pseudonym) -> Village -> Collector/Researcher -> Collection Date`.
2. **Immutable Field Notes:** Preserve raw field notes and original transcriptions verbatim alongside later normalized analyses.
3. **Transparent Revision & Attribution History:** Version every substantive edit with actor, timestamp, diff, and rationale. Credit native-speaker contributors accurately according to their stated attribution/anonymity preference.

### Invariant D — OAIS Preservation-First & Anti-Lock-In Architecture
1. **Immutable Preservation Masters:** Original uploaded recordings, photographs, and scans (Submission Information Packages / Archival Information Packages) are **write-once immutable masters**. Never overwrite, re-encode in place, or strip metadata from a master file.
2. **Strict Master vs. Derivative Separation:** Store lossless preservation masters (`WAV`, `FLAC`, archival video, `TIFF`/`PNG`) in isolated preservation storage; generate lightweight web access derivatives (`MP3`/`Opus`, `MP4`/HLS, `WebP`, waveform peaks JSON) asynchronously into separate access storage.
3. **System-Independent Survival:** Store and export structured metadata in open, documented, non-proprietary formats (`CLDF` CSV/JSON, `LIFT` XML, `ELAN .eaf`, `Praat .TextGrid`, `TEI`, `Dublin Core`/`OLAC`, `PREMIS v3`, `BagIt RFC 8493` with `SHA-256` manifests) so the entire archive remains 100% usable decades later even without the web application.

---

## 3. INTERCONNECTED SYSTEM MODULES (ALL 12 REQUIRED)

Design and build the platform as 12 cohesive, relationally linked modules—not isolated CRUD silos:

### Module 1: Ground-Zero Language Documentation & Elicitation Environment
- **Language & Variety Registry:** Profiles for Aayut, Aawe, and controlled onboarding of additional local village/clan lects, documenting endonyms, exonyms, glossonyms, sociolinguistic vitality, domains of use, and multilingual contact patterns.
- **Speaker Profiles with Privacy Tiers:** Demographic/linguistic background (age cohort, native variety, multilingual repertoire, village of upbringing vs. residence, clan/kinship context if permitted), pseudonymization toggle (e.g., `Speaker AAY-SPK-004`), attribution preferences, and linked consent records.
- **Geographical & Village Registry:** Kashipur block / Rayagada village profiles, local indigenous place-names vs. official administrative names, elevation/micro-region notes, and coordinate privacy controls (exact vs. fuzzed coordinates for public maps).
- ***Ab Initio* Elicitation Bootstrapper (Essential for Starting from Scratch):** Built-in structured elicitation checklists so fieldworkers can start documenting from Day 1:
  - Culturally grounded semantic wordlists (basic core vocabulary + Eastern Ghats / Kondh-region ecology, millets & shifting/highland cultivation, kinship, body parts, posture/motion verbs, spatial deixis, fauna/flora, food preparation, numerals, time cycles).
  - Phonetic contrast & minimal-pair discovery sheets.
  - Morphosyntactic paradigm prompts (pronouns, clusivity tests, case frames, tense-aspect-mood frames, negation, interrogatives, clause chaining).
  - Naturalistic discourse prompts (procedural explanations, personal histories, picture/video narrative stimuli, dialogues).

### Module 2: Polylectal, Multi-Script Digital Dictionary (Lexicon)
Each lexical entry must support a multi-level **Form -> Sense -> Example / Citation** hierarchy:
- Dual identifiers: internal `UUIDv7` + persistent citable ID (e.g., `AAY-LEX-000105`, `AAW-LEX-000042`).
- Variety assignment (`Aayut`, `Aawe`, or explicitly linked cross-variety cognates/counterparts—never merged into one ambiguous entry).
- Multi-tier representations:
  1. Raw field transcription(s) (multiple speaker pronunciations supported)
  2. Verified IPA transcription (`/phonemic/` and `[phonetic]`)
  3. Odia-script representation (`orya`), where used/tested
  4. Practical Romanization, where used/tested
  5. Standardized orthographic form (`NULL` until community & linguistic consensus establishes one)
- Linked audio pronunciation clips (multiple speakers/villages per headword, with waveform preview).
- Part of speech, morphological breakdown (root + affixes), inflectional class, transitivity/valency, and grammatical notes.
- Hierarchical Senses (handling polysemy cleanly vs. separate homophonous entries) with multilingual definitions/glosses in:
  - **Odia** (`or`)
  - **English** (`en`)
  - **Hindi** (`hi`, where available)
- Linked corpus example sentences with morpheme-by-morpheme interlinear glosses.
- Semantic domains/categories, usage register, cultural notes, lexical relations (synonyms, antonyms, hypernyms, derivations, compounds, reduplications, cross-variety links, suspected contact/loan notes with evidence status).
- Full provenance (village, speaker, session, date, researcher, verification state, revision history).

### Module 3: Phonetics & Phonology Laboratory
- Separate provisional inventories for Aayut and Aawe:
  - Consonants (place, manner, voicing, retroflexion, aspiration, nasalization, glottal features—marked with evidence status)
  - Vowels (height, backness, rounding, length, nasalization, diphthongs)
  - Suprasegmentals (stress, syllable weight, pitch/tone observations, phrase intonation)
- Phone vs. Phoneme distinction: track surface phones, hypothesized phonemes, and conditioning environments for allophonic variation.
- Syllable canon / templates (e.g., `CV`, `CVC`, etc. as attested) and phonotactic distribution queries.
- Minimal-pair and near-minimal-pair discovery workspace linking contrasting lexical audio side-by-side.
- Interactive browser acoustic inspection: waveform + spectrogram viewer, time-aligned phonetic segment annotations, multi-speaker pronunciation comparison, and **Praat `.TextGrid`** import/export compatibility.
- Strict rule: Every phonological classification defaults to `Provisional / Hypothesis` until promoted by verified minimal-pair and distributional evidence.

### Module 4: Descriptive Grammar & Morphosyntax Repository
Structured, evidence-linked documentation modules covering:
- **Nominal System:** Nouns, number, gender/animacy/humanness distinctions (if attested), case markers/paradigms, postpositions, classifiers/numerals, possession.
- **Pronominal & Deictic System:** Personal pronouns, inclusive vs. exclusive distinctions (if attested), demonstratives/spatial deixis, reflexives, interrogatives, indefinites.
- **Verbal System:** Verb roots, valence/causatives, tense, aspect, mood/modality, evidentiality/mirativity (if attested), subject/object agreement, polarity/negation paradigms, imperatives/prohibitives, non-finite forms (participles, converbs, infinitives).
- **Modifiers & Expressives:** Adjectives, adverbs, degree, ideophones/expressives, echo-words, partial/full reduplication, compounding, derivational morphology.
- **Syntax & Discourse:** Constituent order, alignment, coordination, relative clauses, complementation, adverbial/converbial clause chaining, information structure (topic/focus), Tail-Head linkage, conversational turn-taking, and genre-specific discourse formulas.
- **Counterexample Support:** Every grammatical description record must link both **supporting corpus examples** and **attested exceptions / counterexamples**. Never auto-generate grammar rules via AI without human linguist verification.

### Module 5: Time-Aligned Interlinear Text & Speech Corpus
Support naturally occurring and elicited texts across genres: isolated sentences, conversations, multi-party dialogues, folktales, myths, oral histories, songs/chants, procedural texts (e.g., farming, cooking, weaving), riddles, and interviews.
- **Leipzig Glossing Rules (LGR)** compliant multi-tier Interlinear Glossed Text (IGT) per utterance/segment:
  1. `tier_raw`: Original verbatim utterance transcription
  2. `tier_normalized`: Normalized/working transcription (optional)
  3. `tier_odia` / `tier_alt_script`: Odia or alternate script rendering (optional)
  4. `tier_morphemes`: Segmented morphemes (`root-SFX=CLIT`) linked to lexicon & morpheme entries
  5. `tier_gloss`: Aligned morpheme-by-morpheme grammatical/lexical glosses (with controlled LGR abbreviation glossary)
  6. `tier_translation_or`, `tier_translation_en`, `tier_translation_hi`: Free translations
- Exact `[start_ms, end_ms]` synchronization with master/access audio or video so clicking any corpus sentence plays that exact utterance.
- Speaker attribution (handling multi-speaker overlapping turns), recording context, communicative setting, village, variety, annotation completeness state, researcher notes, and **ELAN (`.eaf`)** import/export interoperability.

### Module 6: OAIS Multimedia Preservation & Streaming Archive
- Supported ingested master types: uncompressed `WAV` (24-bit/48kHz+ recommended), lossless `FLAC`, archival camera video (`MOV`/`MKV`/`MP4` lossless/high-bitrate), photographs (`RAW`/`TIFF`/`PNG`/`JPEG`), and high-DPI document/fieldnote scans (`TIFF`/`PDF/A`/`PNG`).
- Automated asynchronous ingest pipeline:
  1. Validate MIME magic bytes & file integrity
  2. Compute and persist `SHA-256` cryptographic checksum on exact master bytes
  3. Extract technical metadata (`sample_rate`, `bit_depth`, `channels`, `codec`, `duration_ms`, `resolution`, `frame_rate`, recording device/mic metadata)
  4. Commit master to immutable preservation storage bucket
  5. Transcode web access derivatives (`Opus`/`MP3` for low-bandwidth audio, streaming `MP4`/HLS for video, responsive `WebP` thumbnails, precomputed waveform peak data)—stripping sensitive GPS EXIF from public derivatives when location privacy applies
  6. Log `PREMIS` preservation events (`ingestion`, `message_digest_calculation`, `derivative_generation`, `fixity_check`)
- Periodic fixity scrubber job that re-verifies stored master hashes against recorded `SHA-256` digests and flags any bit-rot or missing objects immediately on the Preservation Dashboard.

### Module 7: Cultural, Ecological & Oral Heritage Repository
Document the living cultural world embedded in Aayut and Aawe:
- Oral traditions, origin narratives, folk stories, songs, lullabies, lamentations, proverbs, idioms, and metaphors
- Seasonal agricultural calendar, millet/highland cultivation practices, forest & Traditional Ecological Knowledge (TEK), ethnobotanical terminology, water/land classification
- Festivals, life-cycle ceremonies, ritual practices (with strict sacred/sensitive gating), customary law/kinship terminology
- Culinary heritage, traditional architecture, tools, weaving/craftsmanship, local community history, and indigenous toponymy (river, hill, forest, and hamlet names in Kashipur)
- Mandatory linked fields: contributor attribution (where permitted), village/date context, linked indigenous terminology in Module 2, media references, and explicit **Cultural Sensitivity / TK Access Policy**.

### Module 8: Offline-First Fieldwork & Session Operations System
Engineered specifically for intermittent/zero-connectivity fieldwork in rural Rayagada/Kashipur:
- Fieldwork campaigns/projects, village visit plans, speaker recruitment & consent logs, interview schedules, session checklists, recording equipment chains (recorder model, microphone, placement, environment noise notes), field notebooks, and post-session observation logs.
- **Offline-First Field Capture Mode (PWA / Local Persistence):**
  - Allow fieldworkers on phones/tablets/laptops to create session logs, capture speaker consent, record audio notes, enter lexical/elicitation items, and attach local files entirely **offline** (IndexedDB + Origin Private File System / local storage).
  - Client-generated `UUIDv7` keys + idempotency tokens + resumable chunked media uploads ensure zero duplicate records and zero data loss when syncing over weak cellular/Wi-Fi connections, with deterministic conflict resolution queues that preserve both versions if concurrent edits occur.

### Module 9: Dialectology, Cross-Variety Comparison & Geographic Mapping
- Maintain `Aayut` and `Aawe` (plus any future approved village lects via formal governance review) as distinct analytical units.
- **Comparative Workbench:** Side-by-side comparison matrices across varieties and villages for:
  - Swadesh / core semantic concepts (comparing Aayut vs. Aawe forms, IPA, audio, and morphological structure)
  - Sound correspondences and phonetic differences
  - Semantic shifts (same/similar form with distinct meanings—never assumed equivalent!)
  - Morphosyntactic paradigm differences and regional expressions
- Interactive, low-bandwidth geographic maps (PostGIS + vector/raster tiles) visualizing documented villages, lexical/phonetic variation distributions, and recording coverage—respecting speaker/village coordinate privacy policies.

### Module 10: Evidence Graph, Source Management & Epistemic Tracking
- Bibliographic & primary source registry: field sessions, community oral testimonies, archival manuscripts, government/historical gazetteers, comparative Dravidian/Odisha linguistic publications, photographs, and audio/video timestamps.
- First-class `claims` and `claim_evidence` model:
  - Every analytical claim (phonological, grammatical, semantic, historical, taxonomic, or cultural) carries one of seven mandatory **Epistemic Statuses**:
    `VERIFIED` | `SUPPORTED` | `REPORTED` | `PRELIMINARY` | `HYPOTHESIS` | `DISPUTED` | `UNRESOLVED`
  - Support **many-to-many evidence links** with explicit polarity (`CORROBORATES`, `CONTRADICTS`, `QUALIFIES`) so competing speaker judgments or scholarly interpretations are preserved side-by-side rather than erased.

### Module 11: Script, Orthography & Digital Input Research Sandbox
- Dedicated non-destructive research workspace for future community literacy decisions:
  - Document existing informal writing practices (e.g., how bilingual speakers spontaneously write Aayut/Aawe in Odia script or Roman letters on phones/notebooks).
  - Side-by-side candidate orthography definitions (Odia-based, Roman-based, IPA-pedagogical, or hybrid), mapping graphemes <-> phonemes, handling diacritics, conjuncts, nasalization, vowel length, or glottal stops.
  - Automated consistency checks (under-differentiation, over-differentiation, Unicode NFC rendering & font fallback stress tests across desktop/Android).
  - Interactive virtual keyboard / input-method prototypes and printable community readability evaluation sheets + feedback recording.
  - Never mutate underlying field transcriptions when experimenting with orthographic rules.

### Module 12: Community Revitalization & Mother-Tongue Learning Hub
- Community-facing learning resources built **exclusively from `VERIFIED` + `PUBLIC`/`COMMUNITY` approved archive records**:
  - Thematic beginner lessons (greetings, family/kinship, numbers, everyday conversation, nature & farming)
  - Audio pronunciation cards & listening discrimination exercises
  - Synchronized audio-text story reader (sentence-by-sentence playback for folktales and elders' stories)
  - Accessible grammar guides in plain Odia and English alongside linguistic reference views
  - Illustrated children's picture dictionary & printable offline PDF booklets/worksheets for Kashipur families, youth, and village teachers.

---

## 4. NORMALIZED RELATIONAL DATA ARCHITECTURE

Design a strict, normalized PostgreSQL schema (**never** a schemaless JSON blob store). Use `UUIDv7` primary keys, `ADH`/`AAY`/`AAW` human-citable unique archival codes, strict foreign keys, `CHECK` constraints, controlled vocabulary tables/enums, `UTF-8` collations, targeted B-Tree/GIN/trigram indexes, and immutable audit triggers.

### Mandatory Entity Coverage (Minimum 35 Core Entities Grouped by Domain)
1. **Taxonomy & Geography:** `languages`, `varieties`, `villages` (PostGIS geometry + privacy precision level)
2. **People, Roles & Sovereignty:** `users`, `contributors`, `speakers` (with pseudonym/privacy profile), `researchers`, `consent_records` (granular purpose flags + consent media attachment), `access_policies` (tier + embargo + TK labels)
3. **Fieldwork Operations:** `fieldwork_projects`, `collection_sessions` (offline sync metadata + idempotency key), `field_notes`, `elicitation_prompts`
4. **Lexicon:** `lexical_entries`, `lexical_senses`, `pronunciations`, `lexical_relations` (cross-variety & intra-variety), `example_sentences`, `translations`
5. **Corpus, Morphology, Grammar & Phonology:** `corpus_texts`, `corpus_utterances` (time-aligned `[start_ms, end_ms]`), `morphemes`, `utterance_gloss_tokens` (LGR interlinear alignment), `grammar_records`, `phonological_records` (segments, rules, minimal pairs)
6. **Multimedia & Digital Preservation:** `media_assets` (master vs. derivative lineage), `audio_metadata`, `video_metadata`, `image_metadata`, `documents`, `preservation_events` (PREMIS log + SHA-256 fixity history)
7. **Cultural & Oral Heritage:** `cultural_records`, `songs`, `oral_narratives`
8. **Epistemic Research, Orthography & Governance:** `research_sources`, `claims`, `evidence_records`, `annotations`, `orthographic_systems` (+ grapheme mappings), `revision_records` (immutable version diffs + workflow transitions)

**Deliverables required in repository `/docs/data-architecture/`:**
- Complete Mermaid Entity Relationship Diagram (`ERD.md`)
- Executable, migration-managed SQL schema (`migrations/`)
- Complete Data Dictionary (`DATA_DICTIONARY.md`) documenting every table, column, type, nullability, constraint, index, and security sensitivity.

---

## 5. METADATA, LINGUISTIC & PRESERVATION STANDARDS MATRIX

Evaluate and implement open standards pragmatically—documenting in `docs/06-METADATA_SPECIFICATION.md` why each standard is adopted, adapted, or deferred:
- **Descriptive & Discovery Metadata:** Dublin Core + **OLAC** (Open Language Archives Community) XML/JSON-LD endpoints; evaluate **CMDI / IMDI** session descriptors for archival harvesting.
- **Linguistic Interoperability:** **CLDF** (Cross-Linguistic Data Formats: Wordlist, StructureDataset, TextCorpus, Dictionary) export; **LIFT** (Lexicon Interchange Format) compatibility; **Leipzig Glossing Rules (LGR)**; **ELAN (`.eaf`)** time-aligned XML import/export; **Praat (`.TextGrid`)** tier export/import; **TEI** evaluation for rich narrative editions.
- **Language & Script Tags:** **BCP 47** (`kxv-x-aayut` / `qaa-x-aayut`, `kxv-x-aawe` / `qaa-x-aawe`, `or-Orya`, `en-Latn`, `hi-Deva`, `und-fonipa`) + **ISO 15919** where Romanizing Indic scripts.
- **Digital Preservation:** **OAIS (ISO 14721)** information package separation; **PREMIS v3** event logging; **SHA-256** fixity verification; **BagIt (RFC 8493)** self-contained archival export packages containing original masters + CSV/JSON/CLDF/XML metadata + checksum manifests.
- **Ethical Data Governance:** **CARE Principles** + **FAIR Principles** + **Local Contexts Traditional Knowledge (TK) Labels** readiness.

---

## 6. TECHNICAL STACK & ARCHITECTURE REQUIREMENTS

Produce an explicit **Architecture Decision Record (`docs/adr/0001-tech-stack.md`)** evaluating long-term maintainability (10–30 year horizon), open-source licensing, data integrity, low-bandwidth resilience, offline fieldwork capability, operational cost, and zero vendor lock-in.

### Reference Architecture Baseline (Justify or Improve via ADR)
- **Frontend:** **Next.js (App Router) + TypeScript**, accessible semantic HTML/ARIA components, Tailwind CSS, **Internationalization (i18n)** supporting **English** and **Odia** UI from launch (with extensible string catalogs for Aayut/Aawe community labels), Unicode-complete font stack (`Noto Sans Oriya`, `Charis SIL` / `Gentium Plus` for full IPA diacritics), and **Service Worker / IndexedDB PWA** module for offline fieldwork data capture and low-bandwidth caching.
- **Backend & Workers:** **Python (FastAPI + Pydantic v2 + SQLAlchemy 2.0 / Alembic)** *or* **Modular TypeScript Backend** (justify selection in ADR—Python/FastAPI is strongly favored if leveraging linguistic/audio tooling like `pympi-ling` for ELAN `.eaf`, `praatio` for `.TextGrid`, `pycldf`, `bagit`, and `ffmpeg`/`ffprobe` media workers). Strict OpenAPI 3.1 schema, background job queue for transcoding & SHA-256 fixity checks.
- **Database & Search:** **PostgreSQL 16+** with relational integrity constraints, **PostGIS** (for Kashipur village variation mapping), `pg_trgm` + custom Unicode-normalized search vectors (supporting exact diacritic search AND diacritic-stripped fuzzy search across IPA, Odia, Roman approximations, and English/Odia/Hindi glosses). Introduce external search engines ONLY if empirically justified.
- **Object Storage:** **S3-compatible storage** (e.g., MinIO locally / S3 or Cloudflare R2 / Backblaze B2 in cloud) configured with **two strictly separated buckets**:
  1. `adh-preservation-masters` (versioned, WORM / object-lock ready, never publicly addressable)
  2. `adh-access-derivatives` (serving public derivatives or short-lived cryptographically signed URLs for restricted tiers)
- **Infrastructure:** Reproducible `docker-compose.yml`, automated database migrations, environment-variable validation, health checks, structured audit logging, and one-command archival backup/export scripts.

---

## 7. DUAL-ENVIRONMENT PORTAL ARCHITECTURE

Build two connected yet strictly permission-isolated environments:

### A. Public Heritage & Community Portal
A dignified, fast, mobile-first, low-bandwidth-friendly public institution featuring:
1. **Home** (Mission, living heritage overview, transparent live archive counters—never fake stats)
2. **About the Archive** (Methodology, ethics, community stewardship, preservation commitment)
3. **About Aayut** (Sociolinguistic profile, Kashipur geography, current research state & open questions)
4. **About Aawe** (Independent profile, documented features, empirical relationship notes)
5. **Language & Linguistic Research** (Accessible overviews of phonology, grammar, and variation with evidence badges)
6. **Digital Dictionary** (Multi-script search, variety filter, audio playback, Odia/English/Hindi glosses, provenance citations)
7. **Audio Archive** (Curated recordings with synchronized waveforms and transcriptions)
8. **Video Archive** (Adaptive/low-bandwidth playback with time-aligned captions/glosses)
9. **Stories & Oral Traditions** (Synchronized audio-text reader with interlinear toggle)
10. **Cultural & Ecological Heritage** (Publicly approved cultural, agricultural, and toponymic records)
11. **Villages & Communities** (Privacy-safe Kashipur linguistic geography & variation explorer)
12. **Research & Publications** (Sources, methodology, downloadable open CLDF datasets where permitted)
13. **Learning Resources** (Mother-tongue lessons, audio flashcards, printable community booklets)
14. **Contribute & Community Feedback** (Guided pathway for native speakers to submit recordings, suggest corrections, or request restrictions)
15. **Governance, Consent & Takedown Policy** (Transparent stewardship charter and contact/withdrawal request workflow)

### B. Private Research, Fieldwork & Archival Workbench
Authenticated, role-gated workspace enforcing backend authorization on every query:
1. **Executive & Operational Dashboards** (4 mandatory live-query dashboards—see Section 12)
2. **Offline-Ready Fieldwork & Session Capture** (Projects, sessions, offline queue sync status, field notes)
3. **Speaker & Granular Consent Registry** (PII encryption/isolation, oral/written consent files, purpose matrices)
4. **Lexicography Workbench** (Multi-sense editor, IPA/Odia virtual input palette, duplicate detector, cross-variety linker)
5. **Corpus & Interlinear Glossing Studio** (Waveform segmenter, LGR morpheme alignment editor, ELAN/Praat import-export)
6. **Phonology & Grammar Workbench** (Inventory builder, minimal-pair linker, rule + counterexample editor)
7. **Media Vault & Fixity Monitor** (Master ingest, derivative status, SHA-256 verification runner)
8. **Evidence & Source Graph Manager** (7-status claim tracker, corroborating/contradicting links)
9. **Review, Verification & Publication Queues** (State-machine transitions, diff viewer, reviewer sign-off)
10. **Governance, User Roles, Audit Logs & BagIt/CLDF Archival Exporter**

**Zero-Leakage Mandate:** Restricted records, private speaker identities, unapproved drafts, and fuzzed village coordinates must be filtered **at the backend service/database query layer**—never hidden merely via frontend CSS/JS, and never leaked via SSR props, API pagination counts, search autocomplete, or sitemaps.

---

## 8. COMMUNITY GOVERNANCE, RBAC & GRANULAR ACCESS MATRIX

Implement enforceable Role-Based + Policy-Based Access Control (`RBAC` + `ABAC`):

### System Roles
1. `PUBLIC_VISITOR` — Accesses only `PUBLISHED` + `PUBLIC` tier records and derivatives.
2. `COMMUNITY_MEMBER` — Verified Kashipur/Aayut/Aawe community member; accesses `COMMUNITY_ONLY` materials, submits pronunciations/stories/corrections, participates in orthography feedback.
3. `SPEAKER_CONTRIBUTOR` — Views all records tied to their own contributions and manages consent/withdrawal requests.
4. `CULTURAL_STEWARD` (Community Elder / Council Reviewer) — Approves cultural/TK classifications, embargoes, community access, and immediate cultural restrictions.
5. `FIELD_RESEARCHER` — Captures fieldwork sessions, uploads masters, creates drafts and annotations within assigned projects.
6. `LEAD_LINGUIST` — Reviews linguistic verification queues, approves lexical/phonological/corpus analyses.
7. `DIGITAL_ARCHIVIST` — Manages storage fixity, PREMIS events, backups, and BagIt/CLDF preservation exports.
8. `SYSTEM_ADMIN` — Manages infrastructure, security, and user role assignments (still subject to immutable audit logging).

### Six Enforceable Access Tiers (Coupled to Purpose-Specific Consent Flags)
1. `PUBLIC` — Openly viewable/playable on the public portal under contributor-approved license.
2. `COMMUNITY_ONLY` — Accessible only to authenticated community members and stewards.
3. `RESEARCHER_RESTRICTED` — Accessible to vetted researchers under non-redistribution agreement.
4. `EMBARGOED` — Locked until an explicit `embargo_until` date or manual Cultural Steward release.
5. `CULTURALLY_SENSITIVE` — Governed by specific Traditional Knowledge rules (ritual, sacred, clan, gender, or seasonal restrictions); excluded from general search and bulk exports.
6. `PRIVATE_OR_WITHDRAWN` — Strictly limited to archival/governance custodians for legal/provenance continuity; purged from all portals and public derivatives.

### Mandatory Consent Purpose Flags (Stored Explicitly per `consent_record`, Defaulting to `FALSE`)
- `permit_recording`
- `permit_archival_preservation`
- `permit_community_access`
- `permit_researcher_access`
- `permit_public_web_publication`
- `permit_educational_adaptation`
- `permit_named_attribution` (if `FALSE`, enforce pseudonymization everywhere)
- `permit_ai_and_computational_use` (**strictly `FALSE` by default; explicit informed opt-in + community governance approval required**)

---

## 9. MULTILINGUAL SEARCH, DISCOVERY & ETHICAL AI BOUNDARIES

### Research-Grade Search & Cross-Variety Analysis
- Unified + faceted search by: headword (Aayut/Aawe), Odia/English/Hindi meaning, IPA substring/phonetic class, Odia script, fuzzy Romanization, variety, village, speaker (permission-gated), part of speech, grammatical category, semantic/cultural domain, collection date range, source, epistemic status, verification workflow state, and media availability.
- **Cross-Variety Analytical Guardrail:** In all Aayut <-> Aawe comparison views, label relationships strictly according to evidence (`Observed Form Similarity`, `Candidate Cognate [Hypothesis]`, `Verified Cognate`, `Shared Contact Loan`, `Distinct Lexical Root`, `Semantic Divergence`)—never auto-equating similar forms.

### Ethical Language Technology & Future Computational Readiness
- Design clean, structured, machine-readable schemas so community-approved subsets can eventually support speech search, forced alignment, morphological analyzers, spellcheckers, keyboards, and mother-tongue learning tools.
- **Hard Guardrails:**
  1. Never expose records where `permit_ai_and_computational_use = false` or `access_tier != PUBLIC/APPROVED` in NLP/ML dataset exports, `robots.txt`/crawler feeds, or training pipelines.
  2. Any future computational assistance (e.g., draft acoustic alignment or gloss suggestions) must write exclusively to a quarantined `machine_suggestions` table clearly badged `UNVERIFIED MACHINE SUGGESTION` and require explicit human linguist review before entering canonical linguistic tables.

---

## 10. QUALITY ASSURANCE, STATE MACHINE & VALIDATION GATES

### Mandatory Record Lifecycle State Machine
`DRAFT` -> `SUBMITTED` -> `UNDER_REVIEW` <-> `NEEDS_CORRECTION` -> `VERIFIED` -> `APPROVED_FOR_PUBLICATION` -> `PUBLISHED`
*(Plus orthogonal immediate transitions from any state to `RESTRICTED` or `WITHDRAWN` with mandatory reason logging.)*

### Automated Pre-Transition Validation Rules (Enforced on Backend)
A record **cannot** transition to `VERIFIED`, `APPROVED_FOR_PUBLICATION`, or `PUBLISHED` if ANY check fails:
1. Missing primary `variety_id` (`Aayut` vs. `Aawe` ambiguity check)
2. Missing or expired `consent_record`, or target access tier exceeds granted consent flags
3. Linked `media_asset` missing master object or missing verified `SHA-256` checksum
4. Non-NFC Unicode sequences or malformed control characters in transcription/IPA/Odia fields
5. Unattributed claim/entry lacking session, researcher, or source provenance
6. Duplicate candidate collision (same variety + normalized form + POS + overlapping sense) not explicitly resolved as homophone or variant
7. Unverified machine-generated field left unreviewed

---

## 11. SECURITY, RELIABILITY, UX & CULTURAL DIGNITY

- **Security & Recovery:** Argon2id password hashing / secure token sessions, CSRF/XSS/SQLi protection, strict RBAC middleware on all API routes, rate limiting, MIME + magic-byte file upload validation, short-lived signed URLs for protected media, encrypted secrets outside Git, immutable append-only audit logs, and automated database + object-storage backup/restore scripts **verified by an automated restore test**.
- **Performance & Low-Bandwidth Resilience:** Optimized for mobile devices and rural 3G/intermittent networks in Odisha—minimal JS bundle, server-rendered HTML where appropriate, paginated/streamed queries, lightweight `Opus`/`MP3` audio streaming (with optional lossless download for researchers), clear offline/sync indicators, keyboard navigation, and **WCAG 2.2 AA** accessibility.
- **Visual & Cultural Dignity:** Use a refined, warm, editorial/institutional typographic aesthetic (museum & scholarly archive quality). **Strictly avoid** exoticizing clichés, generic "tribal" clip-art, AI-generated fake Indigenous portraits, or flashy animations. Let authentic typography (Latin + IPA + Odia), clear provenance, acoustic waveforms, and genuine community contributions take center stage.

---

## 12. FOUR REQUIRED LIVE DASHBOARDS (100% REAL DATABASE QUERIES)

Every counter, progress bar, and alert on these four workbench dashboards must compute dynamically from real PostgreSQL tables (**zero hardcoded numbers or mock charts**):

1. **Archive Overview Dashboard:** Total lexical entries (broken down by Aayut vs. Aawe), documented speakers, documented villages, audio masters, video masters, corpus texts & glossed utterances, cultural records, verified vs. draft counts, pending review queue depth, restricted/embargoed counts, and overall preservation health score.
2. **Linguistic Documentation Dashboard:** Aayut vs. Aawe coverage balance, core elicitation semantic-domain completion %, audio pronunciation coverage %, phonological inventory verification progress, grammar topic attestation progress, and corpus interlinear glossing completion %.
3. **Fieldwork Operations Dashboard:** Active fieldwork projects, completed sessions, pending scheduled interviews, offline/queued uploads awaiting sync, speaker consent completion status, and field records flagged `NEEDS_CORRECTION`.
4. **Digital Preservation & Fixity Dashboard:** Total managed master & derivative assets, missing-object count, `SHA-256` checksum mismatch failures, time since last full fixity scrub, last verified backup/export timestamp, storage utilization by bucket, and recent `PREMIS` events.

---

## 13. LIVING INSTITUTIONAL DOCUMENTATION SUITE

Maintain concise, accurate, implementation-synchronized documentation under `/docs/` (every document must match actual code, schemas, and scripts—never vaporware):
1. `01-PROJECT_CHARTER.md`
2. `02-REQUIREMENTS_SPECIFICATION.md`
3. `03-LINGUISTIC_DOCUMENTATION_POLICY.md` (including ground-zero Aayut/Aawe elicitation & non-conflation protocols)
4. `04-COMMUNITY_GOVERNANCE_POLICY.md`
5. `05-CONSENT_AND_DATA_ACCESS_POLICY.md` (including oral informed consent template & TK tiers)
6. `06-METADATA_SPECIFICATION.md` (OLAC, CLDF, LIFT, ELAN, Praat, PREMIS, BagIt, BCP 47)
7. `07-DATABASE_SCHEMA.md` (linked to live SQL migrations)
8. `08-ENTITY_RELATIONSHIP_DIAGRAM.md` (Mermaid ERD)
9. `09-DATA_DICTIONARY.md`
10. `10-API_SPECIFICATION.md` (synchronized with OpenAPI schema)
11. `11-SYSTEM_ARCHITECTURE.md` (with Mermaid architecture & data-flow diagrams + ADRs)
12. `12-SECURITY_DESIGN.md`
13. `13-BACKUP_AND_RECOVERY_PLAN.md` (with tested restore verification procedure)
14. `14-DIGITAL_PRESERVATION_PLAN.md` (OAIS SIP/AIP/DIP & fixity scrubbing)
15. `15-QUALITY_ASSURANCE_AND_TESTING_PLAN.md`
16. `16-DEPLOYMENT_OPERATIONS_GUIDE.md`
17. `17-MANUAL_ADMINISTRATOR_AND_ARCHIVIST.md`
18. `18-MANUAL_FIELD_RESEARCHER_AND_LINGUIST.md`
19. `19-MANUAL_COMMUNITY_CONTRIBUTOR_AND_STEWARD.md`
20. `20-DATA_IMPORT_EXPORT_AND_MIGRATION_PLAN.md` (CLDF / ELAN / Praat / BagIt)
21. `21-LONG_TERM_SUSTAINABILITY_PLAN.md`
22. `22-IMPLEMENTATION_LOG_AND_RISK_REGISTER.md` (live phase tracker, architectural decisions, open linguistic/governance questions)

---

## 14. ENGINEERING DISCIPLINE & EXECUTION PROTOCOL

### Mandatory Engineering Rules
1. **Inspect First:** Always inspect existing repository files, environment tools, and datasets before creating or editing anything. Never overwrite or mutate user-supplied raw recordings or notes.
2. **Migration-Driven Schema:** Every database change goes through versioned, reversible migrations.
3. **Backend-Enforced Security:** Validate all inputs, enforce Unicode NFC normalization, enforce RBAC + consent + access-tier filtering in backend services/queries, and write automated security/leakage tests proving restricted items never appear in public endpoints or search results.
4. **End-to-End Workflow Testing:** Write and run automated tests covering schema constraints, consent/access-tier enforcement, workflow state transitions, Unicode/IPA/Odia search, SHA-256 fixity checks, CLDF/BagIt export integrity, and offline sync idempotency. Never claim a feature works without executing verification checks.
5. **State Continuity:** Update `docs/22-IMPLEMENTATION_LOG_AND_RISK_REGISTER.md` at the completion of every phase so progress, completed tests, and unresolved community/linguistic questions remain crystal clear.

### Phased Execution Roadmap & Gate Protocol
Execute the build systematically across 8 controlled phases—completing each phase's exit criteria before advancing:

- **Phase 0 — Workspace Audit, Governance & Architecture Blueprint:** Inspect workspace for any existing notes/recordings (if none exist, initialize Ground-Zero baseline cleanly); produce Executive Assessment, ADR Tech Stack Report, System Architecture, Linguistic Non-Conflation Policy (`Aayut` vs. `Aawe`), Risk Register, and explicit Open Questions list for community stewards.
- **Phase 1 — Relational Data Model & Standards Foundation:** Deliver complete 35+ entity SQL migrations, Mermaid ERD, Data Dictionary, controlled vocabularies, BCP 47 & Dual-ID (`UUIDv7` + Archival ID) generators, and Unicode NFC utilities.
- **Phase 2 — Core Backend, Auth, RBAC/Consent Engine & OAIS Storage:** Implement backend API foundation, authentication, 8-role RBAC + 6-tier consent enforcement engine, immutable audit/revision trails, dual-bucket master/derivative storage service, and SHA-256 + PREMIS logging.
- **Phase 3 — Core Linguistic, Media & Fieldwork Modules:** Implement Lexicon (Module 2), Multimedia Vault & Waveform/Transcode Pipeline (Module 6), Corpus/IGT with LGR + ELAN/Praat adapters (Module 5), Phonology Lab (Module 3), Grammar Repository (Module 4), Cultural Heritage (Module 7), and Offline-First Fieldwork & Elicitation Bootstrapper (Module 1 & Module 8).
- **Phase 4 — Verification Engine, Epistemic Graph & Cross-Variety Analytics:** Implement 7-status Claims/Evidence Graph (Module 10), lifecycle state machine + pre-publication validators, Aayut <-> Aawe Comparative Workbench & PostGIS Village Variation Maps (Module 9), and the 4 Live Database-Backed Dashboards.
- **Phase 5 — Public Heritage Portal & Workbench UI:** Build the dignified, accessible, low-bandwidth, bilingual (English/Odia + IPA) 15-section Public Heritage Portal, Orthography Sandbox (Module 11), Mother-Tongue Learning Hub (Module 12), and the full Private Research & Curatorial Workbench.
- **Phase 6 — Digital Preservation, Archival Export & Disaster Recovery:** Implement periodic fixity scrubber, self-contained **BagIt (RFC 8493)** + **CLDF** + **LIFT** export/import packages, backup scripts, and execute an automated restore + checksum verification test.
- **Phase 7 — End-to-End Verification, Security Audit & Institutional Documentation Completion:** Run full automated test suite (including zero-leakage privacy tests and zero-fake-data assertions), finalize all 22 living `/docs/` manuals, and verify clean startup.

### Immediate Execution Directive
Begin immediately with **Phase 0**:
1. Inspect the workspace thoroughly.
2. Create the foundational architecture, linguistic data model, 35+ entity schema/ERD, technology ADR, governance/consent matrix, and risk/open-questions register in `/docs/`.
3. Proceed methodically phase-by-phase through **Phase 1 -> Phase 7**, running real database migrations, automated tests, and build checks at every gate, without fabricating a single word of linguistic data, until the complete **Aayut Digital Heritage** platform and its documentation suite are built, verified, and operational.
