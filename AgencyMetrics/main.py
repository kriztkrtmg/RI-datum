"""
ETL pipeline: Extract from Salesforce, transform, and load to Salesforce objects
   #run the pipeline
   python main.py --pipeline all --extract-env prod --load-env pandora
   #run specific pipeline
   python main.py --pipeline branch_summary --extract-env prod --load-env pandora

"""

import sys
import os
import argparse
import importlib
import logging
from datetime import date
from dataclasses import dataclass
from typing import Type, Dict, Any
import pandas as pd

from ETL.Extractor.extractors import BranchSummaryExtractor, DistributionExtractor
from ETL.Transformer.transformers import BranchSummaryTransformer, DistributionTransformer
from ETL.Loader.loaders import BranchMetricSalesforceLoader, DistributionSnapshotSalesforceLoader
from ETL.Base.base_extractor import BaseExtractor
from ETL.Base.base_transformer import BaseTransformer
from ETL.Base.base_loader import BaseSalesforceBulkLoader
from Config import config
from Connector import salesforce_connection

logging.basicConfig(
    level=logging.ERROR,
    format='%(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


@dataclass
class PipelineConfig:
    """Configuration for an ETL pipeline"""
    name: str
    extractor: Type[BaseExtractor]
    transformer: Type[BaseTransformer]
    loader: Type[BaseSalesforceBulkLoader]
    target_object: str


# Pipeline registry
PIPELINES = {
    'branch_summary': PipelineConfig(
        name='Branch Summary',
        extractor=BranchSummaryExtractor,
        transformer=BranchSummaryTransformer,
        loader=BranchMetricSalesforceLoader,
        target_object='Branch_Metric__c',
    ),
    'distribution': PipelineConfig(
        name='Distribution',
        extractor=DistributionExtractor,
        transformer=DistributionTransformer,
        loader=DistributionSnapshotSalesforceLoader,
        target_object='Distribution_Snapshot__c',
    ),
}


class ETLPipeline:
    """Runs ETL pipeline: Extract → Transform → Load"""
    
    def __init__(self, config: PipelineConfig, extract_env: str, load_env: str, output_dir: str = None):
        self.config = config
        self.extract_env = extract_env
        self.load_env = load_env
        self.output_dir = output_dir
    
    def run(self) -> Dict[str, Any]:
        """Execute the full ETL pipeline"""
        extracted = self._extract()
        transformed = self._transform(extracted)
        return self._load(transformed)
    
    def _set_environment(self, env: str):
        """Set Salesforce environment and reload config"""
        os.environ['SF_ENVIRONMENT'] = env
        importlib.reload(config)
        importlib.reload(salesforce_connection)
    
    def _extract(self) -> Dict[str, pd.DataFrame]:
        """Extract data from source environment"""
        self._set_environment(self.extract_env)
        
        print(f"\nExtracting from {self.extract_env}...")
        extractor = self.config.extractor()
        data = extractor.extract_all()
        
        if not data:
            raise ValueError("No data extracted")
        
        total = sum(len(df) for df in data.values())
        print(f"Extracted {total:,} total rows")
        return data
    
    def _transform(self, extracted: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Transform extracted data"""
        print(f"\nTransforming data...")
        transformer = self.config.transformer(
            extracted_data=extracted,
            snapshot_date=date.today(),
            period_type='daily'
        )
        df = transformer.transform()
        
        if df.empty:
            raise ValueError("No data after transformation")
        
        print(f"Transformed: {len(df):,} rows")
        return df
    
    def _load(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Load data to target environment"""
        self._set_environment(self.load_env)
        
        print(f"\nLoading to {self.load_env} ({self.config.target_object})...")
        loader = self.config.loader(environment=self.load_env, output_dir=self.output_dir)
        result = loader.load(df)
        
        print(f"Inserted: {result['successful_count']:,} successful, {result['failed_count']:,} failed")
        return result


def main():
    parser = argparse.ArgumentParser(description='ETL: Salesforce to Salesforce')
    parser.add_argument('--pipeline', default='all', choices=list(PIPELINES.keys()) + ['all'],
                       help='Pipeline to run: branch_summary, distribution, or all (default: all)')
    parser.add_argument('--extract-env', default='prod', choices=['qa', 'prod'],
                       help='Source environment (default: prod)')
    parser.add_argument('--load-env', default='pandora', choices=['qa', 'pandora'],
                       help='Target environment (default: pandora)')
    parser.add_argument('--output-dir', default=None,
                       help='Output directory (default: ./Output)')
    
    args = parser.parse_args()
    
    try:
        pipelines_to_run = list(PIPELINES.keys()) if args.pipeline == 'all' else [args.pipeline]
        all_success = True
        
        for pipeline_name in pipelines_to_run:
            config = PIPELINES[pipeline_name]
            print(f"\n{'='*60}")
            print(f"Running {config.name} Pipeline")
            print(f"{'='*60}")
            
            pipeline = ETLPipeline(config, args.extract_env, args.load_env, args.output_dir)
            result = pipeline.run()
            
            if result['failed_count'] > 0:
                all_success = False
        
        print(f"\n{'='*60}")
        print("All Pipelines Completed")
        print(f"{'='*60}")
        sys.exit(0 if all_success else 1)
        
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    main()
