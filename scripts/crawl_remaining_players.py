import sys
import os
import time
import random
import datetime
import urllib.request
import urllib.parse
import json
import concurrent.futures
import threading
import argparse

# Add root folder to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from clashml.scraper import ClashRoyaleScraper
from clashml.db_manager import DatabaseManager


class RobustClashRoyaleScraper(ClashRoyaleScraper):
    def __init__(self, token=None):
        if token is None:
            super().__init__()
        else:
            super().__init__(token=token)
        self.db_lock = threading.Lock()

    def _make_request(self, url, retries=5, backoff=2):
        """Helper to send authorized requests to the Clash Royale API with backoff for rate limits and timeouts, adding jitter."""
        req = urllib.request.Request(url)
        req.add_header("Authorization", f"Bearer {self.token}")
        for attempt in range(retries):
            try:
                with urllib.request.urlopen(req, timeout=10) as response:
                    if response.getcode() == 200:
                        return json.loads(response.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    # Exponential backoff with random jitter to prevent thundering herd
                    sleep_time = backoff * (2 ** attempt) + random.uniform(0.5, 2.0)
                    print(f"Rate limited (429) on {url}. Retrying in {sleep_time:.2f}s...")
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
                # Other exceptions (timeouts, connection resets, etc.) get backoff + jitter
                sleep_time = backoff * (2 ** attempt) + random.uniform(0.5, 2.0)
                print(f"Error querying {url}: {e}. Retrying in {sleep_time:.2f}s...")
                time.sleep(sleep_time)
                continue
        return None

    def _process_and_save_battles(self, battles):
        """Acquires a database lock to serialize SQLite writes and prevent 'database is locked' errors."""
        with self.db_lock:
            return super()._process_and_save_battles(battles)

    def add_crawled_player_locked(self, tag):
        """Acquires a database lock to mark a player as crawled in SQLite."""
        with self.db_lock:
            return self.db.add_crawled_player(tag)


class ProgressTracker:
    def __init__(self, total_target):
        self.total_target = total_target
        self.completed = 0
        self.successful = 0
        self.failed = 0
        self.errors = 0
        self.total_battles_added = 0
        self.start_time = time.time()
        self.lock = threading.Lock()

    def success(self, battles_added):
        with self.lock:
            self.completed += 1
            self.successful += 1
            self.total_battles_added += battles_added
            self.log_progress()

    def failure(self):
        with self.lock:
            self.completed += 1
            self.failed += 1
            self.log_progress()

    def error(self):
        with self.lock:
            self.completed += 1
            self.errors += 1
            self.log_progress()

    def log_progress(self):
        # Log every 20 players, or on the very last player
        if self.completed % 20 == 0 or self.completed == self.total_target:
            elapsed = time.time() - self.start_time
            rate = self.completed / elapsed if elapsed > 0 else 0
            eta = (self.total_target - self.completed) / rate if rate > 0 else 0
            
            # Format elapsed time and ETA
            elapsed_str = str(datetime.timedelta(seconds=int(elapsed)))
            eta_str = str(datetime.timedelta(seconds=int(eta))) if eta > 0 else "0:00:00"
            
            print(
                f"[{self.completed}/{self.total_target}] "
                f"Success: {self.successful} | Empty/Fail: {self.failed} | Errors: {self.errors} | "
                f"Battles Added: {self.total_battles_added} | "
                f"Speed: {rate:.2f} p/s | Elapsed: {elapsed_str} | ETA: {eta_str}"
            )


def fetch_uncrawled_player_tags(db, limit):
    """Retrieve distinct uncrawled player tags that have been involved in existing battles."""
    print(f"Querying database for {limit} uncrawled player tags from existing battles...")
    session = db.get_session()
    try:
        from sqlalchemy import text
        # Using DISTINCT and UNION to compile unique uncrawled tags from both player and opponent columns
        query = text("""
            SELECT DISTINCT tag FROM (
                SELECT player_tag AS tag FROM battles WHERE player_tag NOT IN (SELECT player_tag FROM crawled_players)
                UNION
                SELECT opponent_tag AS tag FROM battles WHERE opponent_tag NOT IN (SELECT player_tag FROM crawled_players)
            ) LIMIT :limit
        """)
        result = session.execute(query, {"limit": limit})
        tags = [row[0] for row in result]
        return tags
    finally:
        session.close()


def crawl_worker(scraper, tag, progress_tracker):
    """Worker function executed by each thread in the ThreadPoolExecutor."""
    try:
        encoded_tag = urllib.parse.quote(tag)
        url = f"https://api.clashroyale.com/v1/players/{encoded_tag}/battlelog"
        
        battles = scraper._make_request(url)
        
        if battles is not None:
            # If request succeeded, process battles and mark tag as crawled
            battles_added = scraper._process_and_save_battles(battles)
            scraper.add_crawled_player_locked(tag)
            progress_tracker.success(battles_added)
        else:
            progress_tracker.failure()
    except Exception as e:
        progress_tracker.error()


def main():
    parser = argparse.ArgumentParser(description="Crawl remaining unique Clash Royale player battle logs.")
    parser.add_argument("--limit", type=int, default=16000, help="Number of unique players to crawl (default: 16000)")
    parser.add_argument("--workers", type=int, default=20, help="Number of parallel worker threads (default: 20)")
    args = parser.parse_args()

    scraper = RobustClashRoyaleScraper()
    
    # Query database for player tags
    player_tags = fetch_uncrawled_player_tags(scraper.db, args.limit)
    total_tags = len(player_tags)
    
    if total_tags == 0:
        print("No uncrawled player tags found in the database. All found tags have already been crawled!")
        return

    print(f"Retrieved {total_tags} player tags to crawl.")
    print(f"Starting concurrent crawl with {args.workers} workers...")
    
    progress = ProgressTracker(total_tags)
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(crawl_worker, scraper, tag, progress): tag
            for tag in player_tags
        }
        # Keep waiting for all to complete
        concurrent.futures.wait(futures)

    print("\nCrawl complete!")
    print(f"Total players processed: {progress.completed}")
    print(f"Successful: {progress.successful}")
    print(f"Failed: {progress.failed}")
    print(f"Errors: {progress.errors}")
    print(f"New battles added to DB: {progress.total_battles_added}")
    print(f"Total Battles now in DB: {scraper.db.get_total_battles_count()}")


if __name__ == "__main__":
    main()
