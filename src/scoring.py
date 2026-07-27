def calculate_umux(df):
    df["umux_score"] = ((df["score1"] - 1) + (df["score2"] - 1)) / 8 * 100
    return df
