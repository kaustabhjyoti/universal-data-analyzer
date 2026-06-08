import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ── Load & Clean ───────────────────────────────────────
df = pd.read_csv("netflix_titles.csv")

# Fix date
df["date_added"] = pd.to_datetime(df["date_added"].str.strip(), errors="coerce")
df["year_added"] = df["date_added"].dt.year

# Fill missing countries
df["country"] = df["country"].fillna("Unknown")
df["director"] = df["director"].fillna("Not Listed")

# Separate duration for Movies vs TV Shows
df["minutes"] = df[df["type"] == "Movie"]["duration"].str.replace(" min", "").astype(float)
df["seasons"] = df[df["type"] == "TV Show"]["duration"].str.replace(" Season", "").str.replace("s", "").astype(float)

# ── Style ──────────────────────────────────────────────
sns.set_theme(style="whitegrid")

# ══════════════════════════════════════════════════════
# INSIGHT 1 — Movies vs TV Shows
# ══════════════════════════════════════════════════════
type_counts = df["type"].value_counts()

print("=== MOVIES vs TV SHOWS ===")
print(type_counts)

plt.figure(figsize=(6, 6))
plt.pie(type_counts.values, labels=type_counts.index,
        autopct="%1.1f%%", colors=["#E50914", "#221F1F"],
        textprops={"color": "white", "fontsize": 13})
plt.title("Netflix — Movies vs TV Shows", fontsize=16, fontweight="bold")
plt.tight_layout()
plt.savefig("netflix_chart1_type.png", dpi=150)
plt.show()
print("✅ Chart 1 saved!")

# ══════════════════════════════════════════════════════
# INSIGHT 2 — Content Added Per Year
# ══════════════════════════════════════════════════════
yearly = df["year_added"].value_counts().sort_index()
yearly = yearly[yearly.index >= 2015]   # focus on recent years

print("\n=== CONTENT ADDED PER YEAR ===")
print(yearly)

plt.figure(figsize=(10, 5))
sns.lineplot(x=yearly.index, y=yearly.values,
             marker="o", linewidth=2.5, color="#E50914")
plt.title("Content Added to Netflix Per Year", fontsize=16, fontweight="bold")
plt.xlabel("Year")
plt.ylabel("Number of Titles")
plt.tight_layout()
plt.savefig("netflix_chart2_yearly.png", dpi=150)
plt.show()
print("✅ Chart 2 saved!")

# ══════════════════════════════════════════════════════
# INSIGHT 3 — Top 10 Countries
# ══════════════════════════════════════════════════════

# Some titles have multiple countries — take the first one
df["primary_country"] = df["country"].str.split(",").str[0].str.strip()
top_countries = df["primary_country"].value_counts().head(10)

print("\n=== TOP 10 COUNTRIES ===")
print(top_countries)

plt.figure(figsize=(10, 5))
sns.barplot(x=top_countries.values, y=top_countries.index, palette="Reds_r")
plt.title("Top 10 Countries on Netflix", fontsize=16, fontweight="bold")
plt.xlabel("Number of Titles")
plt.ylabel("Country")
plt.tight_layout()
plt.savefig("netflix_chart3_countries.png", dpi=150)
plt.show()
print("✅ Chart 3 saved!")

# ══════════════════════════════════════════════════════
# INSIGHT 4 — Top 10 Genres
# ══════════════════════════════════════════════════════

# Each title has multiple genres — split and count all
genres = df["listed_in"].str.split(", ").explode()
top_genres = genres.value_counts().head(10)

print("\n=== TOP 10 GENRES ===")
print(top_genres)

plt.figure(figsize=(10, 5))
sns.barplot(x=top_genres.values, y=top_genres.index, palette="Blues_r")
plt.title("Top 10 Genres on Netflix", fontsize=16, fontweight="bold")
plt.xlabel("Number of Titles")
plt.ylabel("Genre")
plt.tight_layout()
plt.savefig("netflix_chart4_genres.png", dpi=150)
plt.show()
print("✅ Chart 4 saved!")

# ══════════════════════════════════════════════════════
# INSIGHT 5 — Ratings Distribution
# ══════════════════════════════════════════════════════
ratings = df["rating"].value_counts().head(8)

print("\n=== RATINGS ===")
print(ratings)

plt.figure(figsize=(10, 5))
sns.barplot(x=ratings.index, y=ratings.values, palette="Oranges_r")
plt.title("Content by Rating", fontsize=16, fontweight="bold")
plt.xlabel("Rating")
plt.ylabel("Number of Titles")
plt.tight_layout()
plt.savefig("netflix_chart5_ratings.png", dpi=150)
plt.show()
print("✅ Chart 5 saved!")

print("\n🎉 All 5 Netflix charts saved!")