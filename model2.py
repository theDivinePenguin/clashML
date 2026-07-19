import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
import os

# ====================================================================
# CUSTOM ATTENTION LAYER 
# ====================================================================
class CustomTransformerEncoderLayer(nn.Module):
    def __init__(self, d_model, nhead, dim_feedforward=256, dropout=0.1):
        super().__init__()
        self.self_attn = nn.MultiheadAttention(d_model, nhead, dropout=dropout, batch_first=True)
        self.linear1 = nn.Linear(d_model, dim_feedforward)
        self.dropout = nn.Dropout(dropout)
        self.linear2 = nn.Linear(dim_feedforward, d_model)
        
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout1 = nn.Dropout(dropout)
        self.dropout2 = nn.Dropout(dropout)
        
    def forward(self, src, return_attn=False):
        src2, attn_weights = self.self_attn(src, src, src, need_weights=return_attn)
        src = src + self.dropout1(src2)
        src = self.norm1(src)
        
        src2 = self.linear2(self.dropout(F.relu(self.linear1(src))))
        src = src + self.dropout2(src2)
        src = self.norm2(src)
        
        if return_attn:
            return src, attn_weights
        return src

# ====================================================================
# MODEL ARCHITECTURE (Updated for Margin Ranking)
# ====================================================================
class ContrastiveMatchupNetwork(nn.Module):
    def __init__(self, num_cards, embed_dim=128, num_heads=4, num_layers=2):
        super().__init__()
        self.num_cards = num_cards
        self.cls_token_idx = num_cards
        
        self.card_embedding = nn.Embedding(num_cards + 1, embed_dim)
        
        self.layers = nn.ModuleList([
            CustomTransformerEncoderLayer(embed_dim, num_heads, dim_feedforward=embed_dim*4, dropout=0.1)
            for _ in range(num_layers)
        ])
        
        self.projection_head = nn.Sequential(
            nn.Linear(embed_dim, embed_dim),
            nn.ReLU(),
            nn.Linear(embed_dim, embed_dim)
        )
        
        # --- THE NEW ENGINE ---
        # Asymmetric Advantage Matrix. 
        # Calculates how much structural advantage Deck A has over Deck B.
        self.advantage_matrix = nn.Bilinear(embed_dim, embed_dim, 1, bias=False)

    def encode_deck(self, cards, return_attn=False):
        batch_size = cards.size(0)
        cls_tokens = torch.full((batch_size, 1), self.cls_token_idx, dtype=torch.long, device=cards.device)
        seq = torch.cat([cls_tokens, cards], dim=1)  
        
        x = self.card_embedding(seq)
        
        attn_maps = []
        for layer in self.layers:
            if return_attn:
                x, attn = layer(x, return_attn=True)
                attn_maps.append(attn)
            else:
                x = layer(x)
                
        cls_emb = x[:, 0, :]
        cls_emb = F.normalize(cls_emb, p=2, dim=1)
        
        if return_attn:
            return cls_emb, attn_maps
        return cls_emb

    def forward_contrastive(self, cards):
        emb1 = self.encode_deck(cards)
        emb2 = self.encode_deck(cards)
        
        proj1 = self.projection_head(emb1)
        proj2 = self.projection_head(emb2)
        
        proj1 = F.normalize(proj1, p=2, dim=1)
        proj2 = F.normalize(proj2, p=2, dim=1)
        return proj1, proj2

    # --- THE NEW MATCHUP METHOD ---
    def forward_matchup(self, p_cards, o_cards):
        """Returns advantage scores for both players using the SAME dropout mask."""
        emb_p = self.encode_deck(p_cards)
        emb_o = self.encode_deck(o_cards)
        
        p_adv = self.advantage_matrix(emb_p, emb_o)
        o_adv = self.advantage_matrix(emb_o, emb_p)
        return p_adv, o_adv

# ====================================================================
# INFONCE LOSS
# ====================================================================
class NTXentLoss(nn.Module):
    def __init__(self, temperature=0.1):
        super().__init__()
        self.temperature = temperature
        self.criterion = nn.CrossEntropyLoss()

    def forward(self, z_i, z_j):
        batch_size = z_i.size(0)
        z = torch.cat([z_i, z_j], dim=0)
        sim_matrix = torch.matmul(z, z.T) / self.temperature
        
        mask = torch.eye(2 * batch_size, dtype=torch.bool, device=z.device)
        sim_matrix.masked_fill_(mask, -1e9)
        
        labels = torch.cat([torch.arange(batch_size, 2 * batch_size), torch.arange(batch_size)], dim=0).to(z.device)
        return self.criterion(sim_matrix, labels)

# ====================================================================
# MAIN TRAINING LOOP
# ====================================================================
def main():
    print("Loading dataset...")
    # Update path to wherever your CSV actually is
    df = pd.read_csv('data/game_modes/clash_royale_battles_Ladder.csv')
    df_clean = df.dropna(subset=[
        'winner_tag', 'player_tag', 'opponent_tag',
        'player_card_1', 'opponent_card_1'
    ])
    
    player_card_cols = [f'player_card_{i}' for i in range(1, 9)]
    opponent_card_cols = [f'opponent_card_{i}' for i in range(1, 9)]
    
    all_cards = pd.concat([df_clean[col] for col in player_card_cols + opponent_card_cols]).dropna().unique()
    card_to_idx = {name: idx for idx, name in enumerate(all_cards)}
    num_cards = len(all_cards)

    p_indices = df_clean[player_card_cols].map(card_to_idx.get).values
    o_indices = df_clean[opponent_card_cols].map(card_to_idx.get).values
    
    print("Extracting unique decks for contrastive learning...")
    all_decks = np.vstack((p_indices, o_indices))
    all_decks.sort(axis=1) 
    unique_decks = np.unique(all_decks, axis=0)
    print(f"Found {len(unique_decks):,} unique decks.")
    
    deck_dataset = TensorDataset(torch.tensor(unique_decks, dtype=torch.long))
    deck_loader = DataLoader(deck_dataset, batch_size=1024, shuffle=True, drop_last=True)
    deck_iter = iter(deck_loader)
    
    # Target is 1 if Player won, 0 if Opponent won
    y = (df_clean['winner_tag'] == df_clean['player_tag']).astype(int).values

    X_p = torch.tensor(p_indices, dtype=torch.long)
    X_o = torch.tensor(o_indices, dtype=torch.long)
    y_t = torch.tensor(y, dtype=torch.float32).unsqueeze(1)

    train_idx, test_idx = train_test_split(np.arange(len(df_clean)), test_size=0.2, random_state=42, stratify=y)
    
    train_dataset = TensorDataset(X_p[train_idx], X_o[train_idx], y_t[train_idx])
    test_dataset = TensorDataset(X_p[test_idx], X_o[test_idx], y_t[test_idx])
    
    match_loader = DataLoader(train_dataset, batch_size=512, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=2048, shuffle=False)
    
    model = ContrastiveMatchupNetwork(num_cards=num_cards, embed_dim=128, num_heads=4, num_layers=2)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    
    # --- THE NEW GRADER ---
    # Enforces that the Winner's structural advantage must be at least 0.5 higher than the Loser's
    ranking_loss = nn.MarginRankingLoss(margin=0.5)
    info_nce_loss = NTXentLoss(temperature=0.1)
    
    optimizer = optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=10)

    lambda_contrastive = 0.5
    
    print("Training Joint Strategy Engine...")
    for epoch in range(10):
        model.train()
        total_rank_loss = 0
        total_cont_loss = 0
        
        for p, o, target in match_loader:
            p, o, target = p.to(device), o.to(device), target.to(device)
            optimizer.zero_grad()
            
            # 1. Forward pass exactly once to ensure the same dropout mask is used
            p_adv, o_adv = model.forward_matchup(p, o)
            
            # 2. Apply Margin Ranking Loss
            # target == 1 (Player wins) -> y_rank = 1 (forces p_adv > o_adv)
            # target == 0 (Opponent wins) -> y_rank = -1 (forces o_adv > p_adv)
            y_rank = target * 2.0 - 1.0
            loss_rank = ranking_loss(p_adv, o_adv, y_rank)
            
            # 4. Contrastive Loss 
            try:
                (decks_batch,) = next(deck_iter)
            except StopIteration:
                deck_iter = iter(deck_loader)
                (decks_batch,) = next(deck_iter)
            
            decks_batch = decks_batch.to(device)
            z_i, z_j = model.forward_contrastive(decks_batch)
            loss_cont = info_nce_loss(z_i, z_j)
            
            loss = loss_rank + lambda_contrastive * loss_cont
            loss.backward()
            optimizer.step()
            
            total_rank_loss += loss_rank.item()
            total_cont_loss += loss_cont.item()
            
        scheduler.step()

        # Eval: Does the AI mathematically calculate that the Winner had a higher advantage?
        model.eval()
        correct, total = 0, 0
        with torch.no_grad():
            for p, o, target in test_loader:
                p, o, target = p.to(device), o.to(device), target.to(device)
                
                # Check advantage from Player's perspective
                p_adv, o_adv = model.forward_matchup(p, o)
                
                # If p_adv > o_adv, the AI predicts Player has the structural advantage (so Player "should" win)
                pred_player_wins = (p_adv > o_adv).float()
                
                correct += (pred_player_wins == target).sum().item()
                total += target.size(0)
                
        print(f"Epoch {epoch+1}/10 | RankLoss: {total_rank_loss/len(match_loader):.4f} | ContLoss: {total_cont_loss/len(match_loader):.4f} | Structural Acc: {correct/total*100:.2f}%")

    print("\nSaving the 3 Embedding Spaces...")
    os.makedirs("embeddings", exist_ok=True)
    
    # 1. Card Embeddings (Raw)
    card_emb = model.card_embedding.weight[:num_cards].detach().cpu().numpy()
    np.save("embeddings/card_embeddings.npy", card_emb)
    
    # We will generate representations for all unique decks
    model.eval()
    print("Encoding all unique decks...")
    all_deck_encodings = []
    
    with torch.no_grad():
        deck_eval_loader = DataLoader(deck_dataset, batch_size=2048, shuffle=False)
        for (batch,) in deck_eval_loader:
            batch = batch.to(device)
            enc = model.encode_deck(batch)
            all_deck_encodings.append(enc.cpu().numpy())
            
    np.save("embeddings/unique_decks.npy", unique_decks)
    np.save("embeddings/deck_encodings.npy", np.vstack(all_deck_encodings))
    
    # Also save the card dictionary mapping
    import json
    with open("embeddings/card_to_idx.json", "w") as f:
        json.dump(card_to_idx, f)
        
    print("Saving full model weights for Matchup Retrieval...")
    torch.save(model.state_dict(), "embeddings/model.pt")
        
    print("Done! All embeddings saved to /embeddings/")

if __name__ == "__main__":
    main()