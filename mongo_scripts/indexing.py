"""
    This module contains the code for indexing mongo db collections renegade insurance uses
"""
# Standard library imports
from collections import defaultdict
import logging
import sys

# Third party library imports
import pymongo

# Local application imports
# No imports

CARRIER_CODE = 'carriers.carrierCode'
PRODUCT_CODE = 'carriers.products.productCode'

collection_mapping = {
        "create": {
            "devPhoenixDB": {
                    "md_questions": ["questionNature", "headerId", "carriers.fullQuote", "status",
                                    CARRIER_CODE, "carriers.products", PRODUCT_CODE, "defaults.stateDefaults.value",
                                    "defaults.stateDefaults.states", "parentQuestionIds", "display",
                                    "questionNature", "insuranceLine","propagationCondition",
                                    "dependentQuestionIds", "acordPath"],
                    "md_choices": ["questionId", "elementName", CARRIER_CODE,
                                PRODUCT_CODE],
                    "md_choice_api_configurations": ["questionIds", "identifier"],
                    "md_carrierInformation": ["carrierCode", "productType", "stateConfig.state"],
                    "md_choice_conditions": [CARRIER_CODE, PRODUCT_CODE, "elementName",
                                            "questionId"],
                    "md_default_coverages": ["elementName", "insuranceLine", "defaultCoverages.products",
                                            "defaultCoverages.states", "defaultCoverages.carrierCode"],
                    "md_lookup_api_configurations": ["headerId", "identifier", "questionId"],
                    "md_pl_coverage": ["elementName", "products", "choices.carriers.carrierCode",
                                    "choices.carriers.integrationType", "choices.carriers.products",
                                    "choices.carriers.states"],
                    "md_product_coverage": ["coverageName", "choices.carriers.carrierId", "choices.carriers.products",
                                            "choices.carriers.states"],
                    "md_line_of_business": ["code", "broadLineBusinessCode", "carrierCode"]
                }
        },
        "drop": {}
    }

db_list = ["devPhoenixDB"]



class DataMigration:
    """
        This class contains the components used for adding, updating and dropping indexes from mongo db collections
    """
    def __init__(self, mongo_uri: str):
        # Establish connection
        self.db_client = pymongo.MongoClient(mongo_uri)
        self.db_list = db_list
        self.collection_mapping = collection_mapping
        logging.basicConfig(
            stream=sys.stdout, format='%(name)s - %(levelname)s - %(message)s', level=logging.DEBUG)
        self.logger = logging.getLogger("MigrationLogger")
        self.creation_mapping = self.collection_mapping["create"]
        self.drop_mapping = self.collection_mapping["drop"]
        self.indexes_created = defaultdict(list)

    def update_indexes(self):
        """
            This method is used to udpate index
        """
        for db_name in self.db_list:
            self.logger.info(f"Updating indexes for DB:{db_name}")
            _db = self.db_client[db_name]
            create_db_mapping = self.creation_mapping.get(db_name, {})
            drop_db_mapping = self.drop_mapping.get(db_name, {})

            for cname, index_list in create_db_mapping.items():
                cursor = _db.get_collection(cname)
                self.logger.info(f"Creating indexes for {cname} :{index_list}")
                self.create_index(cursor, index_list)

            for cname, index_list in drop_db_mapping.items():
                self.logger.info(f"Droping indexes for {cname} :{index_list}")
                self.drop_index( None, index_list)

            self.verify_created_index(_db, create_db_mapping)
            self.indexes_created = defaultdict(list)

    def drop_index(self, cursor, index_list: list):
        """
            This method is used to drop the index

        Args:
            cursor (pymongo.cursor.Cursor): The cursor point to a collection
            index_list (list): list of index to be dropped
        """
        for index in index_list:
            _ = cursor.drop_index(index)
            self.logger(f"Dropped index:{index} successfully")

    def create_index(self, cursor, index_list: list):
        """_summary_

        Args:
            cursor (pymongo.cursor.Cursor): The cursor point to a collection
            index_list (list): list of index to be created
        """
        for index in index_list:
            try:
                index_created = cursor.create_index(index)
            except pymongo.errors.OperationFailure as error:
                self.logger.warning(error)
                continue
            else:
                self.indexes_created[cursor.name].append(index_created)
            self.logger.info(
                f"Created index:{index_created} for {index} successfully")

    def verify_created_index(self, _db, db_create_mapping: dict):
        """
            This method is used to verify the created index

        Args:
            _db (pymongo.database.Database): database where the indexing is to be verified
            db_create_mapping (dict): index mapping
        """
        for cname in db_create_mapping.keys():
            cursor = _db.get_collection(cname)
            created_index = self.indexes_created[cname]
            if all(indexName in cursor.index_information() for indexName in created_index):
                self.logger.info(
                    f"All indexes created and verified for {cname}")
            else:
                self.logger.warning(
                    f"!!!!Index verification failed for {cname}. Only {created_index} were created.")


if __name__ == "__main__":
    # db_list = ["sageDB","sageCommunicationDB"]
    # mongoPass = urllib.parse.quote("NpHb!Y:h+yxE5;b~")
    # mongo_uri = "mongodb://localhost:27017" # local env
    # feature env
    # mongo_uri =
    # f"mongodb://sageProdAdmin:{mongoPass}@172.16.10.40:27017/?authSource=sageDB&readPreference=primary&ssl=false"
    # dev env
    URI = "mongodb://rgdadmin:07frSJ47F6WOn8UV@192.168.23.129"

    #NEW DEV
    # mongo_uri = "mongodb+srv://sageProdAdmin:NpHb%21Y%3Ah%2ByxE5%3Bb~@dev-4-2.muwda.mongodb.net"
    # mongo_uri =
    # f"mongodb://sageProdAdmin:{mongoPass}@172.16.10.243:27017/?authSource=sageDB&readPreference=primary&ssl=false"
    # qa env
    # mongo_uri =
    # f"mongodb://sageProdAdmin:{mongoPass}@192.168.10.161:27017/?authSource=sageDB&readPreference=primary&ssl=false"
    # uat env
    # mongo_uri =
    # f"mongodb://sageProdAdmin:{mongoPass}@192.168.26.26:27017/?authSource=sageDB&readPreference=primary&ssl=false"
    # uat env
    # mongo_uri =
    # f"mongodb://sageProdAdmin:{mongoPass}@192.168.10.161:27017/?authSource=sageDB&readPreference=primary&ssl=false"
    # prod env

    # Mapping for agentId migration
    migrator = DataMigration(URI)
    migrator.update_indexes()
