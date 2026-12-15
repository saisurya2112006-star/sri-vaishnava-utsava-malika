import asyncio
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import discord

IST = ZoneInfo("Asia/Kolkata")
LEDGER_PATH = Path("sent_events.json")


def load_events():
    with open("events.json", "r", encoding="utf-8") as f:
        return json.load(f).get("events", [])


def load_sent_ids():
    if not LEDGER_PATH.exists():
        return set()
    try:
        return set(json.loads(LEDGER_PATH.read_text(encoding="utf-8")).get("sent_ids", []))
    except (json.JSONDecodeError, OSError):
        raise RuntimeError("sent_events.json is unreadable; refusing to send to avoid duplicates.")


def save_sent_ids(sent_ids):
    data = {"sent_ids": sorted(sent_ids)}
    LEDGER_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def event_id(event):
    # Stable identity: same date + canonical event identity (or title when no canonical ID is supplied) is treated as the same event.
    identity = event.get("canonical_id") or event.get("title", "").strip().casefold()
    raw = "|".join([
        event.get("date", "").strip(),
        identity,
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def is_excluded(event):
    category = event.get("category", "").strip().casefold()
    title = event.get("title", "").strip().casefold()
    return any(word in category or word in title for word in ("ekadashi", "ekādaśī", "dwadashi", "dvādaśī"))


def render(event):
    lines = [
        "🌸 **Śrī Vaiṣṇava Utsava Mālikā**",
        "📅 **Today's observance**",
        f"🙏 **{event['title']}**",
        f"**Category:** {event.get('category', 'Śrī Vaiṣṇava observance')}",
    ]
    if event.get("details"):
        lines.append(event["details"])
    lines.append(f"**Calendar source:** {event['source']}")
    lines.append("\n*Śrīmate Rāmānujāya Namaḥ*")
    return "\n".join(lines)


async def main():
    token = os.environ["DISCORD_TOKEN"]
    channel_id = int(os.environ["DISCORD_CHANNEL_ID"])
    target = datetime.now(IST).date()
    events = load_events()
    sent_ids = load_sent_ids()

    matches = [
        e for e in events
        if e.get("date") == target.isoformat() and not is_excluded(e)
    ]

    intents = discord.Intents.default()
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        try:
            channel = client.get_channel(channel_id) or await client.fetch_channel(channel_id)
            if os.environ.get("TEST_MODE", "").lower() == "true":
                await channel.send(
                    "🌸 **Śrī Vaiṣṇava Utsava Mālikā**\n"
                    "✅ Test message: the bot has successfully connected to this channel.\n"
                    "*Śrīmate Rāmānujāya Namaḥ* 🙏"
                )
                return

            for event in matches:
                key = event_id(event)
                if key in sent_ids:
                    print(f"Already announced; skipping: {event['title']}")
                    continue
                await channel.send(render(event))
                sent_ids.add(key)
                save_sent_ids(sent_ids)
                print(f"Announced: {event['title']}")

            if not matches:
                print(f"No verified observances for {target.isoformat()}.")
        finally:
            await client.close()

    await client.start(token)


if __name__ == "__main__":
    asyncio.run(main())
