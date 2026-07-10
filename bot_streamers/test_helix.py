import bot

token = bot.get_twitch_access_token()
client_id = bot.TWITCH_CLIENT_ID

import requests
headers = {
    'Client-ID': client_id,
    'Authorization': f'Bearer {token}'
}
response = requests.get('https://api.twitch.tv/helix/users?login=sauercrowd', headers=headers)
print(response.json())
