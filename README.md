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
