"""Base transformer for data transformation"""

import pandas as pd
from typing import Dict, Optional
from abc import ABC, abstractmethod
from datetime import date


class BaseTransformer(ABC):
    """Base class for transforming extracted data into target format"""
    
    def __init__(self, extracted_data: Dict[str, pd.DataFrame], 
                 snapshot_date: Optional[date] = None,
                 period_type: str = 'daily'):
        self.extracted_data = extracted_data
        self.snapshot_date = snapshot_date or date.today()
        self.period_type = period_type
    
    @abstractmethod
    def transform(self) -> pd.DataFrame:
        """Transform extracted data into target format for loading"""
        pass

