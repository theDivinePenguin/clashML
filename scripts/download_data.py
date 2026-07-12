import os
import sys
import argparse
import urllib.request

try:
    from huggingface_hub import HfApi
except ImportError:
    print("Error: huggingface_hub library is not installed.")
    print("Please run 'uv add huggingface_hub' or install it in your environment.")
    sys.exit(1)

HF_REPO = "raymond9326/clash-royale-battles"
HF_URL = f"https://huggingface.co/datasets/{HF_REPO}/resolve/main/"
DEFAULT_DB = "clash_royale.db"
DEFAULT_CSV = "clash_royale_battles.csv"

def download_file(path_in_repo, output_dir):
    url = HF_URL + path_in_repo
    filename = os.path.basename(path_in_repo)
    
    # If path_in_repo is inside a subdirectory, replicate it locally
    dest_dir = os.path.join(output_dir, os.path.dirname(path_in_repo))
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, filename)
    
    print(f"Downloading {path_in_repo} from Hugging Face...")
    print(f"URL: {url}")
    print(f"Destination: {dest_path}")
    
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


def main():
    parser = argparse.ArgumentParser(description="Download large dataset files for Clash Royale ML from Hugging Face.")
    parser.add_argument(
        "--file", 
        choices=["db", "csv", "split", "both", "all"], 
        default="both", 
        help="Specify which files to download: SQLite database ('db'), full CSV ('csv'), split game-mode CSVs ('split'), 'both' (db + csv) (default), or 'all' (everything)."
    )
    parser.add_argument(
        "--mode",
        help="Download a single specific game mode file (e.g. 7xElixir_Friendly)"
    )
    args = parser.parse_args()
    
    # Locate project root and data directory
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    
    # If mode is specified, download only that game mode
    if args.mode:
        import re
        safe_mode = re.sub(r'[^a-zA-Z0-9_-]', '_', args.mode)
        path_in_repo = f"game_modes/clash_royale_battles_{safe_mode}.csv"
        download_file(path_in_repo, data_dir)
        return
        
    if args.file in ["db", "both", "all"]:
        download_file(DEFAULT_DB, data_dir)
        
    if args.file in ["csv", "both", "all"]:
        download_file(DEFAULT_CSV, data_dir)
        
    if args.file in ["split", "all"]:
        print("Fetching list of game-mode files from Hugging Face...")
        api = HfApi()
        try:
            repo_files = api.list_repo_files(repo_id=HF_REPO, repo_type="dataset")
        except Exception as e:
            print(f"Error fetching repo files: {e}")
            sys.exit(1)
            
        game_mode_files = [f for f in repo_files if f.startswith("game_modes/") and f.endswith(".csv")]
        
        if not game_mode_files:
            print("No split files found on Hugging Face!")
            return
            
        print(f"Found {len(game_mode_files)} game-mode files to download.")
        for path_in_repo in sorted(game_mode_files):
            download_file(path_in_repo, data_dir)


if __name__ == "__main__":
    main()
