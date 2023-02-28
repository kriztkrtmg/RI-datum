"""Import modules"""
import os
import json
import pandas as pd
from util.config import SGException, logger
from util.read_csv import load_csv
from util.settings import state_code_mapper

pd.set_option('mode.chained_assignment', None)

configuration_path = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
csv_path = os.path.join(configuration_path, 'csv')


class LineOfBusinessGenerator():
    """Create documents for md_line_of_business on the basis of AppointmentSheet csv of dataSOT
        and states_to_name_mapper.json
    """
    def clean_data_frame(self, data_frame):
        """Filter dataframe used to create md_line_of_business

        Args:
            data_frame (pd.Dataframe): AppointmentSheet dataframe

        Returns:
            pd.Dataframe: returns dataframe with needed fields
        """
        required_columns = ["insuranceLine",
                            "agencyId","productCode","integrationType","state",
                            "excludedPostalCodes","carrierName","carrierCode","carrierWebsite","status"]
        data_frame = data_frame[required_columns]
        data_frame.drop_duplicates(subset=[
            'insuranceLine','agencyId','productCode','carrierCode',
            'integrationType','state'], inplace=True)
        return data_frame

    def create_jurisdiction(self, data_frame):
        """create jurisdiction section of document

        Args:
            data_frame (dataframe): dataframe with needed values for jurisdictions

        Returns:
            dict: returns jurisdiction dict
        """
        data_frame.drop(columns=['insuranceLine','carrierName','carrierWebsite','status'], inplace=True)
        data_frame.rename(columns={
            "state": "stateOrProvinceCode",
            "name": "stateOrProvinceName"}, inplace=True)
        data_dict = data_frame.to_dict(orient="records")
        for each_dict in data_dict:
            if isinstance(each_dict.get('excludedPostalCodes'), float):
                each_dict.pop('excludedPostalCodes')
            else:
                each_dict['excludedPostalCodes'] = (str(each_dict['excludedPostalCodes'])).split(",")
        return data_dict

    def code_lookup(self, business_line):
        """broad line of business lookup

        Args:
            business_line (string): PERSONAL, COMMERCIAL

        Returns:
            string: lookup value
        """
        business_line_lookup = {
            "PERSONAL": "P",
            "COMMERCIAL": "C"
        }
        return business_line_lookup.get(business_line)

    def fetch_enabled(self, series):
        """calculate enabled flag

        Args:
            series (pd.series): status column

        Returns:
            bool: Returns True if any value is RELEASED
        """
        if "RELEASED" in series.values:
            return True
        return False

    def create_config(self):
        """create documents for md_line_of_business

        Raises:
            SGException: Exception if any

        Returns:
            list: documents used for md_line_of_business
        """
        try:
            lob_documents = []
            appointment_file_path = os.path.join(csv_path, 'AppointmentSheet.csv')
            appointment_df = load_csv(appointment_file_path)
            state_code_df = pd.DataFrame(state_code_mapper)
            appointment_df = appointment_df[
                (appointment_df['renegadeAppointment'].str.lower() == 'true') &
                (appointment_df['raterOrCarrierAppointment'].str.lower() == 'true') &
                (appointment_df['environmentType'] == 'UAT')]
            appointment_df = self.clean_data_frame(appointment_df)
            appointment_df = pd.merge(appointment_df, state_code_df, how='left', on='state')
            all_docs = dict((doc, _df) for doc, _df in appointment_df.groupby([
                'agencyId','productCode','carrierCode']))
            for each_doc in all_docs:
                temp_df = all_docs.get(each_doc)
                temp_df.drop(columns=['agencyId','productCode','carrierCode'], inplace=True)
                carrier_website = temp_df['carrierWebsite'].unique()[0]
                create_document = {
                    "_id": "_".join(each_doc),
                    "code": each_doc[1],
                    "carrierCode": each_doc[-1],
                    "broadLineBusinessCode": self.code_lookup(
                        temp_df['insuranceLine'].unique()[0]),
                    "carrierName": temp_df['carrierName'].unique()[0],
                    "carrierWebsite": carrier_website,
                    "enabled": self.fetch_enabled(temp_df['status']),
                    "_class": "com.renegade.phoenix.metadata.LineOfBusinessMetaData",
                    "carrierLogo":"https://sage-image.s3.amazonaws.com/sage_icons/carriers/ic_"
                        + (each_doc[-1]).lower()+ ".png",
                    "jurisdictions": self.create_jurisdiction(temp_df)   
                }
                lob_documents.append(create_document)
        except SGException as exe_unknown:
            raise SGException(
                message="Exception occured", scope="CreateCarrierConfig") from exe_unknown
        else:
            logger.info('Line Of Business Configuration Created')
            return lob_documents
