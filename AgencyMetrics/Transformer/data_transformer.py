import pandas as pd
import time
from datetime import datetime, timedelta
from Transformer.mapper_factory import MapperFactory
from util.logger_config import logger


class DataTransformer(object):

    def __init__(self, dest_org, branch_agency_mapper, test_data_flag):
        self.dest_org = dest_org
        self.branch_agency_mapper = branch_agency_mapper
        self.test_data_flag = True if test_data_flag.lower() == 'true' else False
        self.transformer_registry = {
            "DISTRIBUTION_QUERIES": self.process_distribution_data,
            "BRANCH_SUMMARY_QUERIES": self.process_branch_summary_data,
        }
        self.mapper_registry = {
            "salesforce": self.mapper_for_salesforce_org,
            "supabase": self.mapper_for_supabase_org,
        }
        self.mapper_function = self.mapper_registry.get(self.dest_org)

        self.function_registry = {
            "department_breakdown" : self.process_department_breakdown,
            "customer_longevity" : self.process_customer_longevity,
            "active_policies_last_month" : self.process_active_policies_last_month
        }

    def snapshot_date(self, data_frame):
        data_frame['SnapshotDate'] = datetime.now().strftime('%Y-%m-%d')
        return data_frame

    def calculate_days_for_range(self, effective_date, expiration_date, today):
        """
        Calculate days for a date range based on the three rules.
        
        Rule 1: If effective date > today → 0 days
        Rule 2: If effective date ≤ today AND expiration date > today → (today - effective date) days
        Rule 3: If both dates ≤ today → (expiration date - effective date) days
        """
        if effective_date > today:
            # Rule 1: Future effective date
            return 0
        elif expiration_date > today:
            # Rule 2: Past effective, future expiration
            return (today - effective_date).days
        else:
            # Rule 3: Both dates in past
            return (expiration_date - effective_date).days

    def merge_overlapping_intervals(self, intervals):
        """
        Merge overlapping date intervals.
        
        Args:
            intervals: List of (effective_date, expiration_date) tuples
            
        Returns:
            List of merged (effective_date, expiration_date) tuples
        """
        if not intervals:
            return []
        
        # Sort by effective date
        sorted_intervals = sorted(intervals, key=lambda x: x[0])
        merged = [sorted_intervals[0]]
        
        for current_eff, current_exp in sorted_intervals[1:]:
            last_eff, last_exp = merged[-1]
            
            # Check if intervals overlap: max(effective1, effective2) <= min(expiration1, expiration2)
            if max(last_eff, current_eff) <= min(last_exp, current_exp):
                # Merge intervals: take min of effective dates and max of expiration dates
                merged[-1] = (min(last_eff, current_eff), max(last_exp, current_exp))
            else:
                # No overlap, add as new interval
                merged.append((current_eff, current_exp))
        
        return merged

    def calculate_account_longevity(self, account_df, today):
        """
        Calculate total longevity days for an account, handling overlapping date ranges.
        
        Args:
            account_df: DataFrame with records for a single account
            today: Current date for calculations
            
        Returns:
            Total longevity days (accounting for overlaps)
        """
        # Collect all date ranges
        intervals = list(zip(
            account_df['VRNA__Effective_Date__c'],
            account_df['VRNA__Expiration_Date__c']
        ))
        
        # Merge overlapping intervals
        merged_intervals = self.merge_overlapping_intervals(intervals)
        
        # Calculate days for each merged interval and sum
        total_days = 0
        for eff_date, exp_date in merged_intervals:
            days = self.calculate_days_for_range(eff_date, exp_date, today)
            total_days += days
        
        return total_days

    def process_customer_longevity(self, data_frame):
        data_frame['VRNA__Effective_Date__c'] = pd.to_datetime(data_frame['VRNA__Effective_Date__c'], errors='coerce')
        data_frame['VRNA__Expiration_Date__c'] = pd.to_datetime(data_frame['VRNA__Expiration_Date__c'], errors='coerce')
        data_frame['VRNA__Cancellation_Date__c'] = pd.to_datetime(data_frame['VRNA__Cancellation_Date__c'], errors='coerce')
        data_frame['VRNA__Expiration_Date__c'] = data_frame['VRNA__Cancellation_Date__c'].fillna(data_frame['VRNA__Expiration_Date__c'])

        data_frame = data_frame[data_frame['VRNA__Expiration_Date__c'] >= data_frame['VRNA__Effective_Date__c']]
        today = datetime.now()
        temp_result = []
        for account, account_df in data_frame.groupby('VRNA__Account__c'):
            longevity_days = self.calculate_account_longevity(account_df, today)
            branch = account_df['VRNA__Branch__c'].iloc[0] if len(account_df) > 0 else None
            temp_result.append({
                'Account': account,
                'Branch': branch,
                'Longevity_Days': longevity_days
            })
        temp_results_df = pd.DataFrame(temp_result)

        branch_results = []
        for branch, branch_df in temp_results_df.groupby('Branch'):
            total_longevity = branch_df['Longevity_Days'].sum()
            account_count = len(branch_df)
            avg_longevity = total_longevity / account_count if account_count > 0 else 0
            avg_longevity_years = (avg_longevity / 365).round(2)
            branch_results.append({
                'Branch': branch,
                'CustomerLongevity': avg_longevity_years
            })
        branch_results_df = pd.DataFrame(branch_results)
        return branch_results_df

    def metric_calculator(self, numerator, denominator, percentage_flag):
        if percentage_flag:
            return (numerator / denominator.replace(0, 1) * 100).fillna(0).round(2)
        return (numerator / denominator.replace(0, 1)).fillna(0).round(2)

    def process_total_policies(self, data_frame):
        total_policies = data_frame.groupby(['Branch'])['TotalPolicies'].transform('sum').replace(0, pd.NA)
        data_frame['PolicyDistributionPercentage'] = self.metric_calculator(data_frame['TotalPolicies'], total_policies, True)
        total_customers = data_frame.groupby(['Branch'])['TotalCustomers'].transform('sum').replace(0, pd.NA)
        data_frame['CustomerDistributionPercentage'] = self.metric_calculator(data_frame['TotalCustomers'], total_customers, True)
        return data_frame

    def process_category_distribution(self, dimension_type, data_frame):
        dimension_config_set = {
            'state_distribution': {
                'dimension_value': 'RiskState',
                'dimension_type': 'state'
            },
            'carrier_distribution': {
                'dimension_value': 'BillingCarrier',
                'dimension_type': 'carrier'
            },
            'lob_distribution': {
                'dimension_value': 'LineofBusiness',
                'dimension_type': 'lob'
            }
        }
        dimension_config = dimension_config_set.get(dimension_type)
        data_frame['DimensionType'] = dimension_config.get('dimension_type')
        data_frame = data_frame.rename(columns={dimension_config.get('dimension_value') : 'DimensionValue'})

        self.process_total_policies(data_frame)
        return data_frame

    def process_distribution_data(self, query_results):
        data_frame_list = []
        for key, value in query_results.items():
            data_frame_list.append(self.process_category_distribution(key, value))
        distribution_df = pd.concat(data_frame_list)
        distribution_df = self.snapshot_date(distribution_df)
        return distribution_df

    def process_department_breakdown(self, data_frame):
        pivoted_counts = data_frame.pivot_table(
            index='Branch',
            columns='DepartmentName',
            values='DeptPolicyCount',
            aggfunc='sum',
            fill_value=0
        )
        count_rename = {
            'Personal': 'PersonalPoliciesCount',
            'Commercial': 'CommercialPoliciesCount',
            'Trucking': 'TruckingPoliciesCount',
            'Benefits': 'BenefitsPoliciesCount'
        }
        pivoted_counts.rename(columns=count_rename, inplace=True)

        pivoted_premiums = data_frame.pivot_table(
            index='Branch',
            columns='DepartmentName',
            values='DeptPremium',
            aggfunc='sum',
            fill_value=0
        )

        premium_rename = {
            'Personal': 'PersonalPremium',
            'Commercial': 'CommercialPremium',
            'Trucking': 'TruckingPremium',
            'Benefits': 'BenefitsPremium'
        }
        pivoted_premiums.rename(columns=premium_rename, inplace=True)

        pivoted_customers = data_frame.pivot_table(
            index='Branch',
            columns='DepartmentName',
            values='DeptCustomerCount',
            aggfunc='sum',
            fill_value=0
        )

        customer_rename = {
            'Personal': 'PersonalCustomersCount',
            'Commercial': 'CommercialCustomersCount',
            'Trucking': 'TruckingCustomersCount',
            'Benefits': 'BenefitsCustomersCount'
        }
        pivoted_customers.rename(columns=customer_rename, inplace=True)
        pivoted = pd.concat([pivoted_counts, pivoted_premiums, pivoted_customers], axis=1).reset_index()
        return pivoted

    def fill_missing_daily_columns(self, data_frame):
        """
        Fills missing daily metric columns with 0 to handle empty query results
        """
        monthly_columns = [
            'NewPoliciesThisMonth',
            'RenewedPoliciesThisMonth',
            'RewrittenPoliciesThisMonth',
            'CancelledPoliciesThisMonth',
            'NewCustomersThisMonth',
            'LostCustomersThisMonth',
            'ActivePoliciesThisMonth',
            'TotalCustomersThisMonth',
            'TotalInitialPremiumThisMonth',
            'ExpiringPolicies'
        ]
        
        for col in monthly_columns:
            if col not in data_frame.columns:
                data_frame[col] = 0
        
        return data_frame


    def process_active_policies_last_month(self, data_frame):
        if data_frame.empty:
            return data_frame

        today = datetime.now()
        first_day_this_month = today.replace(day=1)
        last_day_last_month = first_day_this_month - timedelta(days=1)
        first_day_last_month = last_day_last_month.replace(day=1)
        last_day_month_before_last = first_day_last_month - timedelta(days=1)

        target_month_str = last_day_month_before_last.strftime('%Y-%m')

        # Filter where Snapshot_Date__c starts with the target month (2 months ago — baseline for last month's retention)
        df_filtered = data_frame[data_frame['Snapshot_Date__c'].astype(str).str.startswith(target_month_str)].copy()

        if not df_filtered.empty and 'Branch_Name__c' in df_filtered.columns:
            df_filtered = df_filtered.sort_values('Snapshot_Date__c').drop_duplicates(subset=['Branch_Name__c'], keep='last')

        df_filtered.rename(columns={'Total_Active_Policies__c': 'TotalActivePoliciesLastMonthEnd'}, inplace=True)
        df_filtered.drop(columns=['Snapshot_Date__c'], inplace=True, errors='ignore')

        # Also extract last month's end-of-month policies (baseline for current month's running retention)
        last_month_str = last_day_last_month.strftime('%Y-%m')
        df_current_baseline = data_frame[data_frame['Snapshot_Date__c'].astype(str).str.startswith(last_month_str)].copy()
        if not df_current_baseline.empty and 'Branch_Name__c' in df_current_baseline.columns:
            df_current_baseline = df_current_baseline.sort_values('Snapshot_Date__c').drop_duplicates(subset=['Branch_Name__c'], keep='last')
            df_current_baseline = df_current_baseline[['Branch_Name__c', 'Total_Active_Policies__c']].rename(
                columns={'Total_Active_Policies__c': 'TotalActivePoliciesCurrentBaseline'}
            )
            if not df_filtered.empty:
                df_filtered = pd.merge(df_filtered, df_current_baseline, on='Branch_Name__c', how='outer')

        return df_filtered

    def process_retained_customers(self, data_frame):
        """
        Process retained customers and calculate customer retention rate.
        """
        if data_frame.empty or data_frame.columns.empty:
            return pd.DataFrame(columns=['Branch', 'RetainedCustomers'])

        current_day = datetime.now().day

        if current_day < 16:
            # Fresh calculation using TotalActivePoliciesLastMonthEnd (from 2 months ago end) and LostPoliciesLastMonth
            if 'TotalActivePoliciesLastMonthEnd' in data_frame.columns and 'LostPoliciesLastMonth' in data_frame.columns:
                data_frame['TotalActivePoliciesLastMonthEnd'] = pd.to_numeric(data_frame['TotalActivePoliciesLastMonthEnd'], errors='coerce').fillna(0)
                data_frame['LostPoliciesLastMonth'] = pd.to_numeric(data_frame['LostPoliciesLastMonth'], errors='coerce').fillna(0)
                
                # retained customers will be Total_Active_Policies__c - LostPoliciesLastMonth
                data_frame['RetainedPolicies'] = (data_frame['TotalActivePoliciesLastMonthEnd'] - data_frame['LostPoliciesLastMonth']).clip(lower=0)
                
                # the calulcation should be first lostpolicieslastmonth/totalactivepolicies of the previous month
                # retention rate to be calculated as 100%-(LostPoliciesLastMonth/Total_Active_Policies__c)*12
                annualized_churn = (data_frame['LostPoliciesLastMonth'] / data_frame['TotalActivePoliciesLastMonthEnd'].replace(0, 1)) * 12
                data_frame['PolicyRetentionRate'] = (1 - annualized_churn) * 100
                
                # If total policies is 0, retention rate should be 0
                data_frame.loc[data_frame['TotalActivePoliciesLastMonthEnd'] == 0, 'PolicyRetentionRate'] = 0.0
                
                # Ensure retention rate does not go below 0
                data_frame['PolicyRetentionRate'] = data_frame['PolicyRetentionRate'].clip(lower=0).round(2)
                
                data_frame.drop(columns=['TotalActivePoliciesLastMonthEnd'], inplace=True, errors='ignore')
            else:
                data_frame['RetainedPolicies'] = 0
                data_frame['PolicyRetentionRate'] = 0.0
        else:
            # Reuse stored values
            if 'Retained_Customers_Count__c' in data_frame.columns:
                data_frame.rename(columns={
                    'Retained_Customers_Count__c': 'RetainedPolicies',
                    'Customer_Retention_Rate__c': 'PolicyRetentionRate'
                }, inplace=True)
            else:
                data_frame['RetainedPolicies'] = 0
                data_frame['PolicyRetentionRate'] = 0.0

        # Current month retention rate — always calculated fresh every day
        if 'TotalActivePoliciesCurrentBaseline' in data_frame.columns and 'LostPoliciesThisMonth' in data_frame.columns:
            data_frame['TotalActivePoliciesCurrentBaseline'] = pd.to_numeric(data_frame['TotalActivePoliciesCurrentBaseline'], errors='coerce').fillna(0)
            data_frame['LostPoliciesThisMonth'] = pd.to_numeric(data_frame['LostPoliciesThisMonth'], errors='coerce').fillna(0)

            current_annualized_churn = (data_frame['LostPoliciesThisMonth'] / data_frame['TotalActivePoliciesCurrentBaseline'].replace(0, 1)) * 12
            data_frame['CurrentMonthPolicyRetentionRate'] = ((1 - current_annualized_churn) * 100).clip(lower=0).round(2)
            data_frame.loc[data_frame['TotalActivePoliciesCurrentBaseline'] == 0, 'CurrentMonthPolicyRetentionRate'] = 0.0
            data_frame.drop(columns=['TotalActivePoliciesCurrentBaseline'], inplace=True, errors='ignore')
        else:
            data_frame['CurrentMonthPolicyRetentionRate'] = 0.0

        if 'Total_Customers__c' in data_frame.columns:
            data_frame.drop(columns=['Total_Customers__c'], inplace=True, errors='ignore')

        return data_frame

    
    def calculate_metrics(self, data_frame):
        if data_frame.empty:
            return data_frame
        field_set = {
            'PersonalPremium': ('PersonalSplitPercentage', 'TotalAnnualizedPremium'),
            'CommercialPremium': ('CommercialSplitPercentage', 'TotalAnnualizedPremium'),
            'TruckingPremium': ('TruckingSplitPercentage', 'TotalAnnualizedPremium'),
            'BenefitsPremium': ('BenefitsSplitPercentage', 'TotalAnnualizedPremium')
        }

        for field, metric_fields in field_set.items():
            data_frame[metric_fields[0]] = self.metric_calculator(data_frame[field], data_frame[metric_fields[1]], True)

        data_frame['AveragePoliciesPerCustomer'] = self.metric_calculator(data_frame['TotalActivePolicies'], data_frame['TotalCustomers'], False)
        data_frame['AveragePremiumPerCustomer'] = self.metric_calculator(data_frame['TotalAnnualizedPremium'], data_frame['TotalCustomers'], False)
        data_frame['AveragePremiumPerPolicy'] = self.metric_calculator(data_frame['TotalAnnualizedPremium'], data_frame['TotalActivePolicies'], False)
        return data_frame

    def process_branch_summary_data(self, query_results):
        data_frame_list = []
        for key, value in query_results.items():
            func = self.function_registry.get(key)
            df = func(value) if func else value

            if isinstance(df, pd.DataFrame) and not df.empty:
                # Normalize Branch column name - handle variations like Branch_Name__c, VRNA__Branch__c
                for branch_col in ('Branch_Name__c', 'VRNA__Branch__c'):
                    if branch_col in df.columns and 'Branch' not in df.columns:
                        df.rename(columns={branch_col: 'Branch'}, inplace=True)
                        break
                if 'Branch' not in df.columns:
                    continue
                data_frame_list.append(df)

        if len(data_frame_list) > 1:
            merged_df = data_frame_list[0]
            for data_frame in data_frame_list[1:]:
                merged_df = pd.merge(merged_df, data_frame, on='Branch', how='outer')
            if 'TotalCustomers' in merged_df.columns:
                merged_df = merged_df[merged_df['TotalCustomers'].notna() & (merged_df['TotalCustomers'] > 0)]
            merged_df = self.snapshot_date(merged_df)
            merged_df = self.fill_missing_daily_columns(merged_df)
            merged_df = self.process_retained_customers(merged_df)
            merged_df = self.calculate_metrics(merged_df)
            return merged_df

        single_df = data_frame_list[0]
        single_df = self.snapshot_date(single_df)
        single_df = self.fill_missing_daily_columns(single_df)
        single_df = self.process_retained_customers(single_df)
        single_df = self.calculate_metrics(single_df)
        return single_df

    def mapper_for_salesforce_org(self, transformed_data):
        final_data = {}
        table_mapper_registry = {
            "BRANCH_SUMMARY_QUERIES" : MapperFactory.SALESFORCE_BRANCH_SUMMARY_OBJECT_NAME,
            "DISTRIBUTION_QUERIES" : MapperFactory.SALESFORCE_DISTRIBUTION_OBJECT_NAME,
        }
        column_mapper_registry = {
            "BRANCH_SUMMARY_QUERIES" : MapperFactory.SALESFORCE_BRANCH_SUMMARY_MAPPING,
            "DISTRIBUTION_QUERIES" : MapperFactory.SALESFORCE_DISTRIBUTION_MAPPING,
        }
        for key, data_frame in transformed_data.items():
            if self.test_data_flag:
                data_frame['IsTestData'] = True
            else:
                data_frame['IsTestData'] = False
            data_frame['Agency'] = data_frame['Branch'].map(self.branch_agency_mapper).fillna('')
            column_mapper = column_mapper_registry.get(key)
            required_columns = list(column_mapper.values())
            data_frame.rename(columns=column_mapper, inplace=True)
            for col in required_columns:
                if col not in data_frame.columns:
                    data_frame[col] = 0
            data_frame = data_frame[required_columns]
            final_data[table_mapper_registry.get(key)] = data_frame
        return final_data

    def mapper_for_supabase_org(self, transformed_data):
        # TODO: Implement column mapping for supabase org
        return transformed_data

    def transform_data(self, extracted_data: dict) -> dict:
        transformed_data = {}
        total_groups = len(extracted_data)
        logger.info(f"  transform_data() — {total_groups} group(s) to transform: {list(extracted_data.keys())}")

        for g_idx, (query_metric, query_results) in enumerate(extracted_data.items(), start=1):
            transformer_function = self.transformer_registry.get(query_metric)
            if not transformer_function:
                logger.info(f"  [{g_idx}/{total_groups}] {query_metric} — no transformer registered, skipping.")
                continue

            input_rows = sum(len(df) for df in query_results.values() if isinstance(df, pd.DataFrame))
            logger.info(f"  [{g_idx}/{total_groups}] Transforming '{query_metric}'  (input: {len(query_results)} DataFrames, ~{input_rows} total rows)...")
            t0 = time.time()

            result_df = transformer_function(query_results)
            transformed_data[query_metric] = result_df

            output_rows = len(result_df) if isinstance(result_df, pd.DataFrame) else 0
            output_cols = len(result_df.columns) if isinstance(result_df, pd.DataFrame) else 0
            elapsed = time.time() - t0
            logger.info(f"  [{g_idx}/{total_groups}] ✓ '{query_metric}' → {output_rows} rows, {output_cols} cols  ({elapsed:.2f}s)")

        logger.info(f"  Applying column/table mapper: {self.mapper_function.__name__}...")
        t0 = time.time()
        # with pd.ExcelWriter('transformed_data_before_mapping.xlsx') as writer:
        #     for key, df in transformed_data.items():
        #         df.to_excel(writer, sheet_name=key, index=False)
        mapped_data = self.mapper_function(transformed_data)
        logger.info(f"  ✓ Mapper complete — {len(mapped_data)} object(s) ready  ({time.time() - t0:.2f}s)")
        for obj_name, df in mapped_data.items():
            row_count = len(df) if isinstance(df, pd.DataFrame) else 0
            logger.info(f"    • {obj_name}: {row_count} rows")
        return mapped_data