import pandas as pd

from src import config


def expected_score(rating_a: float, rating_b: float) -> float:
    """
    Calculate the expected score between two teams using their ratings.

    Args: 
        rating_a (float): Team rating value A.
        rating_b (float): Team rating value B.
    
    Returns:
        float: Expected score for team A against team B.
    """
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))


def goal_diff_multiplier(goal_diff: int) -> float:
    """
    Calculate the goal difference and return the multiplier based on the number of goals.

    Args:
        goal_diff (int): Goal difference.
    
    Returns:
        float: Goal difference multiplier.    
    """
    goal_diff = abs(goal_diff)

    # World Football Elo diminishing returns weighting, avoids freezing ratings on draws  
    if goal_diff <= 1:
        return 1.0
    elif goal_diff == 2:
        return 1.5
    else:
        return (11 + goal_diff) / 8 


def compute_elo_ratings(df: pd.DataFrame, k_factor: float = config.ELO_K, 
                        home_advantage: float = config.ELO_HOME_ADVANTAGE,
                        regression: float = config.ELO_SEASON_REGRESSION) -> pd.DataFrame:
    """
    Calculate the Elo for home teams, away teams, the difference between them and the expected score.
    
    Args:
        df (pd.DataFrame): Full dataset across all leagues and seasons.
        k_factor (float): Learning rate.
        home_advantage (float): Value of the home-field advantage.
        regression (float): Fraction by which ratings regress toward ELO_INITIAL between seasons.

    Returns:
        pd.DataFrame: Match DataFrame with pre-match elo columns added.
    """
    # Chronological order prevents future matches from leaking into past ratings
    df = df.copy().sort_values(by=["Date", "league", "HomeTeam"]).reset_index(drop=True)

    ratings = {}
    last_season = {}
    result_scores = {"H": 1.0, "D": 0.5, "A": 0.0}

    home_elos, away_elos, elo_diffs, expected_homes = [], [], [], []

    for row in df.itertuples(index=False):
        home = row.HomeTeam
        away = row.AwayTeam

        for team in (home, away):
            elo = ratings.get(team, config.ELO_INITIAL)
            if team in last_season and last_season[team] != row.season:
                elo = elo * (1 - regression) + config.ELO_INITIAL * regression
            ratings[team] = elo

        home_elo = ratings[home]
        away_elo = ratings[away]
        exp_home = expected_score(home_elo + home_advantage, away_elo)

        # Record pre-match ratings before updating with the match outcome
        home_elos.append(home_elo)
        away_elos.append(away_elo)
        elo_diffs.append(home_elo - away_elo)
        expected_homes.append(exp_home)

        actual_home = result_scores[row.FTR]
        mult = goal_diff_multiplier(row.FTHG - row.FTAG)
        delta = k_factor * mult * (actual_home - exp_home)

        # Zero-sum update
        ratings[home] = home_elo + delta
        ratings[away] = away_elo - delta
        last_season[home] = row.season
        last_season[away] = row.season

    df["home_elo_pre"] = home_elos
    df["away_elo_pre"] = away_elos
    df["elo_diff"] = elo_diffs
    df["elo_expected_home"] = expected_homes

    return df


if __name__ == "__main__":
    matches = pd.read_parquet(config.MATCHES_FILE)
    elo_matches = compute_elo_ratings(matches)

    home_side = elo_matches[["Date", "HomeTeam", "home_elo_pre"]].rename(columns={"HomeTeam": "team", "home_elo_pre": "elo"})
    away_side = elo_matches[["Date", "AwayTeam", "away_elo_pre"]].rename(columns={"AwayTeam": "team", "away_elo_pre": "elo"})

    latest_elo = (pd.concat([home_side, away_side], ignore_index=True).sort_values("Date")
                  .drop_duplicates(subset=["team"], keep="last").sort_values("elo", ascending=False))

    print(latest_elo.head(15).to_string(index=False))