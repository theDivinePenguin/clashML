# ClashML - Clash Royale Meta Analyzer & AI Deck Optimizer

ClashML is an advanced machine learning project designed to reverse-engineer the Clash Royale meta. By analyzing millions of high-ladder battles, this project builds a mathematically rigorous model of card synergies, predicts matchup win probabilities, and dynamically discovers meta archetypes without relying on hardcoded rules or human intuition.

## Core Architecture

The pipeline relies on three main analytical pillars:

### 1. Contrastive Matchup Neural Network (`model21.py`)
Rather than simply looking at win rates, ClashML trains a custom PyTorch model using a **Bilinear Advantage Matrix** to learn structural synergy. 

Here is exactly how the network predicts if Deck A will beat Deck B:

```mermaid
graph TD
    subgraph Input
        A[Deck A: 8 Cards]
        B[Deck B: 8 Cards]
    end

    subgraph Embedding Layer
        E1[Lookup 128D Embeddings for Deck A]
        E2[Lookup 128D Embeddings for Deck B]
        S1[Sum to single 128D Vector A]
        S2[Sum to single 128D Vector B]
    end

    subgraph Bilinear Advantage Core
        W[Advantage Matrix W: 128x128]
        M[Deck A * W * Deck B^T]
    end

    subgraph Output
        Bias[Add Deck Biases]
        P[Final Logit Score]
        Win[Score > 0 : Deck A Wins<br>Score < 0 : Deck B Wins]
    end

    A --> E1 --> S1
    B --> E2 --> S2
    S1 --> M
    W --> M
    S2 --> M
    M --> Bias --> P --> Win
```

**Step-by-Step Breakdown:**
1. **Encoding:** The network takes your 8 cards and looks up their individual 128-dimensional weights. It adds them all together to create a single 128D "Deck Vector" that represents your deck's structural identity.
2. **Matchup Calculation:** It takes Deck A's vector, Deck B's vector, and multiplies them together through the core `Advantage Matrix`. This matrix physically learned which synergies counter other synergies.
3. **Prediction:** The output is a raw number (logit). If it's positive, Deck A has the matchup advantage. If it's negative, Deck B has the advantage.
4. **Training:** During training, if the model predicts wrong, it physically moves the card embeddings in the 128D space, pulling highly synergistic cards closer together and pushing hard counters apart.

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

Here is a static preview of the high-resolution archetype mapping:

![Clash Royale Meta Archetypes](results/archetypes_highres.png)

*(Note: UMAP/HDBSCAN clustering is computationally heavy. Running these scripts may take a few minutes on standard multi-core CPUs).*

---

## Retraining the Model

If you have a fresh batch of scraped battle data (in the `data/` folder as `clash_royale_battles_Ladder.csv`), you can retrain the neural network from scratch.

```bash
uv run python model21.py
```
This script processes the raw CSV, structures the PyTorch DataLoaders, trains the model for several epochs, and dumps the newly learned `deck_encodings.npy` arrays and `model.pt` weights directly into the `embeddings/` folder.
