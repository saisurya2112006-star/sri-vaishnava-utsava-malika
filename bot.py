import asyncio,json,os
from datetime import datetime,date
from pathlib import Path
from zoneinfo import ZoneInfo
import discord
from event_logic import select_announcements,validate_dataset,announcement_key
from tiruppavai import daily_pasuram,render_pasuram
IST=ZoneInfo("Asia/Kolkata")
LEDGER_PATH=Path("sent_events.json")
def load_events():
    with open("events.json",encoding="utf-8") as f: payload=json.load(f)
    if payload.get("schema_version")!=2: raise RuntimeError("events.json must use schema_version 2")
    if payload.get("timezone")!="Asia/Kolkata" or payload.get("region")!="Andhra Pradesh": raise RuntimeError("Calendar timezone/region metadata is invalid")
    errors=validate_dataset(payload.get("events"))
    if errors: raise RuntimeError("Calendar validation failed: "+"; ".join(errors))
    return payload["events"]
def load_sent_ids():
    if not LEDGER_PATH.exists(): return set()
    try:
        data=json.loads(LEDGER_PATH.read_text(encoding="utf-8"));ids=data.get("sent_ids")
        if not isinstance(ids,list) or not all(isinstance(x,str) for x in ids): raise ValueError("sent_ids must be strings")
        return set(ids)
    except (json.JSONDecodeError,OSError,ValueError) as exc: raise RuntimeError("sent_events.json invalid; refusing to send") from exc
def save_sent_ids(ids):
    tmp=LEDGER_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"sent_ids":sorted(ids)},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(LEDGER_PATH)
def render(item):
    lines=["🌸 **Śrī Vaiṣṇava Utsava Mālikā**","📅 **Today's observance**",f"🙏 **{item['canonical_name']}**"]
    if len(item["titles"])>1: lines.append("**Also listed as:** "+"; ".join(item["titles"]))
    if item["categories"]: lines.append("**Category:** "+" / ".join(item["categories"]))
    if item["details"]:
        lines.extend("• "+str(detail) for detail in item["details"])
    lines.append("**Calendar source(s):**");lines.extend("• "+s for s in item["sources"])
    lines.append("\n*Śrīmate Rāmānujāya Namaḥ*");return "\n".join(lines)
async def main():
    token=os.environ.get("DISCORD_TOKEN");channel_value=os.environ.get("DISCORD_CHANNEL_ID")
    if not token or not channel_value: raise RuntimeError("DISCORD_TOKEN and DISCORD_CHANNEL_ID are required")
    override=os.environ.get("TARGET_DATE")
    target=date.fromisoformat(override).isoformat() if override else datetime.now(IST).date().isoformat()
    events=load_events();announcements=select_announcements(events,target);sent=load_sent_ids()
    pasuram=daily_pasuram(target)
    if os.environ.get("DRY_RUN","").lower()=="true":
        print(f"DRY RUN {target}: {len(announcements)} eligible announcement(s)")
        for item in announcements: print("---\n"+render(item))
        return
    client=discord.Client(intents=discord.Intents.default())
    @client.event
    async def on_ready():
        try:
            channel=client.get_channel(int(channel_value)) or await client.fetch_channel(int(channel_value))
            if os.environ.get("TEST_MODE","").lower()=="true":
                await channel.send("🌸 **Śrī Vaiṣṇava Utsava Mālikā**\n✅ Connection test passed. No calendar announcements were sent.\n*Śrīmate Rāmānujāya Namaḥ* 🙏");return
            if pasuram:
                key="tiruppavai:"+target
                if key not in sent:
                    await channel.send(render_pasuram(pasuram));sent.add(key);save_sent_ids(sent)
                    print("Announced Tiruppāvai pāsuram "+str(pasuram["number"]))
                else: print("Tiruppāvai already announced; skipping")
            for item in announcements:
                key=announcement_key({"claim_id":item["claim_ids"][0],"announcement_group_id":item.get("announcement_group_id"),"date":item["date"],"date_basis":item["date_basis"],"source_region":item["region"]})
                if key in sent: print("Already announced; skipping: "+item["canonical_name"]);continue
                await channel.send(render(item));sent.add(key);save_sent_ids(sent)
                print("Announced: "+item["canonical_name"])
            if not announcements: print(f"No verified observances for {target}; pending records withheld.")
        finally: await client.close()
    await client.start(token)
if __name__=="__main__": asyncio.run(main())
