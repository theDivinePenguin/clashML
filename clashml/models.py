# pyrefly: ignore [missing-import]
from sqlalchemy import Column, Integer, String, Float, ForeignKey
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class Battle(Base):
    __tablename__ = 'battles'
    
    battle_id = Column(String, primary_key=True)
    battle_time = Column(String)
    battle_type = Column(String)
    game_mode = Column(String)
    arena = Column(String)
    
    # Player A stats
    player_tag = Column(String)
    player_name = Column(String)
    player_crowns = Column(Integer)
    player_trophies = Column(Integer, nullable=True)
    player_elixir_leaked = Column(Float, nullable=True)
    player_king_hp = Column(Integer, nullable=True)
    player_tower_card = Column(String, nullable=True)
    
    # Player B (Opponent) stats
    opponent_tag = Column(String)
    opponent_name = Column(String)
    opponent_crowns = Column(Integer)
    opponent_trophies = Column(Integer, nullable=True)
    opponent_elixir_leaked = Column(Float, nullable=True)
    opponent_king_hp = Column(Integer, nullable=True)
    opponent_tower_card = Column(String, nullable=True)
    
    winner_tag = Column(String, nullable=True)
    
    def __repr__(self):
        return f"<Battle(id='{self.battle_id}', mode='{self.game_mode}', winner='{self.winner_tag}')>"

class BattleDeck(Base):
    __tablename__ = 'battle_decks'
    
    battle_id = Column(String, ForeignKey('battles.battle_id'), primary_key=True)
    player_tag = Column(String, primary_key=True)
    card_id = Column(Integer, primary_key=True)
    card_name = Column(String)
    card_level = Column(Integer)
    
    battle = relationship("Battle")
    
    def __repr__(self):
        return f"<BattleDeck(battle_id='{self.battle_id}', player_tag='{self.player_tag}', card_name='{self.card_name}')>"

class CrawledPlayer(Base):
    __tablename__ = 'crawled_players'
    
    player_tag = Column(String, primary_key=True)
    crawled_at = Column(String)  # ISO timestamp
    
    def __repr__(self):
        return f"<CrawledPlayer(tag='{self.player_tag}', crawled_at='{self.crawled_at}')>"
