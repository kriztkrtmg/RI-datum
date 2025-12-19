"""Salesforce data transformers"""

import pandas as pd
from functools import reduce
from ETL.Base.base_transformer import BaseTransformer
from ETL.Transformer.transformer_utils import (
    normalize_branch_column, filter_null_values, 
    safe_numeric_conversion, prepare_numeric_columns, safe_divide
)


class BranchSummaryTransformer(BaseTransformer):
    """Transforms extracted branch metrics into branch summary format"""
    
    DEPARTMENTS = ["Personal", "Commercial", "Trucking", "Benefits"]
    
    QUERY_KEYS = [
        "branch_summary", "new_policies", "cancelled_policies",
        "renewed_policies", "rewritten_policies", "customers_with_email",
        "retained_customers_rewrite", "retained_customers_renewal", "lost_customers",
    ]
    
    REQUIRED_COLS = [
        'TotalActivePolicies', 'TotalCustomers', 'TotalPremium',
        'NewPolicies', 'CancelledPolicies', 'RenewedPolicies', 
        'RewrittenPolicies', 'CustomersWithEmail',
        'RetainedCustomersRewrite', 'RetainedCustomersRenewal', 'LostCustomersCount',
    ]
    
    def transform(self) -> pd.DataFrame:
        """Transform extracted data into branch summary format"""
        base = self._merge_branch_level_metrics()
        if base.empty:
            return pd.DataFrame()
        
        dept = self._build_department_metrics()
        if not dept.empty:
            base = base.merge(dept, on="Branch", how="left")
        
        return self._calculate_metrics(base.fillna(0))
    
    def _merge_branch_level_metrics(self) -> pd.DataFrame:
        """Merge all branch-level metrics from queries"""
        dfs = [self._get_df(key) for key in self.QUERY_KEYS]
        dfs = [df for df in dfs if not df.empty]
        
        if not dfs:
            return pd.DataFrame()
        
        return reduce(lambda l, r: l.merge(r, on="Branch", how="outer"), dfs)
    
    def _get_df(self, key: str) -> pd.DataFrame:
        """Get and normalize DataFrame from extracted data"""
        df = self.extracted_data.get(key, pd.DataFrame())
        if df.empty:
            return df
        
        df = normalize_branch_column(df)
        return df if 'Branch' in df.columns else pd.DataFrame()
    
    def _build_department_metrics(self) -> pd.DataFrame:
        """Pivot department breakdown into department-specific columns"""
        df = self._get_df("department_breakdown")
        if df.empty or 'DepartmentName' not in df.columns:
            return pd.DataFrame()
        
        # Prepare numeric columns
        numeric_cols = ['DeptPolicyCount', 'DeptCustomerCount', 'DeptPremium']
        for col in numeric_cols:
            df[col] = pd.to_numeric(df.get(col, 0), errors='coerce').fillna(0)
        
        # Pivot and flatten
        pivot = df.pivot_table(
            index="Branch", columns="DepartmentName",
            values=numeric_cols, aggfunc="sum", fill_value=0,
        )
        
        # Flatten column names: (metric, dept) -> {dept}_{suffix}
        suffix_map = {
            'DeptPolicyCount': '_Policies_Count',
            'DeptCustomerCount': '_Customer', 
            'DeptPremium': '_Premium'
        }
        pivot.columns = [f"{dept}{suffix_map[metric]}" for metric, dept in pivot.columns]
        
        # Ensure all department columns exist
        for dept in self.DEPARTMENTS:
            for suffix in ['_Policies_Count', '_Customer', '_Premium']:
                col = f"{dept}{suffix}"
                if col not in pivot.columns:
                    pivot[col] = 0.0 if suffix == '_Premium' else 0
        
        return pivot.reset_index()
    
    def _calculate_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all derived metrics"""
        if df.empty:
            return df
        
        # Ensure required columns exist
        for col in self.REQUIRED_COLS:
            if col not in df.columns:
                df[col] = 0
        
        for dept in self.DEPARTMENTS:
            for suffix in ['_Policies_Count', '_Customer', '_Premium']:
                col = f"{dept}{suffix}"
                if col not in df.columns:
                    df[col] = 0.0 if suffix == '_Premium' else 0
        
        # Convert all numeric columns
        numeric_cols = [c for c in df.columns if c != 'Branch']
        df = prepare_numeric_columns(df, numeric_cols, 0.0)
        
        # Split percentages
        total_policies = df["TotalActivePolicies"].replace(0, pd.NA)
        for dept in self.DEPARTMENTS:
            df[f"{dept}_Split_Pct"] = safe_divide(
                df[f"{dept}_Policies_Count"] * 100, total_policies, 0.0
            )
        
        # Ratios - Format as string ratios using split percentages
        # Helper function to format ratio strings from percentage columns
        def format_ratio_string(*cols):
            """Format multiple percentage columns as a ratio string (e.g., '60.0/40.0')"""
            if not all(col in df.columns for col in cols):
                return pd.Series('', index=df.index)
            # Round, fill NaN with 0, convert to string, then join with '/'
            rounded_cols = [df[col].round(1).fillna(0.0).astype(str) for col in cols]
            return rounded_cols[0].str.cat(rounded_cols[1:], sep='/')
        
        # Personal/Commercial Ratio
        df['Personal_Commercial_Ratio'] = format_ratio_string('Personal_Split_Pct', 'Commercial_Split_Pct')
        
        # Personal/Commercial/Trucking Ratio
        df['Personal_Commercial_Trucking_Ratio'] = format_ratio_string(
            'Personal_Split_Pct', 'Commercial_Split_Pct', 'Trucking_Split_Pct'
        )
        
        # Averages
        total_customers = df["TotalCustomers"].replace(0, pd.NA)
        df["Avg_Policies_Per_Customer"] = safe_divide(df["TotalActivePolicies"], total_customers, 0.0)
        df["Avg_Premium_Per_Customer"] = safe_divide(df["TotalPremium"], total_customers, 0.0)
        df["Avg_Premium_Per_Policy"] = safe_divide(df["TotalPremium"], total_policies, 0.0)
        
        # Retained customers
        df["Retained_Customer_Count"] = (
            df["RetainedCustomersRewrite"].fillna(0) + df["RetainedCustomersRenewal"].fillna(0)
        ).astype(int)
        
        # Metadata
        df['snapshot_date'] = self.snapshot_date
        df['period_type'] = self.period_type
        df['IsTestData'] = False
        
        return df.round(2)


class DistributionTransformer(BaseTransformer):
    """Transforms distribution data into normalized format"""
    
    # Query key -> (dimension_column, dimension_type)
    DIMENSION_CONFIG = {
        'state_distribution': ('RiskState', 'state'),
        'carrier_distribution': ('BillingCarrier', 'carrier'),
        'lob_distribution': ('LineofBusiness', 'lob'),
    }
    
    COLUMN_ORDER = [
        'snapshot_date', 'period_type', 'branch',
        'dimension_type', 'dimension_value',
        'policy_count', 'initial_premium', 'customer_count',
        'policy_distribution_pct', 'customer_distribution_pct'
    ]
    
    def transform(self) -> pd.DataFrame:
        """Transform all distribution data into normalized format"""
        results = []
        
        for query_key, (dim_col, dim_type) in self.DIMENSION_CONFIG.items():
            df = self.extracted_data.get(query_key, pd.DataFrame())
            if not df.empty:
                result = self._transform_dimension(df, dim_col, dim_type)
                if not result.empty:
                    results.append(result)
        
        if not results:
            return pd.DataFrame()
        
        combined = pd.concat(results, ignore_index=True)
        combined = filter_null_values(combined, 'dimension_value')
        combined['snapshot_date'] = self.snapshot_date
        combined['period_type'] = self.period_type
        combined['IsTestData'] = False
        
        combined = self._calculate_distribution_percentages(combined)
        
        return combined[[c for c in self.COLUMN_ORDER if c in combined.columns]]
    
    def _transform_dimension(self, df: pd.DataFrame, dim_col: str, dim_type: str) -> pd.DataFrame:
        """Transform a single dimension query"""
        if dim_col not in df.columns:
            return pd.DataFrame()
        
        df = normalize_branch_column(df)
        if 'Branch' not in df.columns:
            return pd.DataFrame()
        
        df = filter_null_values(df, dim_col)
        if df.empty:
            return pd.DataFrame()
        
        return pd.DataFrame({
            'branch': df['Branch'],
            'dimension_type': dim_type,
            'dimension_value': df[dim_col],
            'policy_count': safe_numeric_conversion(df, 'TotalPolicies', 0).astype(int),
            'initial_premium': safe_numeric_conversion(df, 'TotalPremium', 0.0),
            'customer_count': safe_numeric_conversion(df, 'TotalCustomers', 0).astype(int),
        })
    
    def _calculate_distribution_percentages(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate distribution percentages per branch and dimension type"""
        if df.empty:
            return df
        
        for col in ('policy_count', 'customer_count'):
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        group = ['branch', 'dimension_type']
        total_policies = df.groupby(group)['policy_count'].transform('sum').replace(0, pd.NA)
        total_customers = df.groupby(group)['customer_count'].transform('sum').replace(0, pd.NA)
        
        df['policy_distribution_pct'] = safe_divide(df['policy_count'] * 100, total_policies, 0.0)
        df['customer_distribution_pct'] = safe_divide(df['customer_count'] * 100, total_customers, 0.0)
        
        return df
