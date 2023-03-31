"""Import modules"""
import os
import pandas as pd
from util.config import SGException, logger
from util.read_csv import load_csv

pd.set_option('mode.chained_assignment', None)

configuration_path = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
csv_path = os.path.join(configuration_path, 'csv')

class EzlynxTemplatesGenerator():
    """Create documents for md_ezlynx_templates on the basis of AppointmentSheet csv of dataSOT
    """
    def create_template_ids(self, data_frame):
        """create templateIds section

        Args:
            data_frame (pd.dataframe): dataframe containing information
                needed to generate templateIds

        Returns:
            dict: returns value if dict(type dict) which will be value if
                templateIds key in a document

        """
        template_cols = ["environmentType","templateId"]
        data_frame = data_frame[template_cols]
        data_dict = data_frame.set_index('environmentType').to_dict()
        return data_dict.get('templateId')

    def create_config(self):
        """create documents for md_ezlynx_templates

        Raises:
            SGException: Exception if any

        Returns:
            list: documents used for md_ezlynx_templates
        """
        try:
            ezlynx_templates_container = []
            appointment_file_path = os.path.join(csv_path, 'AppointmentSheet.csv')
            appointment_df = load_csv(appointment_file_path)
            appointment_df = appointment_df[
                (appointment_df['agencyId'] == 'RENEGADE') &
                (appointment_df['integrationType'] == 'EZLYNX') &
                (appointment_df['renegadeAppointment'].str.lower() == 'true') &
                (appointment_df['raterOrCarrierAppointment'].str.lower() == 'true')]
            required_columns = ["productCode","state","environmentType","templateId"]
            appointment_df = appointment_df[required_columns]
            appointment_df.drop_duplicates(inplace=True)
            all_docs = dict((id_comb, df) for id_comb, df in appointment_df.groupby([
                'productCode','state']))
            for each_doc in all_docs:
                doc_data_frame = all_docs.get(each_doc)
                create_document = {
                    "_id" : "RENEGADE_TEMPLATE_"+ "_".join(each_doc),
                    "templateIds": self.create_template_ids(doc_data_frame),
                    "productCode": each_doc[0],
                    "state": each_doc[-1]
                }
                ezlynx_templates_container.append(create_document)
        except SGException as exe_unknown:
            raise SGException(
                message="Exception occured", scope="create_config in ezlynx_templates") from exe_unknown
        else:
            logger.info('Ezlynx Templates Configuration Created')
            return ezlynx_templates_container
