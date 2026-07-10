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

Due to GitHub's file size limits, the large SQLite database and CSV export are excluded from Git. You can download them programmatically using the provided utility script.

### Download the CSV Export (548 MB)
This is recommended for flat tabular models like XGBoost, LightGBM, or Pandas analyses:
```bash
python scripts/download_data.py --file csv
```

### Download the SQLite Database (4.15 GB)
This contains all relational tables (`battles`, `battle_decks`, and `crawled_players`):
```bash
python scripts/download_data.py --file db
```

### Download Both Files
```bash
python scripts/download_data.py --file both
```

All downloaded data files will be automatically placed in the `data/` directory.

---

## Uploading the Data (for Repository Owner)

To upload the dataset files from your local system to your Hugging Face dataset repository, you will need a **Hugging Face Write Access Token** (which you can generate in your Hugging Face settings under Access Tokens).

Run the upload script using your token:

### Upload the CSV Export (548 MB)
```bash
python scripts/upload_data.py --token hf_YOUR_WRITE_TOKEN --file csv
```

### Upload the SQLite Database (4.15 GB)
```bash
python scripts/upload_data.py --token hf_YOUR_WRITE_TOKEN --file db
```

### Upload Both
```bash
python scripts/upload_data.py --token hf_YOUR_WRITE_TOKEN --file both
```
