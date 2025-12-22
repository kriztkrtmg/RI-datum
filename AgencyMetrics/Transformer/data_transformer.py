import pandas as pd
from datetime import datetime
from Transformer.mapper_factory import MapperFactory
class DataTransformer(object):

    def __init__(self, dest_org, test_data_flag):
        self.dest_org = dest_org
        self.test_data_flag = test_data_flag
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
        }

    def snapshot_date(self, data_frame):
        data_frame['SnapshotDate'] = datetime.now().strftime('%Y-%m-%d')
        return data_frame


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
    
    def calculate_metrics(self, data_frame):
        if data_frame.empty:
            return data_frame
        field_set = {
            'PersonalPoliciesCount': ('PersonalSplitPercentage', 'TotalActivePolicies'),
            'CommercialPoliciesCount': ('CommercialSplitPercentage', 'TotalActivePolicies'),
            'TruckingPoliciesCount': ('TruckingSplitPercentage', 'TotalActivePolicies'),
            'BenefitsPoliciesCount': ('BenefitsSplitPercentage', 'TotalActivePolicies')
        }

        for field, metric_fields in field_set.items():
            data_frame[metric_fields[0]] = self.metric_calculator(data_frame[field], data_frame[metric_fields[1]], True)

        data_frame['AveragePoliciesPerCustomer'] = self.metric_calculator(data_frame['TotalActivePolicies'], data_frame['TotalCustomers'], False)
        data_frame['AveragePremiumPerCustomer'] = self.metric_calculator(data_frame['TotalPremium'], data_frame['TotalCustomers'], False)
        data_frame['AveragePremiumPerPolicy'] = self.metric_calculator(data_frame['TotalPremium'], data_frame['TotalActivePolicies'], False)
        data_frame['RetainedCustomerCount'] = data_frame['RetainedCustomersRewrite'].fillna(0) + data_frame['RetainedCustomersRenewal'].fillna(0)
        data_frame['LostCustomersCount'] = data_frame['LostCustomersCount'].fillna(0)
        return data_frame

    def process_branch_summary_data(self, query_results):
        data_frame_list = []
        for key, value in query_results.items():
            function_name = self.function_registry.get(key)
            if function_name:
                data_frame_list.append(function_name(value))
            else:
                data_frame_list.append(value)
        
        if len(data_frame_list) > 1:
            merged_df = data_frame_list[0]
            for data_frame in data_frame_list[1:]:
                merged_df = pd.merge(merged_df, data_frame, on='Branch', how='outer')
            merged_df = self.snapshot_date(merged_df)
            merged_df = self.calculate_metrics(merged_df)
            return merged_df

        
        single_df = data_frame_list[0]
        single_df = self.snapshot_date(single_df)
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

            column_mapper = column_mapper_registry.get(key)
            required_columns = list(column_mapper.values())
            data_frame.rename(columns=column_mapper, inplace=True)
            data_frame = data_frame[required_columns]
            final_data[table_mapper_registry.get(key)] = data_frame
        return final_data

    def mapper_for_supabase_org(self, transformed_data):
        # TODO: Implement column mapping for supabase org
        return transformed_data

    def transform_data(self, extracted_data):
        transformed_data = {}
        for query_metric, query_results in extracted_data.items():
            transformer_function = self.transformer_registry.get(query_metric)
            if transformer_function:
                transformed_data[query_metric] = transformer_function(query_results)
        # with pd.ExcelWriter('transformed_data_before_mapping.xlsx') as writer:
        #     for key, df in transformed_data.items():
        #         df.to_excel(writer, sheet_name=key, index=False)
        return self.mapper_function(transformed_data)