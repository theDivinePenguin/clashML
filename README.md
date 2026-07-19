# ClashML - Clash Royale Meta Analyzer & AI Deck Optimizer

ClashML is an advanced machine learning project designed to reverse-engineer the Clash Royale meta. By analyzing millions of high-ladder battles, this project builds a mathematically rigorous model of card synergies, predicts matchup win probabilities, and dynamically discovers meta archetypes without relying on hardcoded rules or human intuition.

## Core Architecture

The pipeline relies on three main analytical pillars:

### 1. Contrastive Matchup Neural Network (`model21.py`)
Rather than simply looking at win rates, ClashML trains a custom PyTorch model using a **Bilinear Advantage Matrix**. 
- It encodes each 8-card deck into a **128-dimensional latent vector** by summing up learned embedding weights for each card.
- To predict a matchup, it calculates the bilinear interaction between Player A's deck vector and Player B's deck vector. 
- The network is trained contrastively: it learns to pull synergistic cards together in the latent space and push countered cards apart, perfectly capturing the nuanced rock-paper-scissors dynamics of the game.

### 2. AI Deck Optimizer (`deck_assessments.py`)
Using the trained latent space, the optimizer algorithm evaluates your deck against a gauntlet of the top 5,000 most common decks in the current meta.
- It calculates your "Baseline Advantage" (your expected win probability against the field).
- It then computes every possible **1-card swap permutation** (testing every other card in the game in each of your 8 slots).
- It ranks these permutations to mathematically suggest which card replacements will objectively improve your matchups against the meta.

### 3. Meta Archetype Discovery (`plot_interactive.py` & `plot_archetypes.py`)
Because the 128D latent space groups similar playstyles together structurally, we can automatically discover archetypes (like "Log Bait" or "Golem Beatdown").
- We use **UMAP (Uniform Manifold Approximation and Projection)** to squash the 128 dimensions down to 5D (and eventually 2D for visualization).
- We use **HDBSCAN (Hierarchical Density-Based Spatial Clustering of Applications with Noise)** to find dense clusters of highly similar decks, ignoring outlier "troll" decks.
- We algorithmically label each cluster by finding the most frequently occurring cards within that structural group.

---

## Project Structure

- **`model21.py`**: The core PyTorch training loop and network architecture.
- **`deck_assessments.py`**: The execution script for the AI Deck Optimizer and Archetype clustering.
- **`plot_archetypes.py`**: Generates a massive 40x30 inch static high-resolution UMAP projection.
- **`plot_interactive.py`**: Generates an interactive Plotly HTML UMAP projection where you can zoom, pan, and inspect individual deck lists.
- **`scripts/`**: Utility scripts (like downloading/uploading massive datasets).
- **`clashml/`**: The backend utility package used for scraping data directly from the official API and managing the SQLite databases.
- **`archive/`**: Old scraper iterations, Jupyter notebooks, and deprecated code.
- **`results/`**: Output visualizations from the pipeline.

---

## Setup & Installation

This project uses `uv` for lightning-fast Python package management. 

1. Install dependencies:
   ```bash
   uv sync
   ```
2. *(Optional)* If you plan on doing raw data collection yourself, you'll need to set up your API keys in `clashml/config.py`.

---

## Usage

### 1. Download the Pre-Trained Embeddings
The generated latent arrays (`deck_encodings.npy`, etc.) are over 460 MB, which exceeds GitHub's file limits. They are hosted externally on Hugging Face.

To pull the data so you can run the optimizer, simply run:
```bash
uv run python scripts/pull_embeddings_from_hf.py
```
This automatically downloads the `embeddings/` folder directly into your workspace.

### 2. Run the AI Deck Optimizer
Once you have the embeddings, query the contrastive network to improve a deck.

```bash
uv run python deck_assessments.py
```
This script will:
1. Run HDBSCAN clustering to report on the current discovered archetypes.
2. Run the permutation optimizer on a target deck.
3. Print out a ranked list of the best 1-card swaps, showing the absolute delta in win advantage against the meta.

### 3. Visualize the Meta
To explore the physical landscape of the Clash Royale meta, generate the interactive UMAP graph:
```bash
uv run python plot_interactive.py
```
This drops an `archetypes_interactive.html` file into your `results/` folder. Open it in any modern web browser to zoom, pan, toggle clusters, and hover over individual points to inspect the 8 cards comprising that specific deck.

*(Note: UMAP/HDBSCAN clustering is computationally heavy. Running these scripts may take a few minutes on standard multi-core CPUs).*

---

## Retraining the Model

If you have a fresh batch of scraped battle data (in the `data/` folder as `clash_royale_battles_Ladder.csv`), you can retrain the neural network from scratch.

```bash
uv run python model21.py
```
This script processes the raw CSV, structures the PyTorch DataLoaders, trains the model for several epochs, and dumps the newly learned `deck_encodings.npy` arrays and `model.pt` weights directly into the `embeddings/` folder.
