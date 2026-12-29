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
def render_item(item,index):
    lines=[f"**{index}. {item['canonical_name']}**"]
    if len(item["titles"])>1: lines.append("**Also listed as:** "+"; ".join(item["titles"]))
    if item["categories"]: lines.append("**Category:** "+" / ".join(item["categories"]))
    if item["details"]: lines.extend("• "+str(detail) for detail in item["details"])
    lines.append("**Calendar source(s):**")
    lines.extend("• "+s for s in item["sources"])
    return "\n".join(lines)

def deduplicate_announcement_items(items):
    """Defensive guard: one numbered entry per event_id and announcement group."""
    output=[];seen_events=set();seen_groups=set()
    for item in items:
        event_id=item.get("event_id")
        group_id=item.get("announcement_group_id")
        if event_id and event_id in seen_events:
            continue
        if group_id and group_id in seen_groups:
            continue
        if event_id: seen_events.add(event_id)
        if group_id: seen_groups.add(group_id)
        output.append(item)
    return output


def render_batches(items,target_date,limit=2000):
    items=deduplicate_announcement_items(items)
    header=f"🌸 **Śrī Vaiṣṇava Utsava Mālikā**\n📅 **{date.fromisoformat(target_date).strftime('%d %B %Y')} — Today's Observances**"
    closing="*Śrīmate Rāmānujāya Namaḥ* 🙏"
    batches=[];current=[];current_length=len(header)+2+len(closing)
    for index,item in enumerate(items,1):
        block=render_item(item,index);extra=len(block)+2
        if current and current_length+extra>limit:
            batches.append((header+"\n\n"+"\n\n".join(x[0] for x in current)+"\n\n"+closing,[x[1] for x in current]))
            current=[];current_length=len(header)+2+len(closing)
        if current_length+extra>limit:
            raise ValueError(f"Single observance exceeds Discord's {limit}-character message limit: {item['canonical_name']}")
        key=announcement_key({"claim_id":item["claim_ids"][0],"announcement_group_id":item.get("announcement_group_id"),"date":item["date"],"date_basis":item["date_basis"],"source_region":item["region"]})
        current.append((block,key));current_length+=extra
    if current: batches.append((header+"\n\n"+"\n\n".join(x[0] for x in current)+"\n\n"+closing,[x[1] for x in current]))
    return batches
async def main():
    token=os.environ.get("DISCORD_TOKEN");channel_value=os.environ.get("DISCORD_CHANNEL_ID")
    if not token or not channel_value: raise RuntimeError("DISCORD_TOKEN and DISCORD_CHANNEL_ID are required")
    override=os.environ.get("TARGET_DATE")
    target=date.fromisoformat(override).isoformat() if override else datetime.now(IST).date().isoformat()
    events=load_events();announcements=select_announcements(events,target);sent=load_sent_ids()
    pasuram=daily_pasuram(target)
    if os.environ.get("DRY_RUN","").lower()=="true":
        print(f"DRY RUN {target}: {len(announcements)} eligible announcement(s)")
        if pasuram: print("--- Tiruppāvai ---\n"+render_pasuram(pasuram))
        for message,_ in render_batches(announcements,target): print("---\n"+message)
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
            unsent=[item for item in announcements if announcement_key({"claim_id":item["claim_ids"][0],"announcement_group_id":item.get("announcement_group_id"),"date":item["date"],"date_basis":item["date_basis"],"source_region":item["region"]}) not in sent]
            if unsent:
                batches=render_batches(unsent,target)
                for message,keys in batches:
                    await channel.send(message)
                    sent.update(keys)
                    save_sent_ids(sent)
                print(f"Announced {len(unsent)} observance(s) in {len(batches)} message(s)")
            else:
                print(f"No new verified observances for {target}; pending records withheld.")

        finally: await client.close()
    await client.start(token)
if __name__=="__main__": asyncio.run(main())
