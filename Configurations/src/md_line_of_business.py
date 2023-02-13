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

    def create_config(self):
        """create documents for md_line_of_business

        Raises:
            SGException: Exception if any

        Returns:
            list: documents used for md_line_of_business
        """
        try:
            appointment_file_path = os.path.join(csv_path, 'AppointmentSheet.csv')
            appointment_df = load_csv(appointment_file_path)
            state_code_df = pd.DataFrame(state_code_mapper)
            appointment_df = pd.merge(appointment_df, state_code_df, how='left', on='state')
            appointment_df = appointment_df[
                (appointment_df['renegadeAppointment'] == 'TRUE') &
                (appointment_df['raterOrCarrierAppointment'] == 'TRUE') &
                (appointment_df['environmentType'] == 'UAT')]
            appointment_df['_id'] = appointment_df['agencyId']+'_' + \
            appointment_df['productCode']+'_'+appointment_df['carrierCode']
            appointment_df['excludedPostalCodes'] = appointment_df['excludedPostalCodes'].apply(
                lambda x: str(x).split(",") if not isinstance(x, float) else [])
            appointment_df.rename(columns={
                "state": "stateOrProvinceCode",
                "name": "stateOrProvinceName" }, inplace=True)
            appointment_df["enabled"] = True
            appointment_df["_class"] = "com.renegade.phoenix.metadata.LineOfBusinessMetaData"
            appointment_df["carrierLogo"] = "https://sage-image.s3.amazonaws.com/sage_icons/carriers/ic_" + \
            appointment_df["carrierCode"].apply(lambda row: row.lower())+".png"
            appointment_df = (appointment_df.groupby([
                '_id', 'productCode', 'enabled', '_class', 'insuranceLine', 'carrierCode',
                    'carrierName', 'carrierWebsite', 'carrierLogo'])
                   .apply(lambda x: x[['stateOrProvinceCode', 'stateOrProvinceName',
                                       'excludedPostalCodes']].to_dict('records'))
                   .reset_index()
                   .rename(columns={0: 'jurisdictions'})
                   .to_json(orient='records'))
            appointment_dict = json.loads(appointment_df)
            for item in appointment_dict:
                jurisdictions = item.get("jurisdictions")
                data_appender = []
                for data in jurisdictions:
                    holder = {}
                    holder["stateOrProvinceCode"] = data.get('stateOrProvinceCode')
                    holder['stateOrProvinceName'] = data.get('stateOrProvinceName')
                    excludedpostalcode = data.get('excludedPostalCodes')
                    if len(excludedpostalcode) < 1:
                        pass
                    else:
                        holder['excludedpostalcode'] = excludedpostalcode
                    data_appender.append(holder)
                item["jurisdictions"] = data_appender
        except SGException as exe_unknown:
            raise SGException(
                message="Exception occured", scope="CreateCarrierConfig") from exe_unknown
        else:
            logger.info('Line Of Business Configuration Created')
            return appointment_dict
