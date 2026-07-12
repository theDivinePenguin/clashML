import sys
import argparse
from huggingface_hub import HfApi, CommitOperationDelete

def main():
    parser = argparse.ArgumentParser(
        description="Clean up root-level split CSV files from a Hugging Face dataset repository."
    )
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
        "--dry-run",
        action="store_true",
        help="List files that would be deleted without actually deleting them."
    )
    args = parser.parse_args()

    api = HfApi()

    print(f"Connecting to Hugging Face dataset repository '{args.repo}'...")
    try:
        # Get repository files
        files = api.list_repo_files(repo_id=args.repo, repo_type="dataset", token=args.token)
    except Exception as e:
        print(f"Error listing repository files: {e}")
        sys.exit(1)

    # Find root-level CSV files that match clash_royale_battles_*.csv
    # They should not contain a slash (which means they are in the root directory)
    root_split_files = [
        f for f in files
        if f.startswith("clash_royale_battles_") and f.endswith(".csv") and "/" not in f
    ]

    if not root_split_files:
        print("No root-level split CSV files found to delete. The repository is already clean!")
        return

    print(f"Found {len(root_split_files)} root-level split CSV files:")
    for f in root_split_files:
        print(f"  - {f}")

    if args.dry_run:
        print("\n[Dry Run] No files were deleted.")
        return

    # Prompt or confirm delete operations
    print("\nPreparing delete operations...")
    operations = [CommitOperationDelete(path_in_repo=f) for f in root_split_files]

    try:
        api.create_commit(
            repo_id=args.repo,
            repo_type="dataset",
            operations=operations,
            commit_message="Remove messy root-level split CSV files",
            token=args.token
        )
        print("Success! All root-level split CSV files have been deleted from Hugging Face.")
    except Exception as e:
        print(f"Error creating commit to delete files: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
