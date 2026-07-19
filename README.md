# ClashML - Clash Royale Meta Analyzer

ClashML is a machine learning project that leverages a Contrastive Matchup Neural Network to analyze millions of Clash Royale battles. It builds a high-dimensional latent space of card synergies, predicts matchup advantages, dynamically discovers meta archetypes via HDBSCAN clustering, and suggests optimal deck modifications.

## Project Structure
The repository is designed to be lightweight and strictly focused on the ML pipeline:
- `model21.py`: Trains the PyTorch neural network and generates the 128D latent space embeddings.
- `deck_assessments.py`: Houses the **AI Deck Optimizer** (suggests 1-card swaps to improve meta-matchups) and the **Archetype Profiler** (groups similar decks).
- `plot_archetypes.py`: Generates a massive 40x30 inch high-resolution visual map of the meta.
- `plot_interactive.py`: Generates an interactive Plotly HTML map of the meta where you can hover over points to see exact deck contents.
- `clashml/`: The backend data-collection utility package.
- `scripts/`: Useful utilities for managing data.
- `archive/`: Old iterations, scrapers, and Jupyter notebooks.

## Getting Started

### 1. Download the Embeddings Dataset
Because the generated latent numpy arrays are over 460 MB, they exceed GitHub's 100MB file limit and are hosted on Hugging Face.

To pull the data so you can run the optimizer, simply run the included download script:
```bash
uv run python scripts/pull_embeddings_from_hf.py
```
This will automatically download the required `embeddings/` folder directly into your workspace.

### 2. Using the AI Deck Optimizer
Once you have the embeddings downloaded, you can query the contrastive network to see how you can improve your deck against the current meta.

```bash
uv run python deck_assessments.py
```
The script will evaluate hundreds of potential 1-card swaps for your deck and output the mathematical "Win Advantage" you gain or lose against the top 5,000 decks in the game.

### 3. Visualizing the Meta
To explore the landscape of Clash Royale archetypes, you can run the interactive plotter:
```bash
uv run python plot_interactive.py
```
This will use UMAP and HDBSCAN to map out every meta deck into a 2D interactive HTML graph. You can double click on clusters to isolate them, or hover over points to see the exact 8 cards being run!

## Development
If you want to retrain the model on new data, you will need the raw `.csv` battle logs (hosted on Hugging Face). Once downloaded to the `data/` folder, run:
```bash
uv run python model21.py
```
This will train the network, re-generate the latent vectors, and update the weights in `embeddings/model.pt`.
