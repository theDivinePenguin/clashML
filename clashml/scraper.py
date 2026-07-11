# pyrefly: ignore [missing-import]
import urllib.request
# pyrefly: ignore [missing-import]
import urllib.parse
import json
import time
from datetime import datetime
from .db_manager import DatabaseManager

# Clash Royale Developer API Credentials
from .config import TOKEN

# hfhhgf
class ClashRoyaleScraper:
    def __init__(self, token=TOKEN):
        self.token = token
        self.db = DatabaseManager()
        self.db.init_db()
        
    def _make_request(self, url, retries=5, backoff=2):
        """Helper to send authorized requests to the Clash Royale API with backoff for rate limits and timeouts."""
        req = urllib.request.Request(url)
        req.add_header("Authorization", f"Bearer {self.token}")
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(req, timeout=10) as response:
                    if response.getcode() == 200:
                        return json.loads(response.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    sleep_time = backoff * (2 ** attempt)
                    print(f"Rate limited (429) on {url}. Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)
                    continue
                else:
                    print(f"HTTP Error querying {url}: {e.code}")
                    try:
                        print(e.read().decode('utf-8'))
                    except:
                        pass
                    break
            except Exception as e:
                sleep_time = backoff * (2 ** attempt)
                print(f"Error querying {url}: {e}. Retrying in {sleep_time}s...")
                time.sleep(sleep_time)
                continue
        return None

    def fetch_leaderboard(self, limit=100):
        """Fetches top player tags. Combines leaderboard and top clans to satisfy large limits."""
        print(f"Fetching global leaderboard (requested limit={limit})...")
        
        player_tags = set()
        
        # 1. Fetch from global leaderboard (API limit is 1,000)
        leaderboard_limit = min(limit, 1000)
        url = f"https://api.clashroyale.com/v1/locations/global/rankings/players?limit={leaderboard_limit}"
        data = self._make_request(url)
        
        if data and 'items' in data:
            for item in data['items']:
                tag = item.get('tag')
                if tag:
                    player_tags.add(tag)
            print(f"Loaded {len(player_tags)} players from the leaderboard.")

        # 2. If we need more players, fetch from top clans
        if len(player_tags) < limit:
            remaining = limit - len(player_tags)
            # Estimate how many clans we need (each clan has up to 50 members)
            clans_needed = max(10, (remaining // 45) + 5)
            clans_needed = min(clans_needed, 1000)  # API limit for clan ranking is 1,000
            
            print(f"Need {remaining} more players. Fetching top {clans_needed} clans...")
            clan_url = f"https://api.clashroyale.com/v1/locations/global/rankings/clans?limit={clans_needed}"
            clan_data = self._make_request(clan_url)
            
            if clan_data and 'items' in clan_data:
                for clan in clan_data['items']:
                    if len(player_tags) >= limit:
                        break
                        
                    clan_tag = clan.get('tag')
                    if not clan_tag:
                        continue
                        
                    encoded_clan_tag = urllib.parse.quote(clan_tag)
                    member_url = f"https://api.clashroyale.com/v1/clans/{encoded_clan_tag}/members"
                    member_data = self._make_request(member_url)
                    
                    if not member_data or 'items' not in member_data:
                        continue
                        
                    for member in member_data['items']:
                        tag = member.get('tag')
                        if tag:
                            player_tags.add(tag)
                            
                    # Print progress every 500 players
                    if len(player_tags) % 500 == 0:
                        print(f"   -> Retained {len(player_tags)} unique players so far...")

        final_tags = list(player_tags)[:limit]
        print(f"Successfully loaded {len(final_tags)} unique players.")
        return final_tags


    def _get_tower_card(self, participant):
        """Safely extracts tower card name (e.g. Tower Princess, Cannoneer)."""
        support_cards = participant.get('supportCards', [])
        if support_cards and len(support_cards) > 0:
            return support_cards[0].get('name')
        return None

    def _process_and_save_battles(self, battles):
        """Helper to process raw battles and insert them into the DB."""
        if not battles:
            return 0
            
        battles_added = 0
        for battle in battles:
            # We are interested in standard 1v1 PvP matchups.
            team = battle.get('team', [])
            opponent = battle.get('opponent', [])
            
            if len(team) != 1 or len(opponent) != 1:
                continue
                
            player_info = team[0]
            opponent_info = opponent[0]
            
            player_tag_in_battle = player_info.get('tag')
            opponent_tag_in_battle = opponent_info.get('tag')
            
            if not player_tag_in_battle or not opponent_tag_in_battle:
                continue
                
            battle_time = battle.get('battleTime')
            if not battle_time:
                continue
                
            # Create a unique, symmetric battle_id
            sorted_tags = sorted([player_tag_in_battle, opponent_tag_in_battle])
            battle_id = f"{battle_time}_{sorted_tags[0]}_{sorted_tags[1]}"
            
            battle_type = battle.get('type', 'Unknown')
            game_mode = battle.get('gameMode', {}).get('name', 'Unknown')
            arena = battle.get('arena', {}).get('name', 'Unknown')
            
            # Player metrics
            player_name = player_info.get('name', 'Unknown')
            player_crowns = player_info.get('crowns', 0)
            player_trophies = player_info.get('startingTrophies')
            player_elixir_leaked = player_info.get('elixirLeaked')
            player_king_hp = player_info.get('kingTowerHitPoints')
            player_tower_card = self._get_tower_card(player_info)
            
            # Opponent metrics
            opponent_name = opponent_info.get('name', 'Unknown')
            opponent_crowns = opponent_info.get('crowns', 0)
            opponent_trophies = opponent_info.get('startingTrophies')
            opponent_elixir_leaked = opponent_info.get('elixirLeaked')
            opponent_king_hp = opponent_info.get('kingTowerHitPoints')
            opponent_tower_card = self._get_tower_card(opponent_info)
            
            if player_crowns > opponent_crowns:
                winner_tag = player_tag_in_battle
            elif opponent_crowns > player_crowns:
                winner_tag = opponent_tag_in_battle
            else:
                winner_tag = None  # Draw
                
            player_cards = [
                {'id': card['id'], 'name': card['name'], 'level': card.get('level', 1)} 
                for card in player_info.get('cards', []) if 'id' in card and 'name' in card
            ]
            
            opponent_cards = [
                {'id': card['id'], 'name': card['name'], 'level': card.get('level', 1)} 
                for card in opponent_info.get('cards', []) if 'id' in card and 'name' in card
            ]
            
            # Decks must have exactly 8 cards
            if len(player_cards) != 8 or len(opponent_cards) != 8:
                continue
                
            success = self.db.add_battle(
                battle_id=battle_id,
                battle_time=battle_time,
                battle_type=battle_type,
                game_mode=game_mode,
                arena=arena,
                player_tag=player_tag_in_battle,
                player_name=player_name,
                player_crowns=player_crowns,
                player_trophies=player_trophies,
                player_elixir_leaked=player_elixir_leaked,
                player_king_hp=player_king_hp,
                player_tower_card=player_tower_card,
                opponent_tag=opponent_tag_in_battle,
                opponent_name=opponent_name,
                opponent_crowns=opponent_crowns,
                opponent_trophies=opponent_trophies,
                opponent_elixir_leaked=opponent_elixir_leaked,
                opponent_king_hp=opponent_king_hp,
                opponent_tower_card=opponent_tower_card,
                winner_tag=winner_tag,
                player_cards=player_cards,
                opponent_cards=opponent_cards
            )
            if success:
                battles_added += 1
                
        return battles_added

    def fetch_player_battle_log(self, player_tag):
        """Fetches and inserts the battle log for a specific player."""
        encoded_tag = urllib.parse.quote(player_tag)
        url = f"https://api.clashroyale.com/v1/players/{encoded_tag}/battlelog"
        
        battles = self._make_request(url)
        if not battles:
            return 0
            
        battles_added = self._process_and_save_battles(battles)
        if battles_added > 0:
            self.db.add_crawled_player(player_tag)
        return battles_added

    def _fetch_single_player_log(self, player_tag):
        """Helper to only fetch and return the raw list of battles."""
        encoded_tag = urllib.parse.quote(player_tag)
        url = f"https://api.clashroyale.com/v1/players/{encoded_tag}/battlelog"
        return player_tag, self._make_request(url)

    def crawl_leaderboard_battles(self, num_players=100, max_workers=25):
        """Crawls battle logs in parallel using a ThreadPoolExecutor with incremental saving and progress tracking."""
        player_tags = self.fetch_leaderboard(limit=num_players)
        
        if not player_tags:
            print("No players to crawl.")
            return
            
        crawled_tags = self.db.get_crawled_players()
        player_tags_to_crawl = [tag for tag in player_tags if tag not in crawled_tags]
        
        print(f"Total players on leaderboard/clans list: {len(player_tags)}")
        print(f"Already crawled: {len(crawled_tags)} players.")
        print(f"Remaining players to crawl: {len(player_tags_to_crawl)} players.")
        
        if not player_tags_to_crawl:
            print("All players have already been crawled! Nothing to do.")
            return
            
        print(f"Fetching and saving battle logs in parallel (max_workers={max_workers})...")
        
        import concurrent.futures
        
        total_battles_added = 0
        completed = 0
        total_to_crawl = len(player_tags_to_crawl)
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_tag = {
                executor.submit(self._fetch_single_player_log, tag): tag 
                for tag in player_tags_to_crawl
            }
            
            for future in concurrent.futures.as_completed(future_to_tag):
                tag = future_to_tag[future]
                completed += 1
                try:
                    tag_res, battles = future.result()
                    if battles:
                        battles_added = self._process_and_save_battles(battles)
                        total_battles_added += battles_added
                        # Mark this player tag as crawled in DB
                        self.db.add_crawled_player(tag_res)
                        db_total = self.db.get_total_battles_count()
                        print(f"[{completed}/{total_to_crawl}] Crawled {tag_res}: Added {battles_added} battles | Total Battles in DB: {db_total}")
                    else:
                        db_total = self.db.get_total_battles_count()
                        print(f"[{completed}/{total_to_crawl}] Crawled {tag}: No new battles or request failed | Total Battles in DB: {db_total}")
                except Exception as e:
                    print(f"[{completed}/{total_to_crawl}] Error fetching/saving logs for {tag}: {e}")
                    
        print(f"\nCrawling complete! Total new battles added to DB: {total_battles_added}")


if __name__ == "__main__":
    import sys
    num_players = 20
    if len(sys.argv) > 1:
        try:
            num_players = int(sys.argv[1])
        except ValueError:
            print(f"Invalid player limit: '{sys.argv[1]}'. Using default of 20.")
            
    scraper = ClashRoyaleScraper()
    scraper.crawl_leaderboard_battles(num_players=num_players)
