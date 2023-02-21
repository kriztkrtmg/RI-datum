"""Importing modules"""
import os
import json
import argparse
import subprocess
from pymongo import MongoClient
import pymongo.errors as pyE
from src.md_carrier_information import CarrierInformationGenerator
from src.md_ezlynx_templates import EzlynxTemplatesGenerator
from src.md_line_of_business import LineOfBusinessGenerator
from util.config import SGException, logger

parser = argparse.ArgumentParser(
    description="Configuration Deploy", usage='%(prog)s [options]')
parser.add_argument('--environment', '-env', default="dev", choices=["dev", "qa", "uat"],
                    help='This is the name of environment you want to \
	                deploy configurations (default: %(default)s)S')
parser.add_argument('--carrierInformation', '-ci',
        help='flag indicating md_carrierInformation needs to be deployed', action='store_true')
parser.add_argument('--ezlynxTemplates', '-et',
        help='flag indicating md_ezlynx_templates needs to be deployed', action='store_true')
parser.add_argument('--lineOfBusiness', '-lob',
        help='flag indicating md_line_of_business needs to be deployed', action='store_true')
argument = parser.parse_args()

# ENV_CONNECTION = "mongodb://dataServAcc:NU,,XwLHZG2.gvK'@localhost:27017"
# ENV_CONNECTION = "mongodb://localhost:27017/"
ENV_CONNECTION = "mongodb://rgdadmin:07frSJ47F6WOn8UV@192.168.23.129:27017/"

collection_to_update = {
    "md_carrierInformation": argument.carrierInformation,
    "md_ezlynx_templates": argument.ezlynxTemplates,
    "md_line_of_business": argument.lineOfBusiness
}

class_config = {
    "md_carrierInformation": CarrierInformationGenerator(),
    "md_ezlynx_templates": EzlynxTemplatesGenerator(),
    "md_line_of_business": LineOfBusinessGenerator()
}

target_database = {
    "md_line_of_business": argument.environment + "testDB",
    "md_ezlynx_templates": argument.environment + "testDB",
    "md_carrierInformation": argument.environment + "testDB"
}

collection_check_list = [k for k, val in collection_to_update.items() if val]

def check_mongo(connection, max_server_sel_delay):
    """Check for mongo connection

    Args:
        connection (string): connection string
        max_server_sel_delay (int): server selection delay time
    """
    try:
        data_base = MongoClient(
            connection, serverSelectionTimeoutMS=max_server_sel_delay)
        data_base.server_info()
    except (pyE.ServerSelectionTimeoutError, pyE.OperationFailure, pyE.ConnectionFailure) as exep:
        logger.exception(f'PyMongo cannot connect to any server: {exep._message}')
        exit(0)
    except Exception as exep:
        logger.exception(f'PyMongo cannot connect to any server: {exep}')
        exit(0)
    else:
        logger.info('Mongo Server Status: Ready to acccept Deployment')

def deploy_config(target_collection, document_list, data_base):
    """deploy created documents in md_carrierInformation collection

    Args:
        collection_name (string): md_carrierInformation
        container (list): list of documents
        data_base (string): devPhoenixDB

    Raises:
        SGException: Exceptions if any
    """
    try:
        logger.info(
            f"Pushing changes to {argument.environment} Environment for {target_collection}")
        script_path = os.path.dirname(os.path.realpath(__file__))
        json_file_path = os.path.join(script_path, 'src', target_collection + '.json')
        with open(json_file_path, 'w', encoding='utf8') as temp_json:
            json.dump(document_list, temp_json, indent=2)
        process_mongo = subprocess.run(['mongoimport', f'--uri={ENV_CONNECTION}',
                            '--authenticationDatabase=admin',
                            f'--db={data_base}', f'--collection={target_collection}',
                            '--type=json', '--mode=upsert',
                            f'--file={json_file_path}', '--jsonArray'],
                            capture_output=True, text=True, check=False)
        # process_mongo = subprocess.run(['mongoimport', f'--uri={ENV_CONNECTION}',
        #                     f'--db={data_base}', f'--collection={target_collection}',
        #                     '--type=json', '--mode=upsert',
        #                     f'--file={json_file_path}', '--jsonArray'],
        #                     capture_output=True, text=True, check=False)
        if process_mongo.stdout:
            logger.info(process_mongo.stdout)
        if process_mongo.stderr:
            logger.info(process_mongo.stderr)
    except SGException as exc:
        raise SGException(message=f"Error when performing mongo import operation for {target_collection}.",
                            scope="DeployConfigurations") from exc
    finally:
        os.remove(json_file_path)

if __name__ == '__main__':
    check_mongo(connection=ENV_CONNECTION, max_server_sel_delay=1000)
    try:
        for collection_name in collection_check_list:
            class_name = class_config.get(collection_name)
            container = class_name.create_config()
            _db = target_database.get(collection_name)
            deploy_config(collection_name, container, _db)
    except SGException as E:
        logger.exception(f'Error={E}')
    else:
        logger.info('Deployment is completed')
