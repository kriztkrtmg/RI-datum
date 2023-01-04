#!/usr/bin python
# -*-coding:utf-8 -*-
'''
@File    :   environment_migartion.py
@Time    :   2023/01/03 09:47:04
@Author  :   Kushal Gajurel
@Version :   1.0
@Contact :   kushal.gajurel@renegadeinsurance.com
@Desc    :   This module is used to migrate data dev environment to higher environment
'''
# Standard library imports
import argparse
import json
import logging
import os
import subprocess
import sys

# Third party library imports
# No imports

# Local application imports
# No imports

#############################################
### Argument Parser Configuration Section ###
#############################################

parser = argparse.ArgumentParser(
    description="Data migration to Higher environ",
    usage='%(prog)s [options]'
)
parser.add_argument(
    '--destination',
    '-d',
    default="qa",
    choices=["qa", "uat", "prod"],
    help='Destination environment to be migrated: "qa", "uat", "prod" (default: %(default)s)S')

parser.add_argument(
    '--collections',
    '-c',
    nargs='+',
    help='Space separated list of collections to migrate')

parser.add_argument(
    '--query',
    '-q',
    help='valid json query string for querying the data to migrate'
)

args = parser.parse_args()

#############################################
### Argument Parser Configuration Section ###
#############################################

carrier_configs = {
    # 'ASSURANCE': ['AUTO'],
    # 'BRWE': ['AUTO'],
    # 'NATIONWIDE': ['AUTO', 'HOME'],
    # 'SAFECO': ['AUTO', 'HOME'],
    # 'TRAVELERS': ['AUTO', 'HOME'],
    # 'DAIRYLAND': ['AUTO'],
    # 'ENCOMPASS': ['AUTO', 'HOME'],
    # 'STILLWATER': ['AUTO'],
    # 'FOREMOST': ['AUTO'],
    # 'KEMPER': ['AUTO'],
    # 'ELEPHANT': ['AUTO'],
    # 'UNPR2': ['HOME'],
    # 'HERITAGE': ['HOME'],
    # 'PROGRESSIVE': ['HOME'],
    # 'STILLWATER': ['HOME'],
    # 'GAINSCO': ['AUTO'],
    'CLEARCOVER': ['AUTO'],
    'ENCOMPASS': ['AUTO'],
    'KEMPER': ['AUTO'],
    'SAFECO': ['AUTO'],
    'AMWINS': ['AUTO'],
    'DAIRYLAND': ['AUTO'],
    'NATIONALGENERAL': ['AUTO']
}

direct_carriers = {
    'AMTRUST': ['WC'],
    'ATBAY': ['CYBER'],
    'CLEARCOVER': ['AUTO'],
    'CNINCO': ['WC', 'BOP'],
    'COALITION': ['CYBER'],
    'COTERIE': ['GL', 'PL', 'BOP'],
    'COWBELL': ['CYBER'],
    'EMPLOYERS': ['WC'],
    'HIPPO': ['HOME'],
    'LMIC': ['WC', 'GL', 'BOP'],
    'MARKEL': ['WC', 'BOP'],
    'THIMBLE': ['GL']
}

migrate_collection_config = {
    'md_choice_api_configurations': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    # 'md_acord_configurations': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    # 'md_acord_mapping': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    # 'md_appetite_guides': {"env_status": (True, True, True), "db": ["ambrosiaDB"]},
    'md_carrierInformation': {"env_status": (True, True, False), "db": ['PhoenixDB', 'RatingDB']},
    # 'md_carriers': {"env_status": (True, True, True), "db": ["ambrosiaDB"]},
    'md_choice_conditions': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    'md_choices': {"env_status": (True, True, True), "db": ['PhoenixDB', 'RatingDB']},
    'md_default_coverages': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    'md_ezlynx_templates': {"env_status": (True, True, False), "db": ["RatingDB"]},
    'md_headers': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    # 'md_industry_filter_applicable_carriers': {"env_status": (True, True, True), "db": ["ambrosiaDB"]},
    'md_industry_occupation_mapping': {"env_status": (True, True, True), "db": ["RatingDB"]},
    # 'md_ineligibility_conditions': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    'md_line_of_business': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    # 'md_ncci_drilldowns': {"env_status": (True, True, True), "db": ["ambrosiaDB"]},
    # 'md_payroll_guides': {"env_status": (True, True, True), "db": ["ambrosiaDB"]},
    'md_pl_coverage': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    # 'md_product_coverages': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    # 'md_products': {"env_status": (True, True, True), "db": ["ambrosiaDB"]},
    'md_questions': {"env_status": (True, True, True), "db": ["PhoenixDB"]},
    'Rating_authorization_config': {"env_status": (True, True, False), "db": ["RatingDB"]},
    'Rating_fetch_quotes_config': {"env_status": (True, True, False), "db": ["RatingDB"]},
    'Rating_post_processing_config': {"env_status": (True, True, False), "db": ["RatingDB"]},
    'Rating_pre_processing_config': {"env_status": (True, True, False), "db": ["RatingDB"]},
    'Rating_template': {"env_status": (True, True, True), "db": ["RatingDB"]},
}

TRUE = True
FALSE = False

class Migrate():
    """
        This class contains components required to migrate mongo db from an environment\
        to higher environment
    """

    __slots__ = "destination_environment", "source_environment", "collections", "query", "logger"
    # __connection_uri = "mongodb://dataServAcc:NU,,XwLHZG2.gvK'@localhost:27017"
    # __connection_uri = r"mongodb://dataServAcc:NU,,XwLHZG2.gvK'@192.168.23.129:27017"
    __connection_uri = r"mongodb://rgdadmin:07frSJ47F6WOn8UV@192.168.23.129:27017"
    script_path = os.path.dirname(os.path.realpath(__file__))

    def __init__(self, destination_environment: str, collections: list, query: str) -> None:
        self.destination_environment = destination_environment
        self.collections = collections
        self.query = query
        self.source_environment = 'dev' if destination_environment == 'qa' else 'qa' if \
            destination_environment == 'uat' else 'uat'
        logging.basicConfig(
            stream=sys.stdout,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%d-%b-%y %H:%M:%S',
            level=logging.INFO)
        self.logger = logging.getLogger("Migration Logger")


    def get_collections_to_migrate(self) -> dict:
        """
            This method is used to get only the collections that needs to be migrated for\
            the give destination environment

        Returns:
            dict: A dictionary containing collections to migrate and its db location
        """
        index = 0 if self.destination_environment == 'qa' else 1 if \
            self.destination_environment == 'uat' else 2
        # dict comprehension to extract required collection to db mapping eligently
        collection_db_mapping = {
            key: value.get('db')
            for key, value in migrate_collection_config.items()
            if value.get('env_status')[index]}
        return collection_db_mapping

    def get_collection_db_mapping(self, collections) -> dict:
        """
            This method is used to get only collection and its db mappig for a given environment\
            from migrate_collection_config

        Args:
            collections (list): list of collections obatined from arguments

        Returns:
            dict: A dictionary containing collections to migrate and its db location
        """
        collection_db_mapping = {
            collection: migrate_collection_config.get(collection).get('db')
            for collection in collections}
        return collection_db_mapping

    def validate_mongo_query(self, query):
        """_summary_

        Args:
            query (str): mongo query that needs to be validated

        Returns:
            bool: status showing if the provided mongo query is valid or not
        """
        try:
            _ = json.loads(query)
        except json.decoder.JSONDecodeError as error:
            self.logger.exception(f"The query: {self.query} is not a valid json, error: {error}")
            SystemExit(0)

    def mongo_export(self, source_database, collection_name, json_file):
        """
            method using mongoexport command to export documents form source databse

        Args:
            source_database (str): source database to read data to migrate
            collection_name (str): name of the collection that is to be migrated
            json_file (str): the path of temporary json file to be created
        """
        result = subprocess.run(['mongoexport', f'--uri="{self.__connection_uri}"',
                                '--authenticationDatabase=admin', f'--db={source_database}',
                                f'--collection={collection_name}', '--type=json',
                                f'--out={json_file}', '--jsonArray'], capture_output=TRUE,
                                check=FALSE, text=TRUE)
        if result.stderr:
            self.logger.info(result.stderr.replace('\n', '  '))
        if result.stdout:
            self.logger.info(result.stdout.replace('\n', '  '))

    def mongo_export_with_query(self, source_database, collection_name, json_file):
        """
            method using mongoexport command to export documents form source databse based on a query

        Args:
            source_database (str): source database to read data to migrate
            collection_name (str): name of the collection that is to be migrated
            json_file (str): the path of temporary json file to be created
        """
        self.validate_mongo_query(self.query)
        result = subprocess.run(['mongoexport', f'--uri="{self.__connection_uri}"',
                                '--authenticationDatabase=admin', f'--db={source_database}',
                                f'--collection={collection_name}', '--type=json',
                                f'--out={json_file}', '--jsonArray', f'--query={self.query}'], capture_output=TRUE,
                                check=FALSE, text=TRUE)
        if result.stderr:
            self.logger.info(result.stderr.replace('\n', '  '))
        if result.stdout:
            self.logger.info(result.stdout.replace('\n', '  '))

    def mongo_import(self, destination_database, collection_name, json_file):
        """
            method using mongoimport command to import documents to destination databse

        Args:
            destination_database (str): destination database to read data to migrate
            collection_name (str): name of the collection that is to be migrated
            json_file (str): the path of temporary json file to be read
        """
        result = subprocess.run(['mongoimport', f'--uri="{self.__connection_uri}"',
                                '--authenticationDatabase=admin',f'--db={destination_database}',
                                f'--collection={collection_name}', '--type=json', '--mode=upsert',
                                f'--file={json_file}', '--jsonArray'], capture_output=TRUE,
                                check=FALSE, text=TRUE)
        if result.stderr:
            self.logger.info(result.stderr.replace('\n', '  '))
        if result.stdout:
            self.logger.info(result.stdout.replace('\n', '  '))

    def migrate_collection(self, collections, query_flag=FALSE):
        """
            method responsible for migrating the data

        Args:
            collections (dict): dictionary contaning collections and their respective dbs
        """
        for collection, dbs in collections.items():
            json_file_path = os.path.join(
                self.script_path, collection+'.json')
            for db_name in dbs:
                source_db = self.source_environment + db_name
                print(source_db)
                # destination_db = self.destination_environment + db_name
                destination_db = self.destination_environment + 'MigrationDB'
                try:
                    if not query_flag:
                        self.logger.info(
                            f"Reading data from db: {source_db} for collection: {collection}")
                        self.mongo_export(source_db, collection, json_file_path)
                        self.logger.info(
                            f"Migrating data to db: {destination_db} for collection: {collection}")
                        self.mongo_import(destination_db, collection, json_file_path)
                    else:
                        self.logger.info(
                            f"Reading data from db: {source_db} for collection: {collection} with query:{self.query}")
                        self.mongo_export_with_query(source_db, collection, json_file_path)
                        self.logger.info(
                            f"Migrating data to db: {destination_db} for collection: {collection} with query:\
                                {self.query}")
                        self.mongo_import(destination_db, collection, json_file_path)
                except Exception as error:
                    self.logger.exception(f'Errro when migration, collection: {collection}, Error: {error}')
                finally:
                    os.remove(json_file_path)


if __name__ == "__main__":
    destination, collection_list, query_string = args.destination, args.collections, args.query
    if not collection_list is None and  not set(collection_list).issubset(set(migrate_collection_config.keys())):
        raise Exception('no such collections to migrate')
    migrate = Migrate(destination, collection_list, query_string)
    if not collection_list and not query_string:
        collection_to_migrate = migrate.get_collections_to_migrate()
        migrate.migrate_collection(collection_to_migrate, FALSE)
    elif collection_list and not query_string:
        collection_to_migrate = migrate.get_collection_db_mapping(collection_list)
        migrate.migrate_collection(collection_to_migrate, FALSE)
    elif collection_list and len(collection_list) == 1 and query_string:
        single_collection = collection_list[0]
        collection_to_migrate = {single_collection: migrate_collection_config.get(single_collection).get('db')}
        migrate.migrate_collection(collection_to_migrate, TRUE)
