import sqlite3
import csv
import os
import argparse
import re

def sanitize_filename(name):
    return re.sub(r'[^a-zA-Z0-9_-]', '_', name)

def get_row_data(battle, deck_dict):
    b_id = battle['battle_id']
    p_tag = battle['player_tag']
    o_tag = battle['opponent_tag']
    
    p_deck = deck_dict.get((b_id, p_tag), [])
    o_deck = deck_dict.get((b_id, o_tag), [])
    
    # Ensure 8 cards (pad if necessary)
    p_deck = p_deck + [''] * (8 - len(p_deck))
    o_deck = o_deck + [''] * (8 - len(o_deck))
    
    row_data = {
        'battle_id': b_id,
        'battle_time': battle['battle_time'],
        'battle_type': battle['battle_type'],
        'game_mode': battle['game_mode'],
        'arena': battle['arena'],
        'winner_tag': battle['winner_tag'],
        
        # Player metrics
        'player_tag': p_tag,
        'player_name': battle['player_name'],
        'player_crowns': battle['player_crowns'],
        'player_trophies': battle['player_trophies'],
        'player_elixir_leaked': battle['player_elixir_leaked'],
        'player_king_hp': battle['player_king_hp'],
        'player_tower_card': battle['player_tower_card'],
        
        # Opponent metrics
        'opponent_tag': o_tag,
        'opponent_name': battle['opponent_name'],
        'opponent_crowns': battle['opponent_crowns'],
        'opponent_trophies': battle['opponent_trophies'],
        'opponent_elixir_leaked': battle['opponent_elixir_leaked'],
        'opponent_king_hp': battle['opponent_king_hp'],
        'opponent_tower_card': battle['opponent_tower_card'],
    }
    
    # Add card columns
    for idx in range(8):
        row_data[f'player_card_{idx+1}'] = p_deck[idx]
        row_data[f'opponent_card_{idx+1}'] = o_deck[idx]
        
    return row_data

def export_to_csv(split=False, mode=None):
    # Resolve paths relative to the project root
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(base_dir, 'data', 'clash_royale.db')
    
    print("Connecting to database...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 1. Fetch all decks and group them in memory
    print("Fetching and processing card decks...")
    deck_dict = {}
    
    if mode:
        cursor.execute(
            "SELECT bd.battle_id, bd.player_tag, bd.card_name FROM battle_decks bd "
            "JOIN battles b ON bd.battle_id = b.battle_id WHERE b.game_mode = ?",
            (mode,)
        )
    else:
        cursor.execute("SELECT battle_id, player_tag, card_name FROM battle_decks")
    
    count_decks = 0
    for row in cursor:
        key = (row['battle_id'], row['player_tag'])
        if key not in deck_dict:
            deck_dict[key] = []
        deck_dict[key].append(row['card_name'])
        count_decks += 1
        
    print(f"Loaded {count_decks} card deck records.")
    
    # Sort card names alphabetically in each deck
    for key in deck_dict:
        deck_dict[key].sort()
        
    # 2. Write battles to CSV row by row (streaming)
    # Define CSV headers
    fieldnames = [
        'battle_id', 'battle_time', 'battle_type', 'game_mode', 'arena', 'winner_tag',
        'player_tag', 'player_name', 'player_crowns', 'player_trophies', 'player_elixir_leaked', 'player_king_hp', 'player_tower_card',
        'opponent_tag', 'opponent_name', 'opponent_crowns', 'opponent_trophies', 'opponent_elixir_leaked', 'opponent_king_hp', 'opponent_tower_card'
    ]
    for idx in range(8):
        fieldnames.append(f'player_card_{idx+1}')
    for idx in range(8):
        fieldnames.append(f'opponent_card_{idx+1}')
        
    count_battles = 0
    
    if split:
        output_dir = os.path.join(base_dir, 'data', 'game_modes')
        os.makedirs(output_dir, exist_ok=True)
        print(f"Exporting battles to split CSV files in '{output_dir}'...")
        
        cursor.execute("SELECT * FROM battles")
        
        files = {}
        writers = {}
        
        try:
            for battle in cursor:
                g_mode = battle['game_mode']
                if not g_mode:
                    g_mode = 'Unknown'
                    
                if g_mode not in writers:
                    safe_name = sanitize_filename(g_mode)
                    file_path = os.path.join(output_dir, f"clash_royale_battles_{safe_name}.csv")
                    files[g_mode] = open(file_path, 'w', newline='', encoding='utf-8')
                    writers[g_mode] = csv.DictWriter(files[g_mode], fieldnames=fieldnames)
                    writers[g_mode].writeheader()
                    
                row_data = get_row_data(battle, deck_dict)
                writers[g_mode].writerow(row_data)
                count_battles += 1
                if count_battles % 100000 == 0:
                    print(f"   -> Written {count_battles} battles...")
        finally:
            for f in files.values():
                f.close()
                
        print(f"Success! Exported {count_battles} battles across {len(writers)} game modes.")
        
    elif mode:
        output_dir = os.path.join(base_dir, 'data', 'game_modes')
        os.makedirs(output_dir, exist_ok=True)
        safe_name = sanitize_filename(mode)
        output_filename = os.path.join(output_dir, f"clash_royale_battles_{safe_name}.csv")
        print(f"Exporting battles for game mode '{mode}' to '{output_filename}'...")
        
        cursor.execute("SELECT * FROM battles WHERE game_mode = ?", (mode,))
        
        with open(output_filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for battle in cursor:
                row_data = get_row_data(battle, deck_dict)
                writer.writerow(row_data)
                count_battles += 1
                if count_battles % 100000 == 0:
                    print(f"   -> Written {count_battles} battles...")
                    
        print(f"Success! Exported {count_battles} battles to '{output_filename}'.")
        
    else:
        output_filename = os.path.join(base_dir, 'data', 'clash_royale_battles.csv')
        print(f"Exporting all battles to single CSV '{output_filename}'...")
        
        cursor.execute("SELECT * FROM battles")
        
        with open(output_filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for battle in cursor:
                row_data = get_row_data(battle, deck_dict)
                writer.writerow(row_data)
                count_battles += 1
                if count_battles % 100000 == 0:
                    print(f"   -> Written {count_battles} battles...")
                    
        print(f"Success! Exported {count_battles} battles to '{output_filename}'.")
        
    conn.close()

def main():
    parser = argparse.ArgumentParser(description="Export Clash Royale battles from SQLite to CSV.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--split", action="store_true", help="Split export into separate CSVs by game mode.")
    group.add_argument("--mode", type=str, help="Export only battles for a specific game mode.")
    args = parser.parse_args()
    
    export_to_csv(split=args.split, mode=args.mode)

if __name__ == '__main__':
    main()
