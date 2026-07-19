import os
import sys
import argparse
import urllib.request

try:
    from huggingface_hub import hf_hub_download, snapshot_download
except ImportError:
    print("Error: huggingface_hub library is not installed.")
    print("Please run 'uv add huggingface_hub' or install it in your environment.")
    sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Download the embeddings folder from Hugging Face.")
    parser.add_argument("--repo", default="raymond9326/clash-royale-battles", help="Hugging Face repo ID")
    args = parser.parse_args()
    
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    embeddings_dir = os.path.join(base_dir, "embeddings")
    os.makedirs(embeddings_dir, exist_ok=True)
    
    print(f"Downloading 'embeddings' folder from Hugging Face '{args.repo}'...")
    try:
        local_dir = snapshot_download(
            repo_id=args.repo,
            repo_type="dataset",
            allow_patterns=["embeddings/*"],
            local_dir=base_dir
        )
        print(f"\nSuccessfully downloaded embeddings to {embeddings_dir}!")
    except Exception as e:
        print(f"Error downloading: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
