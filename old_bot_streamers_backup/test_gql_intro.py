import requests
import json

client_id = 'kimne78kx3ncx6brgo4mv6wki5h1ko' # public twitch client id

query = '''
query {
    __type(name: "User") {
        fields {
            name
        }
    }
}
'''

headers = {
    'Client-ID': client_id,
    'Content-Type': 'application/json'
}

response = requests.post('https://gql.twitch.tv/gql', headers=headers, json={'query': query})
data = response.json()
print([f["name"] for f in data["data"]["__type"]["fields"]])
