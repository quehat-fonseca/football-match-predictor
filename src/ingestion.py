import io

import pandas as pd
import requests

from src import config

def fetch_season_csv(league: str, season: str, use_cache: bool = True) -> pd.DataFrame | None:
    """
    Fetch the CSV from the original source

    Args:
    league(str): Name of the league
    season(str): Number of the season
    use_cache(bool): Bool to select if I want to use cache

    Return:
    pd.DataFrame | None: CSV that we get, or None if connections fails
    """
    # Built the URL and the output path
    url_league_season = config.BASE_URL.format(season=season, league=league)
    output_path = config.DATA_RAW_DIR / f"{league}_{season}.csv"

    # If we already had the csv, we consult directly instead of the request
    if use_cache and output_path.exists():
        return pd.read_csv(output_path)

    try:
        # Try to get connection with a timeout to avoid a bug
        response = requests.get(url_league_season, timeout=10)

        # Throw a error if the season doesn't exist
        response.raise_for_status()

        # Decoding trying urf or instead latin
        try:
            csv_league_season = response.content.decode("utf-8-sig")
        except UnicodeDecodeError:
            csv_league_season = response.content.decode("latin-1")

        # Look if the path already exist and create a copy
        config.DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
        output_path.write_text(csv_league_season, encoding="utf-8")

        # Finally, read the csv and return the df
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
    Clean the CSV matches, rename the columns in the legacy data and parse de data type
    
    Args:
    df(DataFrame): DataFrame of the league and season CSV
    league(str): Name of the league
    season(str): Number of the season
    
    Return:
    pd.DataFrame: A DataFrame with the core and odds columns
    """
    # Copy the original df to avoid modify the original
    df = df.copy()
    # Rename the legacy odds columns 
    df = df.rename(columns=config.LEGACY_ODDS_MAPPING)
    # Reindex the columns and select the essential columns that wil be used in the project
    df = df.reindex(columns=config.ALL_COLUMNS)
    # Delete the incomplete row
    df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"])
    # Convert the counts to a nullable integer
    df[config.INT_COLS] = (df[config.INT_COLS].apply(pd.to_numeric, errors="coerce").astype("Int64"))
    # Convert the odds to float
    df[config.ODDS_COLUMNS] = df[config.ODDS_COLUMNS].apply(pd.to_numeric, errors="coerce")
    # Parse the Date to datetime format
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True, format="mixed")
    # Finally, add some column context to the df
    df["league"] = league
    df["season"] = season

    return df


def build_dataset(leagues: dict[str, str] = config.LEAGUES, seasons: list[str] = config.SEASONS) -> pd.DataFrame:
    """
    Create the dataset using the past two functions to fetch and clean the data.
    
    Args:
    leagues(dict): Dictionary of the leagues that wil be part of the dataset
    seasons(list): List of the seasons that will be part of the dataset

    Return:
    pd.DataFrame: A Dataframe with all the leagues, seasons and their respective data
    """
    # List to save all the df
    all_dfs = []

    # Travel across all the leagues and seasons
    for code, name_league in leagues.items():
        for season in seasons:
            # Assign a False value to the cache for the current season to avoid that the system read the local CSV
            is_current_season = (season == config.SEASONS[-1])
            use_cache = not is_current_season
            # Download the season
            raw_df = fetch_season_csv(code, season, use_cache=use_cache)

            # In case that we get a None value, continue to the next season or league
            if raw_df is None or raw_df.empty:
                continue

            # Clean the correct download CSV
            clean_df = clean_matches(raw_df, code, season)
            # Add to the list
            if not clean_df.empty:
                all_dfs.append(clean_df)

        print(f"{name_league} done.")

    # Confirm that we have data inside
    if not all_dfs:
        raise RuntimeError("No match data was downloaded.")

    # Concatenate, sort and delete duplicates in the necessary cases to all the df
    full_df = pd.concat(all_dfs, ignore_index=True)
    full_df = full_df.sort_values(by=["Date", "league", "HomeTeam"])
    full_df = full_df.drop_duplicates(subset=["Date", "HomeTeam", "AwayTeam"], keep="last")
    full_df = full_df.reset_index(drop=True)

    # Look if the path already exist and create the parquet file
    config.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    full_df.to_parquet(config.MATCHES_FILE, index=False)

    return full_df


if __name__ == "__main__":
    data = build_dataset()

    print(f"Dataset shape: {data.shape}")
    print(f"Date range: {data['Date'].min().date()} to {data['Date'].max().date()}")
    print("\nMatches per league")
    print(data["league"].value_counts())