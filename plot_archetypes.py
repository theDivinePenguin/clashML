import numpy as np
import umap
import hdbscan
import matplotlib.pyplot as plt
import json
import warnings
import os

warnings.filterwarnings('ignore', category=UserWarning)

with open("/home/raymondj/Documents/clashML/embeddings/card_to_idx.json", "r") as f:
    card_to_idx = json.load(f)
idx_to_card = {int(v): k for k, v in card_to_idx.items()}

deck_encodings = np.load("/home/raymondj/Documents/clashML/embeddings/deck_encodings.npy")
unique_decks = np.load("/home/raymondj/Documents/clashML/embeddings/unique_decks.npy")

print("Reducing to 5D for clustering...")
reducer_5d = umap.UMAP(n_components=5, random_state=42, n_jobs=-1)
emb_5d = reducer_5d.fit_transform(deck_encodings)

print("Clustering with HDBSCAN...")
clusterer = hdbscan.HDBSCAN(min_cluster_size=100, prediction_data=False)
cluster_labels = clusterer.fit_predict(emb_5d)

print("Reducing to 2D for visualization...")
reducer_2d = umap.UMAP(n_components=2, random_state=42, n_jobs=-1)
emb_2d = reducer_2d.fit_transform(deck_encodings)

print("Plotting at EXTREME resolution...")
plt.figure(figsize=(40, 30))
num_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
cmap = plt.get_cmap("tab20")
colors = [cmap(i % 20) for i in range(num_clusters)]

# Plot noise (Troll decks / outliers)
noise_mask = cluster_labels == -1
plt.scatter(emb_2d[noise_mask, 0], emb_2d[noise_mask, 1], c='#e0e0e0', s=3, alpha=0.3, label='Noise (Outliers)')

# Plot clusters
for c in range(num_clusters):
    mask = cluster_labels == c
    plt.scatter(emb_2d[mask, 0], emb_2d[mask, 1], color=colors[c], s=10, alpha=0.9)
    
    # Label centroid with the most common cards
    if np.sum(mask) > 0:
        centroid = emb_2d[mask].mean(axis=0)
        c_decks = unique_decks[mask]
        card_counts = {}
        for d in c_decks:
            for card_idx in d:
                card_counts[card_idx] = card_counts.get(card_idx, 0) + 1
        
        # Get top 4 cards for a highly detailed label
        top_cards = sorted(card_counts.items(), key=lambda x: x[1], reverse=True)[:4]
        label = f"Arch {c}:\n" + "\n".join([idx_to_card[idx] for idx, _ in top_cards])
        
        plt.annotate(label, (centroid[0], centroid[1]), fontsize=12, weight='bold', color='black',
                     bbox=dict(facecolor='white', alpha=0.85, edgecolor=colors[c], boxstyle='round,pad=0.3', linewidth=2),
                     ha='center', va='center')

plt.title("Clash Royale Archetypes\n(High Resolution UMAP + HDBSCAN)", fontsize=36, pad=30, weight='bold')
plt.axis('off')

# Save to artifacts
output_path = "/home/raymondj/.gemini/antigravity-ide/brain/3ccf1174-e973-4157-a694-f6b7872631a8/archetypes_highres.png"
os.makedirs(os.path.dirname(output_path), exist_ok=True)
plt.savefig(output_path, bbox_inches='tight', dpi=400, facecolor='white')
print(f"Saved to {output_path}")
