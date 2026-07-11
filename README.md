# Clash Royale ML Project

A machine learning project designed to analyze match metadata and predict battle outcomes (win/loss) using a dataset of over **1.45 million** Clash Royale battles.

---

## Project Structure

```text
├── clashml/                 # Core Python package
│   ├── config.py            # API credentials & configurations
│   ├── db_manager.py        # SQLite Database connection and operations
│   ├── models.py            # SQLAlchemy database models
│   └── scraper.py           # Scraper to fetch battle logs from Clash Royale API
├── data/                    # Data directory (Git-ignored for large files)
│   └── battle_log.json      # Sample raw API response
├── notebooks/               # Jupyter Notebooks for exploration and modeling
│   └── 1_data_exploration.ipynb
├── scripts/                 # Utility scripts
│   ├── crawl_remaining_players.py  # Crawl player logs concurrently
│   ├── download_data.py     # Download dataset from Hugging Face
│   ├── upload_data.py       # Upload dataset to Hugging Face
│   ├── split_by_game_mode.py  # Split master CSV into per-game-mode files
│   ├── export_battles.py    # Export SQLite database to flat CSV file
│   └── fetch_battle_log.py  # Test script to fetch single player battle log
├── pyproject.toml           # Project dependencies managed by uv
└── uv.lock                  # Lockfile for precise package installation
```

---

## Getting Started

### 1. Installation

This project uses [uv](https://github.com/astral-sh/uv) to manage python dependencies.

To install dependencies and set up the virtual environment (`.venv`), run:
```bash
uv sync
```

### 2. Jupyter Notebook Environment Setup

If you are using Jupyter Notebooks or VS Code, register the project's virtual environment kernel so that packages like `pandas` and `matplotlib` can be found:

```bash
.venv/bin/python -m ipykernel install --user --name clashml --display-name "Python (clashml)"
```

When you open any `.ipynb` notebook (e.g. `notebooks/1_data_exploration.ipynb`), make sure to select the **Python (clashml)** kernel from the kernel selector.

---

## Accessing the Data (Hugging Face)

The full dataset contains **1.45M battles** and is hosted on Hugging Face at:
[raymond9326/clash-royale-battles](https://huggingface.co/datasets/raymond9326/clash-royale-battles)

Due to GitHub's file size limits, the large database and CSV files are excluded from Git. You can download them programmatically using the provided utility script.

### Download Main Files
- **Master CSV Export (548 MB)**:
  ```bash
  python scripts/download_data.py --file csv
  ```
- **SQLite Database (4.15 GB)**:
  ```bash
  python scripts/download_data.py --file db
  ```
- **Both Main Files**:
  ```bash
  python scripts/download_data.py --file both
  ```

### Download Split Game Mode Files
You can download files pre-split by game mode directly from Hugging Face:
- **All Split Game Mode Sheets**:
  ```bash
  python scripts/download_data.py --file modes
  ```
- **Select Game Mode Sheets** (e.g., `Ladder` and `Crazy_Arena`):
  ```bash
  python scripts/download_data.py --mode Ladder Crazy_Arena
  ```

### Splitting Data Locally
If you have already downloaded the master CSV and want to split it locally into separate game mode files sorted by `battle_time` ascending, run:
```bash
python scripts/split_by_game_mode.py
```

### Uploading to Hugging Face (Dataset Maintainers)
To upload dataset files to Hugging Face, run the upload script with your write token:
- **Upload All Game Mode Sheets**:
  ```bash
  python scripts/upload_data.py --token <YOUR_TOKEN> --file modes
  ```
- **Upload All Files (db + csv + modes)**:
  ```bash
  python scripts/upload_data.py --token <YOUR_TOKEN> --file all
  ```

All downloaded and generated data files will be automatically placed in the `data/` directory and are ignored by git.

---
