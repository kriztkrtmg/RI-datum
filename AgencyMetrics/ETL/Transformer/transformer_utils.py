"""Utility functions for data transformers"""

import pandas as pd
from typing import List

__all__ = [
    'normalize_branch_column',
    'filter_null_values',
    'safe_numeric_conversion',
    'prepare_numeric_columns',
    'safe_divide'
]


def normalize_branch_column(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize branch column name to 'Branch'"""
    if df.empty or 'Branch' in df.columns:
        return df
    
    if 'VRNA__Branch__c' in df.columns:
        return df.rename(columns={'VRNA__Branch__c': 'Branch'})
    elif 'branch' in df.columns:
        return df.rename(columns={'branch': 'Branch'})
    
    return df


def filter_null_values(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Filter out null and empty values from a column"""
    if df.empty or column not in df.columns:
        return df
    
    df = df[df[column].notna()]
    df = df[df[column] != '']
    
    return df


def safe_numeric_conversion(df: pd.DataFrame, column: str, default: float = 0.0) -> pd.Series:
    """Safely convert a column to numeric with default value"""
    if column not in df.columns:
        return pd.Series([default] * len(df), index=df.index)
    
    return pd.to_numeric(df[column], errors='coerce').fillna(default)


def prepare_numeric_columns(df: pd.DataFrame, numeric_cols: List[str], default: float = 0.0) -> pd.DataFrame:
    """Convert multiple columns to numeric with defaults"""
    df = df.copy()
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(default)
        else:
            df[col] = default
    return df


def safe_divide(numerator: pd.Series, denominator: pd.Series, default: float = 0.0) -> pd.Series:
    """Safely divide two series, handling division by zero and NA values"""
    # Replace 0 and NaN with NA to avoid division by zero
    denominator_clean = denominator.replace(0, pd.NA).fillna(pd.NA)
    result = numerator / denominator_clean
    return result.fillna(default).round(2)

