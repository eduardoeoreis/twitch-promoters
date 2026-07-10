import requests
import json

client_id = 'kimne78kx3ncx6brgo4mv6wki5h1ko' # public twitch client id

query = '''
query {
    user(login: "sauercrowdtv") {
        channel {
            socialMedias {
                id
                name
                title
                url
            }
        }
        panels {
            __typename
            ... on DefaultPanel {
                description
                title
                linkURL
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
print(json.dumps(response.json(), indent=2))
