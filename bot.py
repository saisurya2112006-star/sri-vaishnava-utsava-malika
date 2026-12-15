import asyncio
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import discord

IST = ZoneInfo("Asia/Kolkata")


def load_events():
    with open("events.json", "r", encoding="utf-8") as f:
        return json.load(f).get("events", [])


def render(event):
    lines = [
        "🌸 **Śrī Vaiṣṇava Utsava Mālikā**",
        "📅 **Tomorrow's observance**",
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

    # At 12:00 AM IST, announce observances for the following calendar date.
    target = datetime.now(IST).date() + timedelta(days=1)

    events = load_events()
    excluded = {"ekadashi", "dwadashi"}
    matches = [
        e for e in events
        if e.get("date") == target.isoformat()
        and e.get("category", "").strip().lower() not in excluded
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
            else:
                for event in matches:
                    await channel.send(render(event))
                if not matches:
                    print(f"No verified observances for {target.isoformat()}.")
        finally:
            await client.close()

    await client.start(token)


if __name__ == "__main__":
    asyncio.run(main())
