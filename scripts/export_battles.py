import sqlite3
import csv
import os

def export_to_csv():
    # Resolve paths relative to the project root
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_path = os.path.join(base_dir, 'data', 'clash_royale.db')
    output_filename = os.path.join(base_dir, 'data', 'clash_royale_battles.csv')
    
    print("Connecting to database...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 1. Fetch all decks and group them in memory
    print("Fetching and processing card decks...")
    deck_dict = {}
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
    print("Exporting battles to CSV...")
    cursor.execute("SELECT * FROM battles")
    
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
    with open(output_filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for battle in cursor:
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
                
            writer.writerow(row_data)
            count_battles += 1
            if count_battles % 100000 == 0:
                print(f"   -> Written {count_battles} battles...")
                
    conn.close()
    print(f"Success! Exported {count_battles} battles to '{output_filename}'.")

if __name__ == '__main__':
    export_to_csv()
