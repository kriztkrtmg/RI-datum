#Coverage script for PERSONAL LINE - HOME/AUTO - Scripted by - Christopher Thokar
"""Importing Modules"""
import os
import pandas as pd
import pl_schema_generator as pl
from util.ezlynx import process_ezlynx_config
pd.options.mode.chained_assignment = None

total_states = ["AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA", "MD", "ME", "MI", "MN", "MO",
    "MS", "MT", "NC", "ND", "NE", "NH", "NJ", "NM", "NV", "NY", "OH", "OK", "OR", "PA",
    "RI", "SC", "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY"]

def handle_states(row):
    """Updating state field if excluded_states have value

    Args:
        row (pandas.core.series.Series): each row of dataframe

    Returns:
        string: calculated states
    """
    if isinstance(row["excluded_states"], str) and row["excluded_states"] :
        return ",".join(sorted(set(total_states) - set(row["excluded_states"].split(","))))
    return row["states"]

def create_agency_standard(agency_standard_df, element_name, product):
    """Create agency standard block if exist

    Args:
        agency_standard_df (pd.Dataframe): agency standard sheet
        element_name (string): elementName
        product (string): procuct (HOME/AUTO)

    Returns:
        list: list of objects for agency standard
    """
    agency_standard_df = agency_standard_df[
        (agency_standard_df["elementName"] == element_name) &
        (agency_standard_df["products"].isin(product))
    ]
    if agency_standard_df.empty:
        pl.logger.info(f"AGENCY STANDARD NOT FOUND FOR ELEMENT NAME {element_name}")
        return None
    agency_standard_df["value"] = [str(d) for d in agency_standard_df["value"]]
    agency_standard_df["states"] = [d.split(',') for d in agency_standard_df["states"]]
    agency_standard_df = agency_standard_df[["value","states"]]
    return agency_standard_df.to_dict(orient="records")

def create_choices_block(data_frame):
    """Create choices block for coverages having choices

    Args:
        data_frame (pd.Dataframe): coverage sheet

    Returns:
        list: list of choice objects
    """
    data_frame = data_frame[["name","value","priority","products","carrierChoiceCode",
        "carrierCode","integrationType","states","enabled"]]
    group_elem_choices = dict(
        (each_choice, choice_df)
            for each_choice, choice_df in data_frame.groupby(["priority","name","value"]))
    all_choices = []
    for each_choice in group_elem_choices:
        temp_df = group_elem_choices.get(each_choice)
        temp_df = temp_df[["enabled","products","carrierChoiceCode","carrierCode","integrationType",
            "states"]]
        temp_df["states"] = [d.split(",") for d in temp_df["states"]]
        temp_df["products"] = [d.split(",") for d in temp_df["products"]]
        temp_df["enabled"] = [d.lower() == "true" for d in temp_df["enabled"]]
        temp_dict = {
            "priority": int(each_choice[0]),
            "name": each_choice[1],
            "value": each_choice[-1],
            "carriers": temp_df.to_dict(orient="records")
        }
        all_choices.append(temp_dict)
    return all_choices

def create_carrier_block(row):
    """Create carrier block for elementName existing parentElementName for carrier level
    config for range object. This is for future purpose.

    Args:
        row (pd.series): each row of dataframe

    Returns:
        dictionary: per carrier dictionary
    """
    data = {
        "carrierCode" : row["carrierCode"],
        "integrationType": row["integrationType"],
        "states": (row["states"]).split(","),
        "range": {
            "min": str(row["range_min"]),
            "max": str(row["range_max"]),
            "gap": str(row["range_gap"]),
            "unit": row["range_unit"]
        }
    }
    return data

def create_range(data_frame):
    """outer layer range section. This is for current purpose.

    Args:
        data_frame (pd.Dataframe): dataframe

    Returns:
        dictionary: range dictionary
    """
    data_frame = data_frame[["range_min","range_max","range_gap","range_unit"]]
    return {
        "min" : str(max(int(x) for x in set(data_frame["range_min"]))),
        "max" : str(min(int(x) for x in set(data_frame["range_max"]))),
        "gap" : str(max(int(x) for x in set(data_frame["range_gap"]))),
        "unit" : data_frame["range_unit"].value_counts().idxmax()
    }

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
        product_items = set(each_dataframe["products"])
        product_items = ",".join(product_items)
        product_items = list(set(product_items.split(",")))
        agency_standard = create_agency_standard(
            agency_standard_df,
            each_dataframe["elementName"].iloc[0],
            product_items
            )
        products = ",".join(set(each_dataframe["products"]))
        products = sorted(set(products.split(",")))
        temp_dict = {
            "_id": each_dataframe["elementName"].iloc[0],
            "questionId": each_dataframe["questionId"].iloc[0],
            "acordPath": each_dataframe["acordPath"].iloc[0],
            "elementName": each_dataframe["elementName"].iloc[0],
            "label": each_dataframe["label"].iloc[0],
            "products": products,
            "calculation": (each_dataframe["calculation"].iloc[0]).lower() == "true",
            "vehicleSpecific": (each_dataframe["vehicleSpecific"].iloc[0]).lower() == "true",
        }
        if agency_standard is not None:
            temp_dict["agencyStandards"] = agency_standard
        if len(set(each_dataframe["priority"])) > 1:
            temp_dict["choices"] = create_choices_block(each_dataframe)
            dictionary_list.append(temp_dict)
        elif not each_dataframe[each_dataframe["parentElementName"].notna() & (each_dataframe["parentElementName"] != "")].empty:
            temp_dict["range"] = create_range(each_dataframe)
            temp_dict["parentElementName"] = each_dataframe["parentElementName"].iloc[0]
            dictionary_list.append(temp_dict)
    return dictionary_list

def deploy_coverage(coverage_filename, ags_filename, ezlynx_carriers):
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
        coverages_df = pd.read_csv(cov_csv_file_path, dtype=str,keep_default_na=False)
        coverages_df = process_ezlynx_config(coverages_df, ezlynx_carriers)
        agency_standard_df = pd.read_csv(ags_csv_file_path, dtype=str,keep_default_na=False)
        coverages_df['priority'] = [int(d) for d in coverages_df['priority']]
        coverages_df['states'] = coverages_df.apply(handle_states, axis=1)
        coverages_df.drop(columns=['excluded_states','Remarks','Additional Remarks'], inplace=True)
        group_elem = dict((elem, elem_df) for elem, elem_df in coverages_df.groupby('elementName'))
        dataframe_collections = [group_elem.get(each_elem) for each_elem in group_elem]
        list_schema = process_environment(agency_standard_df, dataframe_collections)
    except pl.SGException as execption:
        raise pl.SGException(scope="deploy_coverage") from execption
    else:
        pl.logger.info('Coverage Configuration Created')
        return list_schema
