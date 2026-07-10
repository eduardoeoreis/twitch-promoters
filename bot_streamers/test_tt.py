import requests
import re
import json

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
r = requests.get('https://twitchtracker.com/gaules/statistics', headers=headers)
print("Status:", r.status_code)
# Procurar por arrays JavaScript que pareçam dados do highcharts
# Exemplo: data: [ [timestamp, value], ... ]
matches = re.findall(r'data:\s*(\[\[.*?\]\])', r.text)
print("Found data arrays:", len(matches))
if matches:
    print(matches[0][:200])
