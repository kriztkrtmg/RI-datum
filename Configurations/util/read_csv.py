"Module imports."
import pandas as pd

def load_csv(csv_path: str) -> pd.DataFrame:
    """generate csv

    Args:
        csv_path (str): csv file path

    Returns:
        pd.DataFrame: dataframe of required csv
    """
    temp_df = pd.read_csv(csv_path, dtype=str, na_filter=False)
    return temp_df