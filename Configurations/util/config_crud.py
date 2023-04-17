from pymongo import MongoClient

class CRUD():
    """
    This class is used to perform CRUD operation on data base and is used by our ETL
    """
    
    def __init__(self, collection, data_base, connection):
        """This is the initializing method of class CRUD

        Args:
            collection (pymongo.collection.Collection): Collection to which the CRUD operation is to be done
        """
        self.connection = MongoClient(connection)
        self.data_base = self.connection[data_base]
        self.collection = self.data_base[collection]
    
    def update_document(self, container):
        """Method to udpate the Documents

        Args:
            container (list): list of documents to be updated

        Returns:
            int: total count of the modified documents
        """
        modified_count =  0
        for each in container:
            doc_id = each.get('_id')
            result = self.collection.update_one({'_id': doc_id}, {'$set': each}, upsert=False)
            modified_count += result.modified_count
        return modified_count
    
    def insert_document(self, container, to_insert):
        """Method to Insert new Documents

        Args:
            container (list): list of documents to be inserted

        Returns:
            int: total count of the inserted documents
        """
        inserted_ids = []
        try:
            container = [doc for doc in container if doc['_id'] in to_insert]
            self.collection.insert_many(container)
            inserted_ids = {doc['_id'] for doc in container}
        except ValueError:
            pass
        return inserted_ids
    
    def delete_document(self, id_to_delete):
        """Method to Insert new Documents

        Args:
            container (list): list of documents to be inserted

        Returns:
            int: total count of the inserted documents
        """
        try:
            result = self.collection.delete_many({'_id': {'$in': id_to_delete}})
        except Exception:
            raise Exception("Failed to Delete Document")
        return id_to_delete


    
    def get_diff_in_ids(self, container):
        """Method to find the ids to delete or insert

        Args:
            container (list): list of documents to be inserted/updated

        Returns:
            tuple: tuple with ids that needs to be deleted and inserted respectively
        """ 
        id_in_db = {doc['_id'] for doc in self.collection.find({}, {'_id': 1})}
        id_in_container = {doc['_id'] for doc in container}
        ids_to_delete = id_in_db - id_in_container
        ids_to_insert = id_in_container - id_in_db
        return list(ids_to_delete), list(ids_to_insert)