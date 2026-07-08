from urllib.parse import urlparse, parse_qs
import pandas as pd

"""
Phase 1 – Daten verstehen & bereinigen
=======================================
Dieses Skript liest den YouTube-Watchverlauf aus dem Google Takeout Export
(test_youtube_data.json) ein und bereitet ihn für alle weiteren Analysen vor.

Was passiert hier:
  1. JSON einlesen und in einen pandas DataFrame umwandeln
  2. Kanalname und Kanal-URL aus dem verschachtelten "subtitles"-Feld extrahieren
  3. Video-ID aus der Watch-URL herausziehen
  4. Zeitstempel in ein echtes Datumsformat konvertieren + Hilfsspalten ableiten
  5. Gelöschte Videos kennzeichnen (kein Eintrag mehr in der URL)
  6. Duplikate entfernen
  7. Erste Statistiken ausgeben (Anzahl Videos, Zeitraum, Top-Kanäle, ...)
  8. Sauberen DataFrame als watch_history_clean.csv speichern
     → Diese CSV ist die Grundlage für Phase 2 (Themenklassifikation)

Input:  test_youtube_data.json  (Google Takeout Export)
Output: watch_history_clean.csv (bereinigter Datensatz)
"""


df = pd.read_json("test_youtube_data.json", encoding="utf-8")
# ── 2. Helper Functions (Boilerplate) ─────────────────────────────────────────
def extract_channel(subtitles):
    if isinstance(subtitles, list) and subtitles:
        return subtitles[0].get("name"), subtitles[0].get("url")
    return None, None

def extract_video_id(url):
    if not isinstance(url, str):
        return None
    params = parse_qs(urlparse(url).query)
    ids = params.get("v")
    return ids[0] if ids else None

df["title"] = df["title"].str.removeprefix("Watched ")
df["video_id"] = df["titleUrl"].apply(extract_video_id)

# zwei neue Spalten erstellen: "channel" und "channel_url"
df[["channel", "channel_url"]] = df["subtitles"].apply(
    lambda x: pd.Series(extract_channel(x))
)

# "time"-Spalte konvertieren → dann date, year, month (Period "M"), week (Period "W") ableiten
df["time"]  = pd.to_datetime(df["time"], format="ISO8601", utc=True)
df["date"]  = df["time"].dt.date
df["year"]  = df["time"].dt.year
df["month"] = df["time"].dt.to_period("M")
df["week"]  = df["time"].dt.to_period("W")


#Bool-Spalte "is_deleted" → True wenn video_id fehlt (= gelöschtes Video)
df["is_deleted"] = df["video_id"].isna()


# ── Duplikate entfernen 
dupes_before = len(df)
df = df.drop_duplicates(subset=["video_id", "time"], keep="first")
dupes_removed = dupes_before - len(df)


# Statistische Kennzahlen 
total        = len(df)
date_min   = df["time"].min().date() 
date_max   = df["time"].max().date()

n_channels    = df["channel"].nunique()
missing_ch    = df["channel"].isna().sum()
n_deleted     = df["is_deleted"].sum()
months_span   = (df["time"].max() - df["time"].min()).days / 30.44
avg_per_month = total / months_span

print(f"Gesamtzahl Videos: {total:,}")
# Nach TODO B/D einkommentieren:
print(f"Zeitraum: {date_min} bis {date_max}")
print(f"Kanäle: {n_channels:,} | Fehlend: {missing_ch} | Gelöscht: {n_deleted} | Ø/Monat: {avg_per_month:.1f}")


# Top 20 Kanäle nach Anzahl Videos 
top_channels = (
    df["channel"]
    .value_counts()
    .head(20)
    .reset_index()
    .rename(columns={"channel": "Kanal", "count": "Videos"})
)
print(top_channels.to_string(index=False))

# ── Videos pro Monat (Boilerplate) ───────────────────────────────────────────
# Erst einkommentieren wenn TODO B erledigt ist:
monthly = df.set_index("time").resample("ME")["video_id"].count()
print(monthly.head(6))

# export
keep_cols = ["title", "channel", "channel_url", "video_id", "titleUrl",
              "time", "date", "year", "month", "week", "is_deleted"]
df[keep_cols].to_csv("watch_history_clean.csv", index=False)

