import os
import sys
import argparse

try:
    from huggingface_hub import HfApi
except ImportError:
    print("Error: huggingface_hub library is not installed.")
    print("Please run 'uv add huggingface_hub' or install it in your environment.")
    sys.exit(1)

def upload_file(filename, repo_id, token, output_dir):
    file_path = os.path.join(output_dir, filename)
    if not os.path.exists(file_path):
        print(f"Error: Local file '{file_path}' not found!")
        return False
        
    print(f"Uploading {filename} to Hugging Face dataset '{repo_id}'...")
    try:
        api = HfApi()
        # Upload using huggingface_hub API
        api.upload_file(
            path_or_fileobj=file_path,
            path_in_repo=filename,
            repo_id=repo_id,
            repo_type="dataset",
            token=token
        )
        print(f"Successfully uploaded {filename}!")
        return True
    except Exception as e:
        print(f"Error uploading {filename}: {e}")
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
        choices=["db", "csv", "both"], 
        default="csv", 
        help="Which file to upload: SQLite database ('db'), CSV export ('csv'), or 'both'. (default: csv)"
    )
    args = parser.parse_args()
    
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    
    success = True
    if args.file == "csv" or args.file == "both":
        success = upload_file("clash_royale_battles.csv", args.repo, args.token, data_dir) and success
    if args.file == "db" or args.file == "both":
        success = upload_file("clash_royale.db", args.repo, args.token, data_dir) and success
        
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
