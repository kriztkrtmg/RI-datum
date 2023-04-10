import pymongo
import json

class CRUD():
    """
    This class is used to perform CRUD operation on data base and is used by our ETL
    """
    
    def __init__(self, collection):
        """This is the initializing method of class CRUD

        Args:
            collection (pymongo.collection.Collection): Collection to which the CRUD operation is to be done
        """
        self.collection = collection

    def update_document(self, container):
        """Method to udpate the Documents

        Args:
            container (list): list of documents to be updated

        Returns:
            int: total count of the modified documents
        """
        modified_count =  0
        for each in container:
            id = each.get('_id')
            result = self.collection.update_one({'_id': id}, {'$set': each}, upsert=False)
            modified_count += result.modified_count
        return modified_count
    
    def insert_document(self, container, to_insert):
        """Method to Insert new Documents

        Args:
            container (list): list of documents to be inserted

        Returns:
            int: total count of the inserted documents
        """
        inserted_id = []
        container = [doc for doc in container if doc['_id'] in to_insert]
        for each in container:
            id = each.get('_id')
            result = self.collection.insert_one({'_id': id}, each)
            inserted_id.append(result.inserted_id)
        return inserted_id
    
    def delete_document(self, id_to_delete):
        """Method to Insert new Documents

        Args:
            container (list): list of documents to be inserted

        Returns:
            int: total count of the inserted documents
        """
        result = self.collection.delete_many({'_id': {'$in': id_to_delete}})
        deleted_id = [doc['_id'] for doc in self.collection.find({'_id': {'$in': id_to_delete}}, {'_id': 1})]
        return (result.deleted_count, deleted_id)

    
    def get_diff_in_ids(self, container):
        """Method to find the ids to delete or insert

        Args:
            container (list): list of documents to be inserted/updated

        Returns:
            tuple: tuple with ids that needs to be deleted and inserted respectively
        """
        id_in_db = set(doc['_id'] for doc in self.collection.find({}, {'_id': 1}))
        id_in_container = set([doc['_id'] for doc in container])
        id_to_delete = id_in_db - id_in_container
        ids_to_insert = id_in_container - id_in_db
        return list(id_to_delete), list(ids_to_insert)

# Main function Required or Development
# if __name__=="__main__":
#     import logging
#     DB = "testdb"
#     collection_name = "md_questions"
#     with open(collection_name + ".json", 'r') as tmp_json:
#         container = json.load(tmp_json)
#     CONNECTION_STRING = "mongodb://localhost:27017"
#     client = pymongo.MongoClient(CONNECTION_STRING, serverSelectionTimeoutMS=1000)
#     db = client[DB]
#     collection = db[collection_name]
#     print(type(collection))
#     deleted_ids = insert_ids =[]
#     deleted_count = update_count = insert_count = 0
#     _crud = CRUD(collection)
#     to_delete, to_insert = _crud.get_diff_in_ids(container)
#     update_count = _crud.update_document(container)
#     insert_ids = _crud.insert_document(container, to_insert)
#     insert_count = len(insert_ids)
#     if to_delete:
#         deleted_count, deleted_ids = _crud.delete_document(to_delete)
#     print("{update_count} documents UPDATED")
#     print(f"{insert_count} documents INSERTED, Inserted Documents: {insert_ids}")
#     print(f"{deleted_count} documents DELETED, Deleted Documents: {deleted_ids}")