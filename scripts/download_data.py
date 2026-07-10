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

def main():
    parser = argparse.ArgumentParser(description="Download large dataset files for Clash Royale ML from Hugging Face.")
    parser.add_argument(
        "--file", 
        choices=["db", "csv", "both"], 
        default="csv", 
        help="Specify which file to download: SQLite database ('db'), CSV export ('csv'), or 'both'. (default: csv)"
    )
    args = parser.parse_args()
    
    # Locate project root and data directory
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    
    if args.file == "db" or args.file == "both":
        download_file(DEFAULT_DB, data_dir)
        
    if args.file == "csv" or args.file == "both":
        download_file(DEFAULT_CSV, data_dir)

if __name__ == "__main__":
    main()
