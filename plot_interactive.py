import numpy as np
import umap
import hdbscan
import pandas as pd
import json
import warnings
import os
import plotly.express as px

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

print("Generating Interactive Plotly Graph...")

# Build Deck Strings for Hover Data
deck_strings = []
for d in unique_decks:
    cards = [idx_to_card[idx] for idx in d]
    deck_strings.append("<br>".join(cards))

# Build Cluster Names
num_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
cluster_names = {}

for c in range(num_clusters):
    mask = cluster_labels == c
    c_decks = unique_decks[mask]
    card_counts = {}
    for d in c_decks:
        for card_idx in d:
            card_counts[card_idx] = card_counts.get(card_idx, 0) + 1
    
    top_cards = sorted(card_counts.items(), key=lambda x: x[1], reverse=True)[:3]
    name = f"Archetype {c}: " + ", ".join([idx_to_card[idx] for idx, _ in top_cards])
    cluster_names[c] = name

cluster_names[-1] = "Outlier / Noise"

# Create DataFrame
df = pd.DataFrame({
    'x': emb_2d[:, 0],
    'y': emb_2d[:, 1],
    'Cluster': [cluster_names[c] for c in cluster_labels],
    'Deck': deck_strings
})

# Sort so outliers are plotted first (underneath)
df = df.sort_values(by='Cluster', ascending=False)

fig = px.scatter(
    df, x='x', y='y', color='Cluster', hover_name='Cluster', hover_data={'Deck': True, 'x': False, 'y': False},
    title="Clash Royale Archetypes (Interactive)",
    opacity=0.8,
    render_mode='webgl'
)

fig.update_layout(
    xaxis_title="",
    yaxis_title="",
    xaxis_showticklabels=False,
    yaxis_showticklabels=False,
    xaxis_showgrid=False,
    yaxis_showgrid=False,
    plot_bgcolor='white',
    height=900
)

# Fix outlier color to grey and scale points
for trace in fig.data:
    if trace.name == "Outlier / Noise":
        trace.marker.color = 'lightgrey'
        trace.marker.size = 3
        trace.marker.opacity = 0.3
    else:
        trace.marker.size = 5

output_path = "/home/raymondj/.gemini/antigravity-ide/brain/3ccf1174-e973-4157-a694-f6b7872631a8/archetypes_interactive.html"
fig.write_html(output_path)
print(f"Saved interactive HTML to {output_path}")
