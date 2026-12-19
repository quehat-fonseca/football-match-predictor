from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

DATA_RAW_DIR = ROOT_DIR / "data" / "raw"
DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"
MATCHES_FILE = DATA_PROCESSED_DIR / "matches.parquet"

BASE_URL = "https://www.football-data.co.uk/mmz4281/{season}/{league}.csv"

LEAGUES = {"E0" : "Premier League", "SP1" : "La Liga", "I1" : "Serie A", 
                                    "D1" : "Bundesliga", "F1" : "Ligue 1"}
SEASONS = [f"{x}{x + 1}" for x in range(15, 27)]

CORE_COLUMNS = ["Div","Date","HomeTeam","AwayTeam","FTHG","FTAG","FTR","HTHG","HTAG",
                "HTR","HS","AS","HST","AST","HF","AF","HC","AC","HY","AY","HR","AR"]

ODDS_COLUMNS = ["B365H", "B365D", "B365A", "AvgH", "AvgD", "AvgA"]

LEGACY_ODDS_MAPPING = {"BbAvH" : "AvgH", "BbAvD" : "AvgD", "BbAvA" : "AvgA"}

INT_COLS = ["FTHG", "FTAG", "HTHG", "HTAG", "HS", "AS", "HST", "AST", 
            "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR"]

ALL_COLUMNS = CORE_COLUMNS + ODDS_COLUMNS

ELO_INITIAL = 1500.0
ELO_K = 20.0
ELO_HOME_ADVANTAGE = 65.0
ELO_SEASON_REGRESSION = 0.25