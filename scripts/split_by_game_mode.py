import os
import sys
import pandas as pd

def main():
    # Locate project root and data directory
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "data")
    master_csv_path = os.path.join(data_dir, "clash_royale_battles.csv")

    if not os.path.exists(master_csv_path):
        print(f"Error: Master CSV file not found at: {master_csv_path}")
        print("Please download the CSV file first using:")
        print("  python scripts/download_data.py --file csv")
        sys.exit(1)

    print(f"Loading master CSV from: {master_csv_path}...")
    try:
        # Load the master CSV file
        df = pd.read_csv(master_csv_path)
        print(f"Successfully loaded {len(df):,} battles.")
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        sys.exit(1)

    # Sort the data by battle_time chronologically (ascending)
    print("Sorting battles by battle_time (ascending)...")
    if "battle_time" in df.columns:
        df.sort_values(by="battle_time", ascending=True, inplace=True)
    else:
        print("Warning: 'battle_time' column not found. Skipping sorting.")

    # Group by game_mode and write out separate files
    print("Splitting battles by game_mode...")
    grouped = df.groupby("game_mode", dropna=False)

    for game_mode, group_df in grouped:
        # Sanitize game_mode name for file system safety (just in case)
        if pd.isna(game_mode):
            sanitized_mode = "Unknown"
        else:
            sanitized_mode = "".join(c for c in str(game_mode) if c.isalnum() or c in ("_", "-"))
            if not sanitized_mode:
                sanitized_mode = "Unnamed_Mode"

        output_filename = f"clash_royale_battles_{sanitized_mode}.csv"
        output_path = os.path.join(data_dir, output_filename)

        print(f"Writing {len(group_df):,} battles of game mode '{game_mode}' to {output_filename}...")
        try:
            group_df.to_csv(output_path, index=False)
        except Exception as e:
            print(f"Error writing file {output_filename}: {e}")

    print("\nSplitting by game mode completed successfully!")

if __name__ == "__main__":
    main()
