"""Importing modules"""
import os
import argparse
from pymongo import MongoClient
import pymongo.errors as pyE
from src.md_carrier_information import CarrierInformationGenerator
from src.md_ezlynx_templates import EzlynxTemplatesGenerator
from src.md_line_of_business import LineOfBusinessGenerator
from util.config import SGException, logger
from util.config_crud import CRUD
# from util.cache_refresh import process_cache_refresh
from dotenv import load_dotenv

load_dotenv()

parser = argparse.ArgumentParser(
    description="Configuration Deploy", usage='%(prog)s [options]')
parser.add_argument('--environment', '-env', default="dev", choices=["dev", "qa", "uat", "prod"],
                    help='This is the name of environment you want to \
	                deploy configurations (default: %(default)s)S')
parser.add_argument('--carrierInformation', '-ci',
        help='flag indicating md_carrierInformation needs to be deployed', action='store_true')
parser.add_argument('--ezlynxTemplates', '-et',
        help='flag indicating md_ezlynx_templates needs to be deployed', action='store_true')
parser.add_argument('--lineOfBusiness', '-lob',
        help='flag indicating md_line_of_business needs to be deployed', action='store_true')
argument = parser.parse_args()

if argument.environment == "prod":
    ENV_CONNECTION = os.getenv('PROD_MONGO')
else:
    ENV_CONNECTION = os.getenv('LOCAL_MONGO')

collection_to_update = {
    "md_carrierInformation": argument.carrierInformation,
    "md_ezlynx_templates": argument.ezlynxTemplates,
    "md_line_of_business": argument.lineOfBusiness
}

class_config = {
    "md_carrierInformation": CarrierInformationGenerator(argument.environment),
    "md_ezlynx_templates": EzlynxTemplatesGenerator(),
    "md_line_of_business": LineOfBusinessGenerator(argument.environment)
}

target_database = {
    "md_ezlynx_templates": argument.environment + "RatingDB",
    "md_carrierInformation": argument.environment + "RatingDB"
}

if argument.environment == "prod":
    target_database["md_line_of_business"] = "phoenixDB"
else:
    target_database["md_line_of_business"] = argument.environment + "PhoenixDB"

collection_check_list = [k for k, val in collection_to_update.items() if val]

if not collection_check_list:
    parser.error('You need to provide atleast one of the collections to deploy')

def check_mongo(connection, max_server_sel_delay):
    """Check for mongo connection

    Args:
        connection (string): connection string
        max_server_sel_delay (int): server selection delay time
    """
    try:
        connection = MongoClient(
            connection, serverSelectionTimeoutMS=max_server_sel_delay)
        connection.server_info()
    except (pyE.ServerSelectionTimeoutError, pyE.OperationFailure, pyE.ConnectionFailure) as exep:
        logger.exception(f'PyMongo cannot connect to any server: {exep._message}')
        exit(0)
    except Exception as exep:
        logger.exception(f'PyMongo cannot connect to any server: {exep}')
        exit(0)
    else:
        logger.info('Mongo Server Status: Ready to acccept Deployment')
        return connection

def deploy_config(connection, data_base, collection, document_list):
    """deploy created documents in md_carrierInformation collection

    Args:
        connection (pymongo.mongo_client.MongoClient): mongo connection
        collection (string): database collection name
        container (list): list of documents
        data_base (string): devPhoenixDB

    Raises:
        SGException: Exceptions if any
    """
    update_count = insert_ids = deleted_ids = None
    try:
        logger.info(
            f"Pushing changes to {argument.environment} Environment for {collection}")
        data_base = connection[data_base]
        collection = data_base[collection]
        _crud = CRUD(collection)
        deleted_ids = insert_ids = []
        to_delete, to_insert = _crud.get_diff_in_ids(document_list)
        update_count =  _crud.update_document(document_list)
        if len(to_insert) > 0:
            insert_ids = _crud.insert_document(document_list, to_insert)
        if len(to_delete) > 0:
            deleted_ids = _crud.delete_document(to_delete)
    except SGException as exc:
        raise SGException(message=f"Error during CRUD operation for {collection}.",
                            scope="DeployConfigurations") from exc
    else:
        logger.info(f"{update_count} documents UPDATED")
        logger.info(f"{len(to_insert)} documents INSERTED, Inserted Documents: {insert_ids}")
        logger.info(f"{len(to_delete)} documents DELETED, Deleted Documents: {deleted_ids}")

if __name__ == '__main__':
    CONNECTION = check_mongo(connection=ENV_CONNECTION, max_server_sel_delay=1000)
    try:
        for collection_name in collection_check_list:
            class_name = class_config.get(collection_name)
            container = class_name.create_config()
            _db = target_database.get(collection_name)
            deploy_config(CONNECTION, _db, collection_name, container)
    except SGException as E:
        logger.exception(f'Error={E}')
    else:
        logger.info('Deployment is completed')
        logger.info('Proceeding to refresh rating cache.')
        # process_cache_refresh(argument.environment)
