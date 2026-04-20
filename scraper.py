import os
import json
import requests
import gspread
from datetime import datetime, timedelta
from google.oauth2.service_account import Credentials

PH_TOKEN  = os.environ["PH_TOKEN"]
SHEET_ID  = os.environ["SHEET_ID"]
creds_json = json.loads(os.environ["GOOGLE_CREDS_JSON"])

scopes = ["https://www.googleapis.com/auth/spreadsheets"]
creds  = Credentials.from_service_account_info(creds_json, scopes=scopes)
gc     = gspread.authorize(creds)
sheet  = gc.open_by_key(SHEET_ID).sheet1

yesterday = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%dT00:00:00Z")

QUERY = """
query($date: DateTime) {
  posts(order: VOTES, postedAfter: $date, first: 50) {
    edges { node {
      name tagline votesCount commentsCount
      url website description createdAt
      thumbnail { url }
      topics { edges { node { name } } }
      makers { name }
    }}
  }
}
"""

resp = requests.post(
    "https://api.producthunt.com/v2/api/graphql",
    json={"query": QUERY, "variables": {"date": yesterday}},
    headers={"Authorization": f"Bearer {PH_TOKEN}", "Content-Type": "application/json"}
)

posts = resp.json()["data"]["posts"]["edges"]
print(f"Fetched {len(posts)} products")

existing = sheet.col_values(9)

rows = []
for edge in posts:
    p = edge["node"]
    row = [
        p["createdAt"][:10],
        p["name"],
        p["tagline"],
        p["votesCount"],
        p["commentsCount"],
        ", ".join(t["node"]["name"] for t in p["topics"]["edges"]),
        p["makers"][0]["name"] if p["makers"] else "",
        p.get("website") or "",
        p["url"],
        p["thumbnail"]["url"] if p["thumbnail"] else "",
        (p.get("description") or "")[:300]
    ]
    if row[8] not in existing:
        rows.append(row)

if rows:
    sheet.append_rows(rows, value_input_option="USER_ENTERED")
    print(f"✅ {len(rows)} new rows written!")
else:
    print("Nothing new to add today.")
