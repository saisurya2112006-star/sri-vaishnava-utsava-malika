# Śrī Vaiṣṇava Utsava Mālikā

**SVM — A Garland of Divine Celebrations**  
A Discord calendar bot for Śrī Vaiṣṇava observances.

## Calendar policy
- Region: Andhra Pradesh.
- Scope: **all relevant Śrī Vaiṣṇava and Bhagavān Śrīman Nārāyaṇa-related observances**.
- Include all recognised Viṣṇu avatāra Jayanthis / appearance days; Āḻvār Thirunakṣatrams; Śrī Vaiṣṇava Ācārya Thirunakṣatrams; important sampradāya observances; and verified utsavams, Brahmotsavams, and special sevas at Divya Deśams and other significant Vaiṣṇava temples.
- Include Dhanurmasam and daily Tiruppāvai observances when applicable.
- Cover events across the Śrī Vaiṣṇava tradition, not only a short fixed list. Use the relevant regional and sampradāya calendar traditions, and clearly identify the calendar/source for each date.
- Calendar authorities: Ahobila Maṭham and Parakāla Maṭham. Also follow the official TTD (Tirumala Tirupati Devasthanams) calendar and the official Śrī Sītārāmacandra Swāmy temple, Bhadrachalam calendar for their respective observances and temple utsavams. Use official temple announcements for other temple-specific events.
- If dates differ, retain both dates and clearly identify the source; never silently merge them.
- Add dates to `events.json` only after verification against a relevant sampradāya calendar or official temple / maṭham announcement. Never invent or assume dates.
- Exclude Ekadashi and Dwadashi; those are handled by the separate Sri Ekadashi Seva bot.
- Do not post political, celebrity, land-dispute, or unrelated news.

## Notifications
- The scheduled workflow runs once daily at **12:00 AM IST**.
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
4. GitHub Actions runs the bot daily at 12:00 AM IST.

## Event data and source archive
See `events.json`. Each event needs a date in `YYYY-MM-DD`, title, category, and source attribution. If authorities differ, create separate entries with clear source labels.

Keep annual source snapshots in a `calendars/` folder, named by authority and year (for example, `ahobila-matham/2026-2027.pdf` or an ICS export). Record the publication date, calendar year, region, and any corrections. Do not infer missing dates from generic festival websites.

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

