import os
import sys
import argparse
import re

try:
    from huggingface_hub import HfApi
except ImportError:
    print("Error: huggingface_hub library is not installed.")
    print("Please run 'uv add huggingface_hub' or install it in your environment.")
    sys.exit(1)

def sanitize_filename(name):
    return re.sub(r'[^a-zA-Z0-9_-]', '_', name)

def upload_file(local_path, path_in_repo, repo_id, token):
    if not os.path.exists(local_path):
        print(f"Error: Local file '{local_path}' not found!")
        return False
        
    print(f"Uploading {local_path} to Hugging Face dataset '{repo_id}' as '{path_in_repo}'...")
    try:
        api = HfApi()
        # Upload using huggingface_hub API
        api.upload_file(
            path_or_fileobj=local_path,
            path_in_repo=path_in_repo,
            repo_id=repo_id,
            repo_type="dataset",
            token=token
        )
        print(f"Successfully uploaded {local_path}!")
        return True
    except Exception as e:
        print(f"Error uploading {local_path}: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Upload large dataset files to Hugging Face.")
    parser.add_argument(
        "--token", 
        required=True, 
        help="Your Hugging Face Write Access Token (starts with hf_...)"
    )
    parser.add_argument(
        "--repo", 
        default="raymond9326/clash-royale-battles", 
        help="Hugging Face repo ID (default: raymond9326/clash-royale-battles)"
    )
    parser.add_argument(
        "--file", 
        choices=["db", "csv", "split", "both", "all"], 
        default="csv", 
        help="Which files to upload: 'db' (database), 'csv' (full CSV), 'split' (all game mode CSVs), 'both' (db + csv), or 'all' (everything). (default: csv)"
    )
    parser.add_argument(
        "--mode",
        help="Upload a single specific game mode file (e.g. 7xElixir_Friendly)"
    )
    args = parser.parse_args()
    
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    split_dir = os.path.join(data_dir, "game_modes")
    
    # If mode is specified, only upload that game mode
    if args.mode:
        safe_mode = sanitize_filename(args.mode)
        filename = f"clash_royale_battles_{safe_mode}.csv"
        local_path = os.path.join(split_dir, filename)
        path_in_repo = f"game_modes/{filename}"
        success = upload_file(local_path, path_in_repo, args.repo, args.token)
        if not success:
            sys.exit(1)
        return
        
    success = True
    if args.file in ["csv", "both", "all"]:
        local_path = os.path.join(data_dir, "clash_royale_battles.csv")
        success = upload_file(local_path, "clash_royale_battles.csv", args.repo, args.token) and success
        
    if args.file in ["db", "both", "all"]:
        local_path = os.path.join(data_dir, "clash_royale.db")
        success = upload_file(local_path, "clash_royale.db", args.repo, args.token) and success
        
    if args.file in ["split", "all"]:
        if not os.path.exists(split_dir):
            print(f"Error: Game modes directory '{split_dir}' not found. Did you run export_battles.py --split first?")
            success = False
        else:
            import glob
            files = glob.glob(os.path.join(split_dir, "clash_royale_battles_*.csv"))
            if not files:
                print(f"Warning: No split CSV files found in '{split_dir}'.")
            for local_path in sorted(files):
                filename = os.path.basename(local_path)
                path_in_repo = f"game_modes/{filename}"
                success = upload_file(local_path, path_in_repo, args.repo, args.token) and success

        
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
