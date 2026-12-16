"""Daily Tiruppavai sequence for the published 2026-27 Dhanurmasam window.

The original Tamil text and explanations remain on the linked source page;
SVM links to that page rather than rehosting an unreviewed transcription.
"""
from datetime import date

START = date(2026, 12, 16)
END = date(2027, 1, 14)
SOURCE_BASE = "https://www.ramanujadasa.com/en/scriptures/tiruppavai/pasuram-"
PASURAMS = [
    "Margazhi Thingal", "Vaiyaththu Vaazhvirgal", "Oongi Ulagalanda",
    "Aazhi Mazhai Kanna", "Maayanai Mannu", "Pullum Silambina Kaan",
    "Keesu Keesu Endru", "Keezh Vaanam Vellendru", "Thoomani Maadathu",
    "Notru Chuvarkkam", "Katrukkaravai", "Kanaiththu Ilam Katru",
    "Pullin Vaai Keendanai", "Ungal Puzhakkadai", "Elle Ilangiliye",
    "Nayakanaai Nindra", "Ambarame Thanneere", "Undhu Madakalitran",
    "Kuththu Vilakkeriya", "Muppaththu Moovar", "Yetra Kalangal",
    "Anganmaa Gnaalaththu", "Maari Malai Muzhainjil", "Andru Iv Ulagam",
    "Oruthi Maganaai", "Maale Manivanna", "Koodaarai Vellum",
    "Karavaigal Pin Sendru", "Chitram Chirukaale", "Vangak Kadal Kadaintha",
]


def daily_pasuram(day):
    """Return the date's one-based pasuram record, or None outside the window."""
    day = date.fromisoformat(day) if isinstance(day, str) else day
    if day < START or day > END:
        return None
    number = (day - START).days + 1
    if number > len(PASURAMS):
        return None
    return {
        "number": number,
        "title": PASURAMS[number - 1],
        "date": day.isoformat(),
        "url": f"{SOURCE_BASE}{number:02d}/",
    }


def render_pasuram(item):
    """Render clean Discord Markdown with real line breaks and a named link."""
    link = f"[Open the original Tamil pāsuram and explanation]({item['url']})"
    return (
        "🌸 **Śrī Āṇḍāḷ Tiruppāvai — Dhanurmasam**\n"
        f"📜 **Pāsuram {item['number']:02d}/30: {item['title']}**\n"
        f"{link}\n"
        "*Śrīmate Rāmānujāya Namaḥ* 🙏"
    )
