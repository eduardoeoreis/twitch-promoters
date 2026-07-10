import bot

token = bot.get_twitch_access_token()
client_id = bot.TWITCH_CLIENT_ID

import requests
headers = {
    'Client-ID': client_id,
    'Authorization': f'Bearer {token}'
}
response = requests.get('https://api.twitch.tv/helix/search/channels?query=sauercrowd', headers=headers)
data = response.json()
print("Search results:")
for ch in data.get('data', []):
    print(f"Login: {ch['broadcaster_login']}, Name: {ch['display_name']}")
