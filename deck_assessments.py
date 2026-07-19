import numpy as np
import torch
import json
import pandas as pd
from model2 import ContrastiveMatchupNetwork
import umap
import hdbscan
import warnings

# Suppress umap/numba warnings that clutter output
warnings.filterwarnings('ignore', category=UserWarning)

def load_data():
    with open("embeddings/card_to_idx.json", "r") as f:
        card_to_idx = json.load(f)
    idx_to_card = {int(v): k for k, v in card_to_idx.items()}
    
    deck_encodings = np.load("embeddings/deck_encodings.npy")
    unique_decks = np.load("embeddings/unique_decks.npy")
    
    return card_to_idx, idx_to_card, deck_encodings, unique_decks

def get_deck_names(deck_indices, idx_to_card):
    return [idx_to_card[idx] for idx in deck_indices]

def optimize_deck(query_deck_names, card_to_idx, idx_to_card, unique_decks, deck_encodings, top_k_swaps=5):
    print(f"\n--- AI DECK OPTIMIZER ---")
    print(f"Original Deck: {', '.join(query_deck_names)}")
    
    for name in query_deck_names:
        if name not in card_to_idx:
            print(f"Error: Card '{name}' not found.")
            return
            
    query_indices = sorted([card_to_idx[name] for name in query_deck_names])
    
    num_cards = len(card_to_idx)
    model = ContrastiveMatchupNetwork(num_cards=num_cards, embed_dim=128, num_heads=4, num_layers=2)
    model.load_state_dict(torch.load("embeddings/model.pt", map_location="cpu", weights_only=True))
    model.eval()
    
    mutated_decks = []
    swap_descriptions = []
    
    mutated_decks.append(query_indices)
    swap_descriptions.append("Original Deck")
    
    for i, current_card_idx in enumerate(query_indices):
        current_card_name = idx_to_card[current_card_idx]
        for new_card_idx in range(num_cards):
            if new_card_idx not in query_indices:
                new_deck = list(query_indices)
                new_deck[i] = new_card_idx
                new_deck.sort()
                
                mutated_decks.append(new_deck)
                new_card_name = idx_to_card[new_card_idx]
                swap_descriptions.append(f"Swap {current_card_name} -> {new_card_name}")
                
    mutated_tensor = torch.tensor(mutated_decks, dtype=torch.long)
    
    with torch.no_grad():
        mutated_encodings = model.encode_deck(mutated_tensor)
        
        # Take a sample of the meta to speed up evaluation
        meta_sample_size = min(5000, len(deck_encodings))
        indices = np.random.choice(len(deck_encodings), meta_sample_size, replace=False)
        meta_encodings = torch.tensor(deck_encodings[indices], dtype=torch.float32)
        
        avg_advantages = []
        for i in range(len(mutated_encodings)):
            p_emb = mutated_encodings[i].unsqueeze(0).expand(meta_sample_size, -1)
            o_emb = meta_encodings
            
            p_adv = model.advantage_matrix(p_emb, o_emb).squeeze()
            o_adv = model.advantage_matrix(o_emb, p_emb).squeeze()
            
            advantage_score = (p_adv - o_adv).mean().item()
            avg_advantages.append(advantage_score)
            
    ranked_indices = np.argsort(avg_advantages)[::-1]
    
    original_score = avg_advantages[0]
    print(f"\nOriginal Meta Advantage Score: {original_score:.4f}\n")
    
    print(f"Top {top_k_swaps} Recommended Swaps:")
    count = 0
    for idx in ranked_indices:
        if idx == 0:
            continue
        improvement = avg_advantages[idx] - original_score
        print(f"{count+1}. {swap_descriptions[idx]} | New Score: {avg_advantages[idx]:.4f} (+{improvement:.4f})")
        count += 1
        if count >= top_k_swaps:
            break

def profile_archetype(query_deck_names, card_to_idx, idx_to_card, unique_decks, deck_encodings):
    print(f"\n--- ARCHETYPE PROFILING (UMAP + HDBSCAN) ---")
    print(f"Query Deck: {', '.join(query_deck_names)}")
    
    query_indices = sorted([card_to_idx[name] for name in query_deck_names])
    
    query_row_idx = None
    for i, deck in enumerate(unique_decks):
        if np.array_equal(deck, query_indices):
            query_row_idx = i
            break
            
    print("Fitting UMAP (reducing 128D -> 5D)...")
    reducer = umap.UMAP(n_components=5, random_state=42, n_jobs=-1)
    reduced_emb = reducer.fit_transform(deck_encodings)
    
    print("Clustering with HDBSCAN...")
    clusterer = hdbscan.HDBSCAN(min_cluster_size=100, prediction_data=True)
    cluster_labels = clusterer.fit_predict(reduced_emb)
    
    num_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
    print(f"Found {num_clusters} archetypes (excluding noise).")
    
    cluster_profiles = {}
    for c in range(num_clusters):
        c_decks = unique_decks[cluster_labels == c]
        card_counts = {}
        for d in c_decks:
            for card_idx in d:
                card_counts[card_idx] = card_counts.get(card_idx, 0) + 1
                
        top_cards = sorted(card_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        top_card_names = [idx_to_card[idx] for idx, count in top_cards]
        cluster_profiles[c] = ", ".join(top_card_names)
        
    for c in range(num_clusters):
        print(f"Archetype {c}: {cluster_profiles[c]} ({sum(cluster_labels == c)} decks)")
        
    if query_row_idx is not None:
        q_cluster = cluster_labels[query_row_idx]
        if q_cluster == -1:
            print("\nAnalysis: Your deck is an OUTLIER (Noise). It does not fit into any main archetype.")
            print("This could be a unique 'off-meta' creation or a troll deck without standard synergies.")
        else:
            print(f"\nAnalysis: Your deck strongly aligns with Archetype {q_cluster} ({cluster_profiles[q_cluster]}).")
    else:
        print("\nQuery deck not found in dataset. Predicting its archetype...")
        model = ContrastiveMatchupNetwork(num_cards=len(card_to_idx), embed_dim=128, num_heads=4, num_layers=2)
        model.load_state_dict(torch.load("embeddings/model.pt", map_location="cpu", weights_only=True))
        model.eval()
        with torch.no_grad():
            q_tensor = torch.tensor([query_indices], dtype=torch.long)
            q_enc = model.encode_deck(q_tensor).numpy()
            
        q_reduced = reducer.transform(q_enc)
        q_cluster, _ = hdbscan.approximate_predict(clusterer, q_reduced)
        q_cluster = q_cluster[0]
        
        if q_cluster == -1:
            print("\nAnalysis: Your deck is an OUTLIER (Noise). It does not fit into any main archetype.")
            print("This could be a unique 'off-meta' creation or a troll deck without standard synergies.")
        else:
            print(f"\nAnalysis: Your deck aligns with Archetype {q_cluster} ({cluster_profiles[q_cluster]}).")

def main():
    try:
        card_to_idx, idx_to_card, deck_encodings, unique_decks = load_data()
    except FileNotFoundError:
        print("Embeddings not found!")
        return
        
    # Example Deck: P.E.K.K.A Bridge Spam
    sample_deck = ['P.E.K.K.A', 'Battle Ram', 'Bandit', 'Royal Ghost', 'Electro Wizard', 'Magic Archer', 'Zap', 'Fireball']
    
    # 1. Optimize Deck
    optimize_deck(sample_deck, card_to_idx, idx_to_card, unique_decks, deck_encodings)
    
    # 2. Profile Archetype
    profile_archetype(sample_deck, card_to_idx, idx_to_card, unique_decks, deck_encodings)

if __name__ == "__main__":
    main()
