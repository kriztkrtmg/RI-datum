import logging
from pymongo import errors

class CRUD():
    """
    This class is used to perform CRUD operation on data base and is used by our ETL
    """
    
    def __init__(self, collection, lob):
        """This is the initializing method of class CRUD

        Args:
            collection (pymongo.collection.Collection): Collection to which the CRUD operation is to be done
        """
        self.collection = collection
        self.delete_query_config = {
            'md_questions': {'products': {'$in': lob}},
            'md_pl_coverage':{'products': lob[0]},
            'md_choices':{'carriers.products.productCode': lob[0]},
            'md_default_coverages':{'defaultCoverages.productCode': lob[0]}
        }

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
            try:
                result = self.collection.insert_one(each)
            except errors.DuplicateKeyError as exe:
                # Logging seems to produce lines equivalent documents
                # This is the case for choices for common questions and
                # are many in number.
                pass
            else:
                inserted_id.append(result.inserted_id)
        return inserted_id
    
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
        else:
            return (result.deleted_count, id_to_delete)

    
    def get_diff_in_ids(self, container):
        """Method to find the ids to delete or insert

        Args:
            container (list): list of documents to be inserted/updated

        Returns:
            tuple: tuple with ids that needs to be deleted and inserted respectively
        """
        id_in_db = set(
            doc['_id'] for doc in self.collection.find(self.delete_query_config.get(self.collection.name), {'_id': 1}))
        id_in_container = set([doc['_id'] for doc in container])
        id_to_delete = id_in_db - id_in_container
        ids_to_insert = id_in_container - id_in_db
        return list(id_to_delete), list(ids_to_insert)
