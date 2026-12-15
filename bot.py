import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import discord

from event_logic import select_announcements

IST = ZoneInfo("Asia/Kolkata")
LEDGER_PATH = Path("sent_events.json")


def load_events():
    with open("events.json", "r", encoding="utf-8") as f:
        payload = json.load(f)
    if payload.get("timezone") != "Asia/Kolkata":
        raise RuntimeError("events.json timezone must be Asia/Kolkata")
    if not isinstance(payload.get("events"), list):
        raise RuntimeError("events.json must contain an events list")
    return payload["events"]


def load_sent_ids():
    if not LEDGER_PATH.exists():
        return set()
    try:
        payload = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        ids = payload.get("sent_ids")
        if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids):
            raise ValueError("sent_ids must be a list of strings")
        return set(ids)
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        raise RuntimeError("sent_events.json is unreadable or invalid; refusing to send.") from exc


def save_sent_ids(sent_ids):
    data = {"sent_ids": sorted(sent_ids)}
    temporary = LEDGER_PATH.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(LEDGER_PATH)


def render(item):
    lines = [
        "🌸 **Śrī Vaiṣṇava Utsava Mālikā**",
        "📅 **Today's observance**",
        f"🙏 **{item['canonical_name']}**",
    ]
    if len(item["titles"]) > 1:
        lines.append("**Also listed as:** " + "; ".join(item["titles"]))
    if item["categories"]:
        lines.append("**Category:** " + " / ".join(item["categories"]))
    if item["details"]:
        lines.extend(item["details"])
    lines.append("**Calendar source(s):**")
    lines.extend(f"• {source}" for source in item["sources"])
    lines.append("\n*Śrīmate Rāmānujāya Namaḥ*")
    return "\n".join(lines)


async def main():
    token = os.environ["DISCORD_TOKEN"]
    channel_id = int(os.environ["DISCORD_CHANNEL_ID"])
    target = datetime.now(IST).date().isoformat()
    events = load_events()
    announcements = select_announcements(events, target)
    sent_ids = load_sent_ids()

    intents = discord.Intents.default()
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        try:
            channel = client.get_channel(channel_id) or await client.fetch_channel(channel_id)
            if os.environ.get("TEST_MODE", "").lower() == "true":
                await channel.send(
                    "🌸 **Śrī Vaiṣṇava Utsava Mālikā**\n"
                    "✅ Connection test passed. No calendar announcements were sent.\n"
                    "*Śrīmate Rāmānujāya Namaḥ* 🙏"
                )
                return
            for item in announcements:
                key = __import__("event_logic").announcement_key({
                    "event_id": item["event_id"], "date": item["date"],
                    "date_basis": item["date_basis"], "region": item["region"]
                })
                if key in sent_ids:
                    print(f"Already announced; skipping: {item['canonical_name']}")
                    continue
                await channel.send(render(item))
                sent_ids.add(key)
                save_sent_ids(sent_ids)
                print(f"Announced: {item['canonical_name']}")
            if not announcements:
                print(f"No verified observances for {target}; unverified records are intentionally withheld.")
        finally:
            await client.close()

    await client.start(token)


if __name__ == "__main__":
    asyncio.run(main())
