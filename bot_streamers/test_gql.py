import requests
import json

client_id = 'kimne78kx3ncx6brgo4mv6wki5h1ko' # public twitch client id

query = '''
query {
    user(login: "sauercrowd") {
        channel {
            socialMedias {
                id
                name
                title
                url
            }
        }
    }
}
'''

headers = {
    'Client-ID': client_id,
    'Content-Type': 'application/json'
}

response = requests.post('https://gql.twitch.tv/gql', headers=headers, json={'query': query})
print(response.json())
