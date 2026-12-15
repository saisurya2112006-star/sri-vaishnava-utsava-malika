# Śrī Vaiṣṇava Utsava Mālikā

**SVM — A Garland of Divine Celebrations**  
A Discord calendar bot for Śrī Vaiṣṇava observances.

## Calendar policy
- Region: Andhra Pradesh.
- Scope: Jayanthis / appearance celebrations of **all recognised avatāras of Śrī Mahāviṣṇu**, and no other deity's Jayanthis.
- Include the avatāra Jayanthis only when their observance is supported by a reliable Śrī Vaiṣṇava calendar or official temple / maṭham announcement. Do not invent or assume dates.
- Calendar authorities: Ahobila Maṭham and Parakāla Maṭham.
- If dates differ, retain both dates and clearly identify the source; never silently merge them.
- Exclude Āḻvār and Ācārya Thirunakṣatrams, general temple utsavams, Dhanurmasam / daily Tiruppāvai, and unrelated deity festivals.
- Exclude Ekadashi and Dwadashi; those are handled by the separate Sri Ekadashi Seva bot.
- Do not post political, celebrity, land-dispute, or unrelated news.

## Notifications
- Previous evening: 6:00 PM IST.
- Event day: 6:00 AM IST.
- Add dates to `events.json` only after verification against a relevant sampradāya calendar or official temple / maṭham announcement.

## Setup
1. Create a Discord bot application and invite it to your server with permission to send messages.
2. Open **Settings → Secrets and variables → Actions** in this repository.
3. Add repository secrets:
   - `DISCORD_TOKEN` — bot token (never share it in chat).
   - `DISCORD_CHANNEL_ID` — destination channel ID.
4. GitHub Actions runs the bot twice daily (6 AM and 6 PM IST).

## Event data
See `events.json`. Each event needs a date in `YYYY-MM-DD`, title, category, and source attribution. If authorities differ, create separate entries with clear source labels.

Dates are intentionally not pre-filled until verified.
