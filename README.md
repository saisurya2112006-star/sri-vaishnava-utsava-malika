# Śrī Vaiṣṇava Utsava Mālikā

**SVM — A Garland of Divine Celebrations**  
A Discord calendar bot for Śrī Vaiṣṇava observances.

## Calendar policy
- Region: Andhra Pradesh.
- Scope: **all relevant Śrī Vaiṣṇava and Bhagavān Śrīman Nārāyaṇa-related observances**.
- Include all recognised Viṣṇu avatāra Jayanthis / appearance days; Āḻvār Thirunakṣatrams; Śrī Vaiṣṇava Ācārya Thirunakṣatrams; important sampradāya observances; and verified utsavams, Brahmotsavams, and special sevas at Divya Deśams and other significant Vaiṣṇava temples.
- Include Dhanurmasam and daily Tiruppāvai observances when applicable.
- Cover events across the Śrī Vaiṣṇava tradition, not only a short fixed list. Use the relevant regional and sampradāya calendar traditions, and clearly identify the calendar/source for each date.
- Calendar authorities: Parakāla Maṭham. Also follow the official TTD (Tirumala Tirupati Devasthanams) calendar and the official Śrī Sītārāmacandra Swāmy temple, Bhadrachalam calendar for their respective observances and temple utsavams. Use official temple announcements for other temple-specific events.
- If dates differ, retain both dates and clearly identify the source; never silently merge them.
- Add dates to `events.json` only after verification against a relevant sampradāya calendar or official temple / maṭham announcement. Never invent or assume dates.
- Exclude Ekadashi and Dwadashi; those are handled by the separate Sri Ekadashi Seva bot.
- Do not post political, celebrity, land-dispute, or unrelated news.

## Notifications
- The announcement workflow runs **hourly**. Each run checks the current India calendar date, so a delayed or failed run can be retried later on the same festival day.
- It announces events dated for that same calendar day (not the previous or following day).
- Ekadashi and Dwadashi entries are excluded because the separate Sri Ekadashi Seva bot handles them.
- The bot uses a curated, version-controlled calendar snapshot in `events.json`. Once an annual calendar is transcribed and verified, announcements do **not** depend on the source website being online or updated on the event day.
- Annual calendar PDFs / ICS files and official temple schedules should be archived with their year and source details. Website notices are used to verify changes and one-off additions, not as a requirement for the midnight announcement to work.
- `sent_events.json` is the persistent announcement ledger. An event is recorded after Discord accepts its message; later workflow runs skip that event. Workflow runs are serialized to avoid overlapping sends.
- If an authority publishes a revised date before the event, update the calendar entry deliberately. Do not silently overwrite conflicting dates from another authority.


## Event identity and same-day reconciliation

SVM must never identify an event by its display name or civil date alone. A shared date is not evidence that two observances are the same, and different names are not evidence that they are different.

Every calendar record should preserve:
- `event_id`: stable identity for the underlying observance, only assigned when the identity is supported.
- `canonical_name`: preferred display-independent name, where established.
- `name_variants`: source-specific spellings, transliterations, titles, and alternate names.
- `event_type`: for example, Thirunakshatram, Jayanthi, Utsavam, Seva, or procession.
- `date` and `date_basis`: civil date plus the relevant tithi, nakshatra, sunrise/location or calendar rule when available.
- `authority`, `source_url`, `source_year`, and `source_label`: provenance for every date claim.
- `relationship`: whether a record is an alias of an observance, a component of a larger festival, or a distinct event.

### Reconciliation rules
1. **Alias / same observance:** Merge records under one `event_id` only when authoritative source context establishes that the names refer to the same observance. Preserve every source's original name and date claim.
2. **Different observances on one date:** Keep separate `event_id` values and announce both, even if the date, deity, temple, or festival season is shared.
3. **Festival and components:** Keep a parent festival and its separately meaningful components linked by `parent_event_id`; do not collapse a procession, Kalyanotsavam, or seva into the parent if the source treats it as a distinct observance.
4. **Conflicting dates:** Keep separate source-specific date claims. Do not resolve a disagreement by majority vote or by choosing a generic Panchangam. Prefer the authority responsible for that observance, and label unresolved differences clearly.
5. **Uncertain identity:** Do not merge automatically. Mark the records `needs_review` and preserve both until evidence is available.
6. **Deduplication:** Deduplicate announcements by stable event identity + date claim + source context, not by title alone. An alias from a second source should enrich provenance rather than erase the original record. Distinct events must never be suppressed merely because their titles or dates look similar.
7. **Corrections:** Retain an audit trail of old and new dates, the source that issued the correction, and when SVM detected it.

### Example
If two authorities use different names for the same Āḻvār Thirunakṣatram and confirm the same underlying observance, SVM may store both names as variants of one event. If another Ācārya Thirunakṣatram falls on that same date, it remains a second event and receives its own announcement. If a temple lists a procession as part of a Brahmotsavam, it is linked as a component rather than assumed to be a synonym.

The reconciliation engine must prefer **not merging** over an unsupported merge. A false merge can hide a real observance; a temporary duplicate with transparent source labels is safer than losing an event.

## Setup
1. Create a Discord bot application and invite it to your server with permission to send messages.
2. Open **Settings → Secrets and variables → Actions** in this repository.
3. Add repository secrets:
   - `DISCORD_TOKEN` — bot token (never share it in chat).
   - `DISCORD_CHANNEL_ID` — destination channel ID.
4. GitHub Actions checks the bot hourly; the persistent ledger prevents duplicate festival announcements.

## Event data and source archive
See `events.json`. Each event needs a date in `YYYY-MM-DD`, title, category, and source attribution. If authorities differ, create separate entries with clear source labels.

Keep annual source snapshots in a `calendars/` folder, named by authority and year (for example, `parakala-matham/2026-2027.pdf` or an ICS export). Record the publication date, calendar year, region, and any corrections. Do not infer missing dates from generic festival websites.

The current event list is only partially populated. It is not yet a complete annual calendar. A full calendar must be transcribed from the annual source documents and checked for conflicts before being treated as complete.

## Runtime verification and safe announcement policy

- Every event record has a stable `event_id`; every dated source statement has its own `claim_id`.
- Names are aliases only when maintainers explicitly assign the same `event_id`. The bot never merges events by matching titles.
- Distinct `event_id` values remain distinct even when their dates and titles match.
- Different dates for the same `event_id` remain separate date claims, preserving regional/source disagreements.
- Festival components use an explicit `relationship` object and are not collapsed into the parent event.
- Only records with `review_status: "verified"` are eligible for Discord announcements. `needs_review`, `rejected`, and `superseded` records are withheld.
- Legacy calendar entries were migrated as `needs_review`. This is deliberate: existing data must be checked against its named authority before it can be announced as confirmed.
- CI compiles the Python files, runs identity regression tests, validates all event records, and checks claim-ID uniqueness on every push and pull request.
- Passing software tests proves the code behaves as specified; it does not prove that a calendar date is religiously or regionally correct. Calendar claims require source-level review.



## Schema v2 and validation controls

- Each event has an explicit source claim: authority, source URL where available, source label, source region, and date basis.
- Missing source years remain null; they are never guessed from the event date.
- Event identity and announcement grouping are separate. Records are not merged merely because titles or event IDs match.
- A reviewer must explicitly set \`identity_status: "verified"\` and \`review_status: "verified"\`, provide a verification method, reviewer, timestamp, and (when appropriate) an \`announcement_group_id\` before an event can be announced.
- Legacy records remain unverified. Extracted source metadata is not proof that a date is correct.
- Dataset validation checks claim-ID uniqueness, schema, parent existence, self-parent links, parent cycles, and unsafe reuse of unreviewed identities.
- Run \`python -m event_logic --validate events.json\` to validate the calendar file.
- Set \`DRY_RUN=true\` to print eligible messages without connecting to Discord. \`TARGET_DATE=YYYY-MM-DD\` selects a date for controlled testing.
- GitHub scheduled workflows are best-effort and may be delayed. Public repositories can have scheduled workflows disabled after 60 days without repository activity. Exact 00:00:00 delivery cannot be guaranteed by GitHub Actions; monitor workflow runs and keep the repository active.

The calendar remains incomplete. the full TTD Panchangam, Bhadrachalam's official annual schedule, complete Ācārya lineage coverage, the full set of relevant Viṣṇu avatāra Jayanthis, and comprehensive Divya Deśam utsavams still require source acquisition and review. Fourteen selected December 2026 TTD date claims and three Parakāla Maṭham Acharya dates are verified; all other legacy claims remain withheld until their relevant primary calendars are checked.


## Source monitoring (availability only)

A daily GitHub Actions job checks the configured primary and secondary source URLs, records HTTP reachability, final URL, sampled-content fingerprints and detected page changes in `source_status.json`. A changed or unavailable source is a review signal only: the monitor never changes event dates, verifies a festival, or publishes announcements. Human/source-authority review remains required. The monitor also runs when its own configuration changes on `main`.

The Bhadrachalam calendar currently has secondary-reported pending claims for the December 2026 Adhyayanotsavam period, Teppotsavam and Vilasotsavams. The 2027 Śrī Rāma Navamī date has been added as a secondary Hyderabad Panchangam claim. None of these are eligible for Discord announcements until primary temple confirmation.

The annual calendar is not complete: the full TTD Panchangam has not been transcribed; the official Bhadrachalam 2027 programme is not yet available; and the 2027 Āḻvār/Ācārya secondary date lists still need primary-calendar reconciliation.


## Automatic Panchanga engine (new)

SVM now includes a Drik Panchanga calculation pipeline using the `drik-panchanga` Python package (Swiss Ephemeris based). It generates daily location-specific Panchanga snapshots for Tirupati, Bhadrachalam, Warangal, Srirangam and Ahobilam. The initial horizon starts on 1 January 2027 and extends nine years beyond the generation year. The annual GitHub Actions workflow refreshes the rolling horizon; it can also be run manually with a chosen date range.

Generated data includes sunrise/sunset, tithi, paksha, nakṣatra, amānta māsa and the calculation profile. These are astronomical calculations, not proof of a Śrī Vaiṣṇava festival date.

### Festival rule registry and safe autonomy

`festival_rules.json` is the separate rule registry. Each rule must carry the issuing authority, source URL, region, and explicit date-selection conditions, including local sunrise/tithi/nakṣatra handling. The registry intentionally starts empty. A generic Panchanga engine cannot decide every Maṭham's Thirunakṣatram, Jayanti or temple utsavam conventions.

The system's automation policy is fail-closed: generated Panchanga facts and any future rule-derived candidates remain unverified until the relevant Sampradāya/temple rule has been sourced and approved. The generator never upgrades a candidate to verified and never announces a festival solely because a tithi or nakṣatra matched. This prevents confidently publishing the wrong religious date.

The first milestone is automated astronomical data generation. The next milestone is populating the rule registry from the actual Parakāla, TTD and Bhadrachalam annual calendars, then adding source-specific calendar adapters. Public source monitoring is already separate and does not treat a page change as a verified correction.

## Authority registry and calendar-file import

- `calendar_sources.json` is the source-of-truth inventory for primary Maṭham/temple authorities and secondary cross-checks. It records coverage, access restrictions, acquisition status and the rule that source availability is not event verification.
- TTD's official notice confirms that its 2027 calendars are available through TTD's official booking channel and sales centres. The notice does not itself contain the complete festival dates; the actual calendar still needs to be acquired and reviewed.
- `calendar_import.py` imports an authorised ICS file into a separate review-only candidate file. It does not modify `events.json`, verify claims, merge event identities, or send Discord messages.
- The daily Parakāla importer now synchronizes dates from the **official Parakāla Maṭham India Thirunakshatra & Aradhana Dates table** into `events.json`. These records are eligible for automatic verification because the issuing Maṭham itself publishes the dated list. The sync is idempotent, preserves existing records, records provenance, and runs again daily so newly published annual dates are added without manual entry.
- Secondary city Panchangams, generic festival sites, and dates inferred from astronomical tithi/nakṣatra calculations remain review-only. TTD annual Panchangam and Bhadrachalam temple programmes still need their own reliable source adapters before they can be automatically promoted.
- Annual PDFs/ICS imports remain candidates unless the source is an authoritative dated publication with an unambiguous date and observance. Timed ICS entries are flagged for timezone review.

## Operational limits

SVM is designed for long-term maintenance, but no GitHub Actions schedule can promise exact-minute delivery or lifelong uptime. Scheduled runs can be delayed or disabled by GitHub inactivity policies; keep the repository active, monitor Actions, and test the Discord connection. The bot's actual delivery also depends on valid Discord credentials, channel permissions, GitHub availability and a functioning Discord service. A manual workflow dispatch in TEST_MODE sends only a connection-test message, not calendar announcements.


## Daily Tiruppāvai posting

For the 2026–27 season, the bot maps the 30 pāsurams in order to the configured 30-day Dhanurmasam window (16 December 2026–14 January 2027). Each daily Discord post links directly to the corresponding original-text page and its explanation on Ramanuja Dasa; SVM does not rehost or alter the Tamil text. The daily post has its own date-based ledger key, so a rerun will not send it twice. The 30-day date mapping is a bot configuration and should be checked against the local temple's published recitation schedule before reuse in another year.

Source for the sequence and pāsuram titles: https://www.ramanujadasa.com/en/texts/tiruppavai/
TTD's published Dhanurmasam notice confirms the seasonal Tiruppāvai recitation at Tirumala; local temple recitation dates may differ: https://news.tirumala.org/significance-of-andal-sri-godai-tiruppavai-pasura-parayanam-_-%E0%B0%A4%E0%B0%BF%E0%B0%B0%E0%B1%81%E0%B0%AA%E0%B1%8D%E0%B0%AA%E0%B0%BE%E0%B0%B5%E0%B1%88-%E0%B0%AA%E0%B0%BE%E0%B0%B6%E0%B1%81%E0%B0%B0/

## Automatic TTD annual Panchangam discovery

A separate daily workflow runs `ttd_import.py`. It searches the official TTD e-Publications Panchangam listing, selects the newest year-labelled TTD edition, follows its official publication page to the PDF, downloads it, records source hashes and extracts available PDF text into `source_candidates/ttd.json`. The year is discovered from the publication title; no year is hard-coded, so later annual editions (2027–28, 2028–29, and onward) are detected automatically when TTD lists them.

**Important limitation:** the currently listed 2026–27 Telugu PDF uses text encoding that does not extract as readable Telugu in the PDF text layer. The importer therefore stores a review snapshot and extraction diagnostics only. It does not guess dates, mark OCR output verified, or add uncertain dates to `events.json`. TTD dates become announcement-eligible only after the observance/date can be reliably checked against the official publication or a clear official TTD notice. The Discord announcement workflow remains unchanged and will announce verified TTD records once added.
