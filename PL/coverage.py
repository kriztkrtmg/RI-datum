#Coverage script for PERSONAL LINE - HOME/AUTO - Scripted by - Christopher Thokar
"""Importing Modules"""
import os
import sys
import pandas as pd
import pl_schema_generator as pl
pd.options.mode.chained_assignment = None  # default='warn'

total_states = ['AK', 'AL', 'AR', 'AZ', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
    'HI', 'IA', 'ID', 'IL', 'IN', 'KS', 'KY', 'LA', 'MA', 'MD', 'ME', 'MI', 'MN', 'MO',
    'MS', 'MT', 'NC', 'ND', 'NE', 'NH', 'NJ', 'NM', 'NV', 'NY', 'OH', 'OK', 'OR', 'PA',
    'RI', 'SC', 'SD', 'TN', 'TX', 'UT', 'VA', 'VT', 'WA', 'WI', 'WV', 'WY']

def handle_states(row):
    """Updating state field if excluded_states have value

    Args:
        row (pandas.core.series.Series): each row of dataframe

    Returns:
        string: calculated states
    """
    if isinstance(row['excluded_states'], str):
        return ",".join(sorted(set(total_states) - set(row['excluded_states'].split(","))))
    return row['states']

def process_environment(agency_standard_df, dataframe_collections):
    """creates coverage data schema

    Args:
        agency_standard_df (dataframe): agencyStandards dataframe
        dataframe_collections (list): list of dataframe per elementNames

    Returns:
        list: list of coverage dict configs
    """
    dictionary_list = []
    for each_dataframe in dataframe_collections:
        group_elem_choice = dict(
            (each_choice, choice_df)
                for each_choice, choice_df in each_dataframe.groupby('priority'))
        choice_level_dataframe = [
            group_elem_choice.get(each_choice) for each_choice in group_elem_choice]
        choice_priorities_dataframe_list = []
        for each_choice in choice_level_dataframe:
            carrier_section_df = each_choice[
                ['priority','enabled','carrierChoiceCode',
                    'carrierCode','integrationType','products','states']]
            carrier_section_df['products'] = [
                d.split(',') for d in carrier_section_df['products']]
            carrier_section_df['states'] = [
                d.split(',') for d in carrier_section_df['states']]
            carrier_df = carrier_section_df[
                ['enabled','carrierChoiceCode','carrierCode',
                    'integrationType','products','states']]
            carrier_df['carrierChoiceCode'] = [
                None if isinstance(d, float)
                else d for d in carrier_df['carrierChoiceCode']]
            carrier_df['enabled'] = [
                None if isinstance(d, float)
                else True if d.lower() == 'true'
                else False for d in carrier_df['enabled']]
            carrier_section_df['carriers'] = carrier_df.to_dict(orient='records')
            carrier_section_df.drop(columns = [
                'enabled','carrierChoiceCode','carrierCode',
                    'integrationType','products','states'], inplace=True)
            carrier_section_df = carrier_section_df.groupby('priority').agg(
                {'carriers': lambda x: x.tolist()}).reset_index()
            each_choice.drop(columns=[
                'carrierChoiceCode','carrierCode','integrationType','states'], inplace=True)
            each_choice.drop_duplicates(inplace=True)
            each_choice = each_choice.merge(carrier_section_df, how='left', on='priority')
            choice_section_df = each_choice[
                ['elementName','priority', 'name', 'value', 'carriers']]
            choice_df = choice_section_df[
                ['priority', 'name', 'value', 'carriers']]
            choice_df['name'] = [
                None if isinstance(d, float)
                else d for d in choice_df['name']]
            choice_df['value'] = [
                None if isinstance(d, float)
                else d for d in choice_df['value']]
            choice_section_df['choices'] = choice_df.to_dict(orient='records')
            choice_section_df.drop(columns=['name','value','carriers'], inplace=True)
            choice_priorities_dataframe_list.append(choice_section_df)

        all_choices = pd.concat(choice_priorities_dataframe_list)
        each_elementName_df = each_dataframe[
            ['elementName','label','coverage-priority','inputType',
                'products','priority','calculation','vehicleSpecific']]
        each_elementName_df.drop_duplicates(subset='priority',inplace=True)
        each_elementName_df = each_elementName_df.merge(
            all_choices, how='left', on=['elementName','priority'])
        each_elementName_df.drop(columns='priority', inplace=True)
        each_elementName_df.rename(columns={'coverage-priority':'priority'}, inplace=True)
        each_elementName_df = each_elementName_df.groupby(
            ['elementName','label','inputType','priority',
                'products','calculation','vehicleSpecific']).agg(
                    {'choices': lambda x : x.tolist()}).reset_index()

        is_calculation = each_dataframe['calculation'].unique()
        is_calculation = True if ",".join(is_calculation).lower() == 'true' else False
        if is_calculation:
            calculation_df = each_dataframe[
                ['elementName','parentElementName','range_min',
                    'range_max','range_gap','range_unit']]
            calculation_df.drop_duplicates(keep='first', inplace=True)
            range_df = calculation_df[['range_min', 'range_max', 'range_gap', 'range_unit']]
            range_df.rename(columns=
                {'range_min':'min','range_max':'max','range_gap':'gap','range_unit':'unit'}
                , inplace=True)
            calculation_df['range'] = range_df.to_dict(orient='records')
            calculation_df.drop(columns=[
                'range_min','range_max','range_gap','range_unit'], inplace=True)
            each_elementName_df = each_elementName_df.merge(
                calculation_df, how='left', on='elementName')

        get_agencyStandard = agency_standard_df[
            agency_standard_df['elementName'].isin(each_elementName_df['elementName'])]
        if get_agencyStandard.empty:
            elementName = each_elementName_df['elementName'].values
            pl.logger.warn(f"AGENCY STANDARD NOT FOUND FOR ELEMENT NAME {elementName}")
        else:
            agency_df = get_agencyStandard[['states', 'value']]
            for index, row in agency_df.iterrows():
                row['states'] = row['states'].split(",")
            get_agencyStandard['agencyStandards'] = agency_df.to_dict(orient='records')
            get_agencyStandard.drop(columns=['states','value','products'], inplace=True)
            get_agencyStandard = get_agencyStandard.groupby('elementName').agg(
                {'agencyStandards': lambda x : x.tolist()}).reset_index()
            each_elementName_df = each_elementName_df.merge(
                get_agencyStandard, how='left', on='elementName')

        each_elementName_df['products'] = [d.split(',') for d in each_elementName_df['products']]
        each_elementName_df['vehicleSpecific'] = [
            True if d.lower() == 'true'
            else False for d in each_elementName_df['vehicleSpecific']]
        each_elementName_df['calculation'] = [
            True if d.lower() == 'true'
            else False for d in each_elementName_df['calculation']]
        each_elementName_df['priority'] = [
            int(d) for d in each_elementName_df['priority']]
        each_elementName_df['_id'] = each_elementName_df['elementName']
        id_column = each_elementName_df.pop('_id')
        each_elementName_df.insert(0, '_id', id_column)
        if each_elementName_df['inputType'].values == "CURRENCY":
            each_elementName_df.drop(columns=['choices'], inplace= True)
        each_schema = each_elementName_df.to_dict(orient='records')
        dictionary_list.append(each_schema)
    return dictionary_list


def deploy_coverage(coverage_filename, ags_filename):
    """Generate coverage schema

    Args:
        coverage_filename (string): coverage file name
        ags_filename (string): agency standard file name

    Raises:
        pl.SGException: _description_

    Returns:
        list: coverage data config list
    """
    try:
        cov_csv_file_path = os.path.join(pl.csv_path, coverage_filename + '.csv')
        ags_csv_file_path = os.path.join(pl.csv_path, ags_filename + '.csv')
        coverages_df = pd.read_csv(cov_csv_file_path, dtype=str)
        agency_standard_df = pd.read_csv(ags_csv_file_path, dtype=str)
        coverages_df['priority'] = [int(d) for d in coverages_df['priority']]
        coverages_df['states'] = coverages_df.apply(handle_states, axis=1)
        coverages_df.drop(columns=['excluded_states','Remarks','Additional Remarks'], inplace=True)
        group_elem = dict((elem, elem_df) for elem, elem_df in coverages_df.groupby('elementName'))
        dataframe_collections = [group_elem.get(each_elem) for each_elem in group_elem]
        list_schema = process_environment(agency_standard_df, dataframe_collections)
        flat_list = [item for sublist in list_schema for item in sublist]
    except pl.SGException:
        raise pl.SGException(scope=sys._getframe().f_code.co_name)
    else:
        pl.logger.info('Coverage Configuration Created')
        return flat_list
