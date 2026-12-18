import requests

BASE = "http://34.100.195.217:8083"
URL = BASE + "/graphql"
s = requests.Session()
s.get(BASE + "/", timeout=10)

def gql(query):
    return s.post(URL, json={"query": query}, timeout=15).json()

print(gql('mutation { updateMetadata(metadataJson: "{\\"debug_mode\\": true}") { ok } }'))
print(gql("mutation { promoteToManager { newRole } }"))
print(gql("{ companySecret }"))