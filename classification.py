import os
import time

import pandas as pd
from dotenv import load_dotenv
from googleapiclient.discovery import build


"""
Themenklassifikation via YouTube Data API v3
=======================================================
Dieses Skript reichert den bereinigten Watchverlauf mit offiziellen YouTube-
Kategorien an (z.B. "Gaming", "Education", "Science & Technology").

Was passiert hier:
  1. Bereinigte CSV aus Phase 1 laden (watch_history_clean.csv)
  2. Alle bekannten Video-IDs in 50er-Batches aufteilen
  3. Pro Batch einen API-Call an die YouTube Data API v3 schicken
  4. categoryId aus der Antwort auf einen lesbaren Namen mappen
  5. Ergebnis als video_categories.csv speichern
  6. Kategorien per Merge zurück in den Haupt-DataFrame bringen

Warum YouTube API statt manueller Klassifikation:
  → 17.800 Videos, nur ~356 API-Requests nötig, bleibt im kostenlosen Kontingent
  → Offizielle Kategorien, kein Vorwissen über den Datensatz nötig

Input:  watch_history_clean.csv  (Output aus Phase 1)
        .env                     (YOUTUBE_API_KEY=...)
Output: video_categories.csv    (video_id + yt_category)
"""


# ── Setup ─────────────────────────────────────────────────────────────────────
load_dotenv()
api_key = os.getenv("YOUTUBE_API_KEY")
youtube = build("youtube", "v3", developerKey=api_key)

# YouTube-Kategorie-IDs → Namen (globale Mapping-Tabelle)
CATEGORY_MAP = {
    "1":  "Film & Animation",
    "2":  "Autos & Vehicles",
    "10": "Music",
    "15": "Pets & Animals",
    "17": "Sports",
    "18": "Short Movies",
    "19": "Travel & Events",
    "20": "Gaming",
    "21": "Videoblogging",
    "22": "People & Blogs",
    "23": "Comedy",
    "24": "Entertainment",
    "25": "News & Politics",
    "26": "Howto & Style",
    "27": "Education",
    "28": "Science & Technology",
    "29": "Nonprofits & Activism",
}

# ── Daten laden ───────────────────────────────────────────────────────────────
df = pd.read_csv("watch_history_clean.csv")

# Nur Videos mit bekannter ID (gelöschte Videos haben keine)
video_ids = df.loc[df["is_deleted"] == False, "video_id"].dropna().unique().tolist()
print(f"Videos zum Abrufen: {len(video_ids):,}")

# ── Batch-Abfrage (50 IDs pro Request) ───────────────────────────────────────
def fetch_categories(video_ids: list) -> dict:
    """Gibt {video_id: category_name} zurück."""
    results = {}
    batches = [video_ids[i:i+50] for i in range(0, len(video_ids), 50)]

    for i, batch in enumerate(batches):
        response = youtube.videos().list(
            part="snippet",
            id=",".join(batch)
        ).execute()

        for item in response.get("items", []):
            vid_id     = item["id"]
            cat_id     = item["snippet"].get("categoryId", "")
            cat_name   = CATEGORY_MAP.get(cat_id, "Other")
            results[vid_id] = cat_name

        if (i + 1) % 10 == 0:
            print(f"  {i+1}/{len(batches)} Batches abgerufen...")
            time.sleep(0.5)  # kurze Pause um Rate Limits zu vermeiden

    return results

print("Starte API-Abfrage...")
category_lookup = fetch_categories(video_ids)
print(f"Fertig: {len(category_lookup):,} Videos klassifiziert")

# ── Ergebnis als DataFrame ────────────────────────────────────────────────────
categories_df = pd.DataFrame(
    list(category_lookup.items()),
    columns=["video_id", "yt_category"]
)


# %%


df_classified = pd.merge(df, categories_df, on="video_id", how="left")
print(f"Vorher: {len(df[~df['channel'].isna()]):,} Zeilen im finalen DataFrame")
print(f"Fertig: {len(df_classified[~df_classified['channel'].isna()]):,} Zeilen im finalen DataFrame")

# %%
# ── Speichern ─────────────────────────────────────────────────────────────────
categories_df.to_csv("video_categories.csv", index=False)
print("Gespeichert: video_categories.csv")
print(categories_df["yt_category"].value_counts())