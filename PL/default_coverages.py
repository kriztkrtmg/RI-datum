#Importing Modules
import os
import sys
import pandas as pd
import pl_schema_generator as pl


def create_default_coverages(data_frame):
    """create defaultCoverage block

    Args:
        data_frame (pd.Dataframe): dataframe with needed columns

    Returns:
        list: list of dictionaries containing defaultValue config
    """
    data_frame = data_frame[
        ["productCode","integrationType","carrierCode","states","defaultValue"]]
    data_frame["productCode"] = [d.split(",") for d in data_frame["productCode"]]
    data_frame["states"] = [d.split(",") for d in data_frame["states"]]
    data_dict = data_frame.to_dict(orient="records")
    for each_data in data_dict:
        if each_data.get("integrationType") != "DIRECT":
            each_data.pop("carrierCode", None)
    return data_dict


def create_schema(dataframe_collections):
    """create each document

    Args:
        dataframe_collections (pd.Dataframe): dataframe

    Returns:
        list: list of documents
    """
    dictionary_list = []
    for each_dataframe in dataframe_collections:
        default_coverages = create_default_coverages(each_dataframe)
        temp_dict = {
            "_id": each_dataframe["elementName"].iloc[0],
            "elementName": each_dataframe["elementName"].iloc[0],
            "label": each_dataframe["label"].iloc[0],
            "insuranceLine": each_dataframe["insuranceLine"].iloc[0],
            "defaultCoverages": default_coverages
        }
        dictionary_list.append(temp_dict)
    return dictionary_list

def deploy_default_coverages(coverage_filename):
    """create documents for default coverage

    Args:
        coverage_filename (string): defaultCoverages

    Raises:
        pl.SGException: custom exception

    Returns:
        list: list of dictionaries(documents)
    """
    try:
        csv_file_path = os.path.join(pl.csv_path, coverage_filename + '.csv')
        default_coverages_df = pd.read_csv(csv_file_path, dtype=str)
        dataframe_collections = [df for _, df in default_coverages_df.groupby("elementName")]
        list_schema = create_schema(dataframe_collections)
    except pl.SGException:
        raise pl.SGException(scope=sys._getframe().f_code.co_name)
    else:
        pl.logger.info('Coverage Configuration Created')
        return list_schema
