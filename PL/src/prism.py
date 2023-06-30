
class PrismContainer():
    """Document configuration for prism metadata from the phoenix metadata.
    """
    def questions(self, container):
        """Documents for md_question for prism service

        Args:
            container (list): md_question dictionary documents of phoenix

        Returns:
            list: returns list of dictionaries needed for md_question prism with needed fields
        """
        return [
            {
                "_id": each_qns["_id"],
                "acordPath": each_qns["acordPath"]
            }
        for each_qns in container]
