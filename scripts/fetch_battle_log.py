import urllib.request
import urllib.parse
import json
import sys
import os

# Add root folder to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from clashml.config import TOKEN, PLAYER_TAG

# URL encode player tag (replace # with %23)
encoded_tag = urllib.parse.quote(PLAYER_TAG)
url = f"https://api.clashroyale.com/v1/players/{encoded_tag}/battlelog"

req = urllib.request.Request(url)
req.add_header("Authorization", f"Bearer {TOKEN}")

print(f"Requesting battle log for player {PLAYER_TAG} using urllib...")
try:
    with urllib.request.urlopen(req) as response:
        status_code = response.getcode()
        print(f"Response status code: {status_code}")
        if status_code == 200:
            data = json.loads(response.read().decode('utf-8'))
            
            # Resolve data directory path
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            output_path = os.path.join(base_dir, "data", "battle_log.json")
            
            with open(output_path, "w") as f:
                json.dump(data, f, indent=4)
            print(f"Success! Battle log saved to '{output_path}'.")
        else:
            print(f"Unexpected status code: {status_code}")
except urllib.error.HTTPError as e:
    print(f"HTTP Error: {e.code}")
    print(e.read().decode('utf-8'))
except Exception as e:
    print(f"An error occurred: {e}")
