import os
import sys
import argparse

try:
    from huggingface_hub import HfApi
except ImportError:
    print("Error: huggingface_hub library is not installed.")
    print("Please run 'uv add huggingface_hub' or install it in your environment.")
    sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Upload the embeddings folder to Hugging Face.")
    parser.add_argument("--token", required=True, help="Your Hugging Face Write Access Token (starts with hf_...)")
    parser.add_argument("--repo", default="raymond9326/clash-royale-battles", help="Hugging Face repo ID")
    args = parser.parse_args()
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    embeddings_dir = os.path.join(base_dir, "embeddings")
    
    if not os.path.exists(embeddings_dir):
        print(f"Error: {embeddings_dir} does not exist. Run model2.py first.")
        sys.exit(1)
        
    print(f"Uploading {embeddings_dir} to Hugging Face '{args.repo}'...")
    try:
        api = HfApi()
        api.upload_folder(
            folder_path=embeddings_dir,
            path_in_repo="embeddings",
            repo_id=args.repo,
            repo_type="dataset",
            token=args.token
        )
        print("Successfully uploaded the embeddings folder!")
    except Exception as e:
        print(f"Error uploading: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
