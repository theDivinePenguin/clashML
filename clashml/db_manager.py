# pyrefly: ignore [missing-import]
from sqlalchemy import create_engine
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import sessionmaker, scoped_session
from .models import Base, Battle, BattleDeck, CrawledPlayer
import datetime
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_URL = f"sqlite:///{os.path.join(BASE_DIR, 'data', 'clash_royale.db')}"


class DatabaseManager:
    def __init__(self, db_url=DB_URL):
        connect_args = {}
        if db_url.startswith("sqlite"):
            connect_args["timeout"] = 30.0
        self.engine = create_engine(db_url, connect_args=connect_args)
        self.Session = scoped_session(sessionmaker(bind=self.engine))
        
    def init_db(self):
        """Creates the tables if they do not exist."""
        Base.metadata.create_all(self.engine)
        print("Database tables initialized successfully.")
        
    def get_session(self):
        return self.Session()
    
    def add_battle(self, battle_id, battle_time, battle_type, game_mode, arena, 
                   player_tag, player_name, player_crowns, player_trophies, player_elixir_leaked, player_king_hp, player_tower_card,
                   opponent_tag, opponent_name, opponent_crowns, opponent_trophies, opponent_elixir_leaked, opponent_king_hp, opponent_tower_card,
                   winner_tag, player_cards, opponent_cards):
        """
        Safely adds a battle and its corresponding player decks.
        Avoids duplicates by checking if the battle_id already exists.
        """
        session = self.get_session()
        try:
            # Check if battle already exists
            existing_battle = session.query(Battle).filter_by(battle_id=battle_id).first()
            if existing_battle:
                return False  # Already in database
            
            # Insert the battle record
            battle = Battle(
                battle_id=battle_id,
                battle_time=battle_time,
                battle_type=battle_type,
                game_mode=game_mode,
                arena=arena,
                player_tag=player_tag,
                player_name=player_name,
                player_crowns=player_crowns,
                player_trophies=player_trophies,
                player_elixir_leaked=player_elixir_leaked,
                player_king_hp=player_king_hp,
                player_tower_card=player_tower_card,
                opponent_tag=opponent_tag,
                opponent_name=opponent_name,
                opponent_crowns=opponent_crowns,
                opponent_trophies=opponent_trophies,
                opponent_elixir_leaked=opponent_elixir_leaked,
                opponent_king_hp=opponent_king_hp,
                opponent_tower_card=opponent_tower_card,
                winner_tag=winner_tag
            )
            session.add(battle)
            
            # Insert cards for player deck
            for card in player_cards:
                deck_card = BattleDeck(
                    battle_id=battle_id,
                    player_tag=player_tag,
                    card_id=card['id'],
                    card_name=card['name'],
                    card_level=card['level']
                )
                session.add(deck_card)
                
            # Insert cards for opponent deck
            for card in opponent_cards:
                deck_card = BattleDeck(
                    battle_id=battle_id,
                    player_tag=opponent_tag,
                    card_id=card['id'],
                    card_name=card['name'],
                    card_level=card['level']
                )
                session.add(deck_card)
                
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_crawled_players(self):
        """Returns a set of all player tags that have already been crawled."""
        session = self.get_session()
        try:
            players = session.query(CrawledPlayer).all()
            return {p.player_tag for p in players}
        except Exception as e:
            raise e
        finally:
            session.close()

    def add_crawled_player(self, player_tag):
        """Records that a player's log has been successfully crawled."""
        session = self.get_session()
        try:
            existing = session.query(CrawledPlayer).filter_by(player_tag=player_tag).first()
            if existing:
                existing.crawled_at = datetime.datetime.utcnow().isoformat()
            else:
                crawled = CrawledPlayer(
                    player_tag=player_tag,
                    crawled_at=datetime.datetime.utcnow().isoformat()
                )
                session.add(crawled)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_total_battles_count(self):
        """Returns the total number of battle records in the database."""
        session = self.get_session()
        try:
            return session.query(Battle).count()
        except Exception as e:
            raise e
        finally:
            session.close()
