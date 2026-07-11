import os
import sys
import argparse
import urllib.request

HF_URL = "https://huggingface.co/datasets/raymond9326/clash-royale-battles/resolve/main/"
DEFAULT_DB = "clash_royale.db"
DEFAULT_CSV = "clash_royale_battles.csv"

def download_file(filename, output_dir):
    url = HF_URL + filename
    dest_path = os.path.join(output_dir, filename)
    
    print(f"Downloading {filename} from Hugging Face...")
    print(f"URL: {url}")
    print(f"Destination: {dest_path}")
    
    # Ensure directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # Request headers to resemble a standard browser user-agent
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        
        with urllib.request.urlopen(req) as response:
            meta = response.info()
            file_size = meta.get("Content-Length")
            if file_size:
                file_size = int(file_size)
                file_size_mb = file_size / (1024 * 1024)
                print(f"File size: {file_size_mb:.2f} MB")
            else:
                print("File size unknown")
                file_size = None
                
            with open(dest_path, 'wb') as f:
                downloaded = 0
                block_size = 1024 * 1024  # 1MB blocks
                
                while True:
                    buffer = response.read(block_size)
                    if not buffer:
                        break
                    
                    downloaded += len(buffer)
                    f.write(buffer)
                    
                    if file_size:
                        percent = downloaded * 100.0 / file_size
                        downloaded_mb = downloaded / (1024 * 1024)
                        sys.stdout.write(f"\rProgress: {downloaded_mb:.2f} MB / {file_size_mb:.2f} MB ({percent:.2f}%)")
                        sys.stdout.flush()
                    else:
                        downloaded_mb = downloaded / (1024 * 1024)
                        sys.stdout.write(f"\rProgress: {downloaded_mb:.2f} MB downloaded...")
                        sys.stdout.flush()
                        
            print("\nDownload completed successfully!")
            
    except Exception as e:
        print(f"\nError downloading file: {e}")
        if os.path.exists(dest_path):
            os.remove(dest_path)
        sys.exit(1)

# List of known game modes for bulk downloads
GAME_MODES = [
    "Ladder", "Ranked1v1_NewArena2", "Crazy_Arena", "Ranked1v1_NewArena",
    "CW_Battle_1v1", "Showdown_Friendly", "Challenge_AllCards_EventDeck_NoSet",
    "TripleElixir_Ladder", "7xElixir_Ladder", "Friendly", "Draft_Competitive",
    "PickMode", "Tournament", "DraftMode", "ClassicDecks_Friendly",
    "Touchdown_ClanWar", "Event_RestlessDead", "RampUpElixir_Ladder",
    "TripleElixir_Friendly", "7xElixir_Friendly", "MirrorDeck_Friendly",
    "TripleElixir_Tournament", "Touchdown_Draft", "Rage_Ladder",
    "Overtime_Friendly", "DraftMode_Princess", "Overtime_Tournament",
    "DraftModeInsane", "RampUpElixir_Friendly", "DoubleElixir_Friendly",
    "Heist_Friendly", "Rage_Friendly", "FloodHounds_Draft",
    "Friendly_FixedDeckOrder", "DoubleElixir"
]

def main():
    parser = argparse.ArgumentParser(description="Download large dataset files for Clash Royale ML from Hugging Face.")
    parser.add_argument(
        "--file", 
        choices=["db", "csv", "both", "modes", "all"], 
        default="csv", 
        help="Specify which file to download: SQLite database ('db'), CSV export ('csv'), split game mode CSVs ('modes'), 'both' (db+csv), or 'all' (db+csv+modes). (default: csv)"
    )
    parser.add_argument(
        "--mode",
        nargs="+",
        help="Specify one or more particular game mode CSV files to download (e.g., 'Ladder', 'Ranked1v1_NewArena2')"
    )
    args = parser.parse_args()
    
    # Locate project root and data directory
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    
    # Process main file requests
    if args.file in ("db", "both", "all"):
        download_file(DEFAULT_DB, data_dir)
        
    if args.file in ("csv", "both", "all"):
        download_file(DEFAULT_CSV, data_dir)
        
    # Process game mode specific files
    if args.mode:
        for mode in args.mode:
            # Sanitize name to match output format
            sanitized_mode = "".join(c for c in mode if c.isalnum() or c in ("_", "-"))
            filename = f"clash_royale_battles_{sanitized_mode}.csv"
            download_file(filename, data_dir)
    elif args.file in ("modes", "all"):
        print(f"Downloading split game mode CSV files ({len(GAME_MODES)} modes)...")
        for mode in GAME_MODES:
            filename = f"clash_royale_battles_{mode}.csv"
            download_file(filename, data_dir)

if __name__ == "__main__":
    main()
