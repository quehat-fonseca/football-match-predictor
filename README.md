# Football Match Predictor

> **Status:** Work in Progress (v1.0 MVP)

## Objective
This project aims to predict football match outcomes across Europe's Top 5 leagues, domestic cups, and major international tournaments (UEFA Champions League and Europa League) using machine learning and time-series validation.

## MVP Scope (v1.0)
The initial version focuses exclusively on **Europe's Top 5 domestic leagues** (Premier League, La Liga, Serie A, Bundesliga, and Ligue 1), covering:
- Automated historical match ingestion and cleaning.
- Leakage-free rolling features and an Elo rating system.
- Calibrated 1X2 win/draw/loss probabilities and expected goals.

## How to Run

1. Clone the repository:
   ```bash
   git clone [https://github.com/quehat-fonseca/football-match-predictor.git](https://github.com/quehat-fonseca/football-match-predictor.git)
   cd football-match-predictor

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   ````
   
      #### Windows (PowerShell):
   ````bash
   .venv\Scripts\Activate.ps1\
   ````

      #### Mac / Linux:
   ````bash
   source .venv/bin/activate
   ````

4. Install the dependencies:
    ````bash
    pip install -r requirements.txt
