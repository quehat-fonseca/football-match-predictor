import io

import pandas as pd
import requests

from src import config


def fetch_season_csv(league: str, season: str, use_cache: bool = True) -> pd.DataFrame | None:
    """
    Fetch the data from the URL football-data.co.uk.

    Args:
        league (str): League code.
        season (str): Season identifier.
        use_cache (bool): Boolean to determine whether we access the files locally or make a request.

    Returns:
        pd.DataFrame | None: Raw match DataFrame for a league and season or None if failing to access.
    """
    url_league_season = config.BASE_URL.format(season=season, league=league)
    output_path = config.DATA_RAW_DIR / f"{league}_{season}.csv"

    # If we already have the file locally, we query it instead of making the request
    if use_cache and output_path.exists():
        return pd.read_csv(output_path)

    try:
        # Try to get connection with a timeout to prevent hanging requests.
        response = requests.get(url_league_season, timeout=10)

        # Throw an error if the season doesn't exist
        response.raise_for_status()

        # Decoding trying utf because it deletes the invisible characters and latin for the legacy CSV
        try:
            csv_league_season = response.content.decode("utf-8-sig")
        except UnicodeDecodeError:
            csv_league_season = response.content.decode("latin-1")

        # Look if the path already exist and create a raw CSV
        config.DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
        output_path.write_text(csv_league_season, encoding="utf-8")

        df = pd.read_csv(io.StringIO(csv_league_season))
        return df

    except requests.exceptions.HTTPError as e:
        print(f"Resource not yet available: {e}")
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        print(f"Connection failure when attempting to download {league}({season})")
    except requests.exceptions.RequestException as e:
        print(f"Unexpected error in the request: {e}")

    return None


def clean_matches(df: pd.DataFrame, league: str, season: str) -> pd.DataFrame:
    """
    Standardize column names, data types and schema for a raw season CSV.
    
    Args:
        df (DataFrame): Raw match data for a single league and season.
        league (str): League code.
        season (str): Season identifier.
    
    Returns:
        pd.DataFrame: Cleaned match DataFrame matching the project schema.
    """
    df = df.copy()
    df = df.rename(columns=config.LEGACY_ODDS_MAPPING)
    
    # Reindex ensures a consistent schema even if optional odds columns are missing
    df = df.reindex(columns=config.ALL_COLUMNS)
    df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"])
    
    # Nullable Int64 handles isolated missing match stats without failing
    df[config.INT_COLS] = (df[config.INT_COLS].apply(pd.to_numeric, errors="coerce").astype("Int64"))
    df[config.ODDS_COLUMNS] = df[config.ODDS_COLUMNS].apply(pd.to_numeric, errors="coerce")

    # football-data.co.uk uses European DD/MM/YY and DD/MM/YYYY formats
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed")
    df["league"] = league
    df["season"] = season

    return df


def build_dataset(leagues: dict[str, str] = config.LEAGUES, seasons: list[str] = config.SEASONS) -> pd.DataFrame:
    """
    Pipeline to download the raw dataset, clean the matches and create a parquet with all the leagues and seasons.
    
    Args:
        leagues (dict): Dictionary of the leagues that will be part of the dataset.
        seasons (list): List of the seasons that will be part of the dataset.

    Returns:
        pd.DataFrame: A DataFrame with all the leagues, seasons and their respective data.
    """
    all_dfs = []

    for code, name_league in leagues.items():
        for season in seasons:
            # Set the current season to a false value so that a request must be made, given that matches are still
            # being played and the data needs to be updated
            is_current_season = (season == config.SEASONS[-1])
            use_cache = not is_current_season
            
            raw_df = fetch_season_csv(code, season, use_cache=use_cache)

            if raw_df is None or raw_df.empty:
                continue

            clean_df = clean_matches(raw_df, code, season)

            if not clean_df.empty:
                all_dfs.append(clean_df)

        print(f"{name_league} done.")

    if not all_dfs:
        raise RuntimeError("No match data was downloaded.")

    # Concatenate all the df to create the parquet file
    full_df = pd.concat(all_dfs, ignore_index=True)
    full_df = full_df.sort_values(by=["Date", "league", "HomeTeam"])
    full_df = full_df.drop_duplicates(subset=["Date", "HomeTeam", "AwayTeam"], keep="last")
    full_df = full_df.reset_index(drop=True)

    config.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    full_df.to_parquet(config.MATCHES_FILE, index=False)

    return full_df


if __name__ == "__main__":
    data = build_dataset()

    print(f"Dataset shape: {data.shape}")
    print(f"Date range: {data['Date'].min().date()} to {data['Date'].max().date()}")
    print("\nMatches per league")
    print(data["league"].value_counts())