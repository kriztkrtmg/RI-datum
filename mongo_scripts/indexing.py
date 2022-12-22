import pymongo
import logging
import sys
from collections import defaultdict

collectionMapping = {
        "create": {
            "devPhoenixDB": {
                    "md_questions": ["questionNature", "headerId", "parentQuestionId", "carriers.bindable", "carriers.carrierCode", "carriers.products", "carriers.products.productCode", "parentQuestionIds", "display", "questionNature", "insuranceLine", "status", "propagationCondition", "dependentQuestionIds", "acordPath"], 
                    "md_choices": ["questionId", "elementName", "carriers.carrierCode", "carriers.products.productCode"], 
                    "md_choice_api_configurations": ["questionIds", "identifier"], 
                    "md_carrierInformation": ["carrierCode", "productType", "stateConfig.state"], 
                    "md_choice_conditions": ["carriers.carrierCode", "carriers.products.productCode", "elementName", "questionId"], 
                    "md_default_coverages": ["elementName", "insuranceLine", "defaultCoverages.products", "defaultCoverages.states", "defaultCoverages.carrierCode"], 
                    "md_lookup_api_configurations": ["headerId", "identifier", "questionId"], 
                    "md_pl_coverage": ["elementName", "products", "choices.carriers.carrierCode", "choices.carriers.integrationType", "choices.carriers.products", "choices.carriers.states"],
                    # "md_product_coverage": ["coverageName", "choices.carriers.carrierId", "choices.carriers.products", "choices.carriers.states"],
                    "md_line_of_business": ["code", "broadLineBusinessCode", "carrierCode"]
                },
            "qaPhoenixDB": {
                    "md_questions": ["questionNature", "headerId", "parentQuestionId", "carriers.bindable", "carriers.carrierCode", "carriers.products", "carriers.products.productCode", "parentQuestionIds", "display", "questionNature", "insuranceLine", "status", "propagationCondition", "dependentQuestionIds", "acordPath"], 
                    "md_choices": ["questionId", "elementName", "carriers.carrierCode", "carriers.products.productCode"], 
                    "md_choice_api_configurations": ["questionIds", "identifier"], 
                    "md_carrierInformation": ["carrierCode", "productType", "stateConfig.state"], 
                    "md_choice_conditions": ["carriers.carrierCode", "carriers.products.productCode", "elementName", "questionId"], 
                    "md_default_coverages": ["elementName", "insuranceLine", "defaultCoverages.products", "defaultCoverages.states", "defaultCoverages.carrierCode"], 
                    "md_lookup_api_configurations": ["headerId", "identifier", "questionId"], 
                    "md_pl_coverage": ["elementName", "products", "choices.carriers.carrierCode", "choices.carriers.integrationType", "choices.carriers.products", "choices.carriers.states"],
                    # "md_product_coverage": ["coverageName", "choices.carriers.carrierId", "choices.carriers.products", "choices.carriers.states"],
                    "md_line_of_business": ["code", "broadLineBusinessCode", "carrierCode"]
                },
            "uatPhoenixDB": {
                    "md_questions": ["questionNature", "headerId", "parentQuestionId", "carriers.bindable", "carriers.carrierCode", "carriers.products", "carriers.products.productCode", "parentQuestionIds", "display", "questionNature", "insuranceLine", "status", "propagationCondition", "dependentQuestionIds", "acordPath"], 
                    "md_choices": ["questionId", "elementName", "carriers.carrierCode", "carriers.products.productCode"], 
                    "md_choice_api_configurations": ["questionIds", "identifier"], 
                    "md_carrierInformation": ["carrierCode", "productType", "stateConfig.state"], 
                    "md_choice_conditions": ["carriers.carrierCode", "carriers.products.productCode", "elementName", "questionId"], 
                    "md_default_coverages": ["elementName", "insuranceLine", "defaultCoverages.products", "defaultCoverages.states", "defaultCoverages.carrierCode"], 
                    "md_lookup_api_configurations": ["headerId", "identifier", "questionId"], 
                    "md_pl_coverage": ["elementName", "products", "choices.carriers.carrierCode", "choices.carriers.integrationType", "choices.carriers.products", "choices.carriers.states"],
                    # "md_product_coverage": ["coverageName", "choices.carriers.carrierId", "choices.carriers.products", "choices.carriers.states"],
                    "md_line_of_business": ["code", "broadLineBusinessCode", "carrierCode"]
                }
        },
        "drop": {}
    }

dbList = ["devPhoenixDB", "qaPhoenixDB", "uatPhoenixDB"]



class DataMigration:
    def __init__(self, mongoUri: str):
        # Establish connection
        self.dbClient = pymongo.MongoClient(mongoUri)
        self.dbList = dbList
        self.collectionMapping = collectionMapping
        logging.basicConfig(
            stream=sys.stdout, format='%(name)s - %(levelname)s - %(message)s', level=logging.DEBUG)
        self.logger = logging.getLogger("MigrationLogger")
        self.creationMapping = self.collectionMapping["create"]
        self.dropMapping = self.collectionMapping["drop"]
        self.indexesCreated = defaultdict(list)

    def updateIndexes(self):
        for dbName in self.dbList:
            self.logger.info(f"Updating indexes for DB:{dbName}")
            db = self.dbClient[dbName]
            createDbMapping = self.creationMapping.get(dbName, {})
            dropDbMapping = self.dropMapping.get(dbName, {})

            for cname, indexList in createDbMapping.items():
                cursor = db.get_collection(cname)
                self.logger.info(f"Creating indexes for {cname} :{indexList}")
                self.createIndex(cursor, indexList)

            for cname, indexList in dropDbMapping.items():
                cursor = db.get_collection(cname)
                self.logger.info(f"Droping indexes for {cname} :{indexList}")
                self.dropIndex(indexList)

            self.verifyCreatedIndex(db, createDbMapping)
            self.indexesCreated = defaultdict(list)

    def dropIndex(self, cursor, indexList: list):
        for index in indexList:
            indexDropped = cursor.drop_index(index)
            self.logger(f"Dropped index:{index} successfully")

    def createIndex(self, cursor, indexList: list):
        for index in indexList:
            try:
                indexCreated = cursor.create_index(index)
            except pymongo.errors.OperationFailure as e:
                self.logger.warning(e)
                continue
            else:
                self.indexesCreated[cursor.name].append(indexCreated)
            self.logger.info(
                f"Created index:{indexCreated} for {index} successfully")

    def verifyCreatedIndex(self, db, dbCreateMapping: dict):
        for cname in dbCreateMapping.keys():
            cursor = db.get_collection(cname)
            createdIndex = self.indexesCreated[cname]
            if all(indexName in cursor.index_information() for indexName in createdIndex):
                self.logger.info(
                    f"All indexes created and verified for {cname}")
            else:
                self.logger.warning(
                    f"!!!!Index verification failed for {cname}. Only {createdIndex} were created.")


if __name__ == "__main__":
    # dbList = ["sageDB","sageCommunicationDB"]
    # mongoPass = urllib.parse.quote("NpHb!Y:h+yxE5;b~")
    # mongoUri = "mongodb://localhost:27017" # local env
    # mongoUri = f"mongodb://sageProdAdmin:{mongoPass}@172.16.10.40:27017/?authSource=sageDB&readPreference=primary&ssl=false" # feature env
    # dev env
    mongoUri = "mongodb://rgdadmin:07frSJ47F6WOn8UV@192.168.23.129"
    # mongoUri = "mongodb+srv://sageProdAdmin:NpHb%21Y%3Ah%2ByxE5%3Bb~@dev-4-2.muwda.mongodb.net" #NEW DEV
    # mongoUri = f"mongodb://sageProdAdmin:{mongoPass}@172.16.10.243:27017/?authSource=sageDB&readPreference=primary&ssl=false"
    # mongoUri = f"mongodb://sageProdAdmin:{mongoPass}@192.168.10.161:27017/?authSource=sageDB&readPreference=primary&ssl=false" # qa env
    # mongoUri = f"mongodb://sageProdAdmin:{mongoPass}@192.168.26.26:27017/?authSource=sageDB&readPreference=primary&ssl=false" # uat env
    # mongoUri = f"mongodb://sageProdAdmin:{mongoPass}@192.168.10.161:27017/?authSource=sageDB&readPreference=primary&ssl=false" # prod env

    # Mapping for agentId migration
    migrator = DataMigration(mongoUri)
    migrator.updateIndexes()
    # import pdb; pdb.set_trace()
