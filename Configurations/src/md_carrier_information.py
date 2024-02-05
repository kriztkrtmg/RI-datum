"""Import modules"""
import os
import pandas as pd
from util.config import SGException, logger
from util.read_csv import load_csv

pd.set_option('mode.chained_assignment', None)

configuration_path = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
csv_path = os.path.join(configuration_path, 'csv')

class CarrierInformationGenerator(object):
    """Create documents for md_carrierInformation on the basis of configurations csvs of dataSOT
    """
    def __init__(self, env):
        self.environment_type = "PROD" if env == "prod" else "UAT"

    def create_state_config(self, data_frame):
        """create stateConfig section

        Args:
            data_frame (pd.dataframe): dataframe containing information 
                needed to generate stateConfig

        Returns:
            dict: returns dictionary that will be value of stateConfig key in a document
        """
        state_config_keys = [
            "initialInterval","maxAttempts","maxInterval","multiplier",
            "responseWaitTime","state","integrationType","carrierId","subcodeFieldName","subcodeFieldType"]
        int_cols = ["initialInterval","maxAttempts","maxInterval","multiplier","responseWaitTime"]
        data_frame = data_frame[state_config_keys]
        for column in int_cols:
            data_frame[column] = pd.to_numeric(
                data_frame[column], downcast='integer', errors='ignore').astype('Int64')
        data_dict = data_frame.to_dict(orient="records")
        data_dict = [dict((k, v) for k, v in each_dict.items()
                        if not isinstance(v, (pd._libs.missing.NAType,float)))
                        for each_dict in data_dict]
        return data_dict
    
    def create_api_request(self, env_dataframe):
        """create apiRequests section

        Args:
            env_dataframe (pd.dataframe): filtered auth dataframe

        Returns:
            dict: returns dictionary that will be value of apiRequests key in a document
        """
        api_request_cols = ["requestType","requestUrl","httpMethod"]
        env_dataframe = env_dataframe[api_request_cols]
        env_dataframe.dropna(inplace=True)
        if not env_dataframe.empty:
            return env_dataframe.to_dict(orient="records")
    

    def create_carrier_endpoint_config(self, auth_data_frame, integration_type, carrier_code):
        """create carrierEndpointConfigs section

        Args:
            auth_data_frame (pd.dataframe): authorization dataframe
            integration_type (string): integration type
            carrier_code (string): carrierCode

        Returns:
            list: list of dict that will be value of carrierEndpointConfigs key
        """
        result = []
        components = ["PRE_PROCESS","FETCH_QUOTES","POST_PROCESS"]
        auth_data_frame = auth_data_frame[auth_data_frame['integrationType'] == integration_type]
        if integration_type == "DIRECT":
            processing_components = [
                {"componentType": each_component, "processorBean": carrier_code}
                for each_component in components]
            auth_data_frame = auth_data_frame[auth_data_frame["raterOrCarrier"] == carrier_code]
        else:
            processing_components = [
                {"componentType": each_component, "processorBean": integration_type}
                for each_component in components]

        all_envs = dict((env, df) for env, df in auth_data_frame.groupby('environment'))
        for each_env in all_envs:
            env_df = all_envs.get(each_env)
            auth_info = {}
            if isinstance(env_df['authorization-userName'].unique()[0], str):
                auth_info['userName'] = env_df['authorization-userName'].unique()[0]
            if isinstance(env_df['authorization-password'].unique()[0], str):
                auth_info['password'] = env_df['authorization-password'].unique()[0]
            if isinstance(env_df['authorization-accountUserName'].unique()[0], str):
                auth_info['accountUserName'] = env_df['authorization-accountUserName'].unique()[0]
            if isinstance(env_df['authorization-clientId'].unique()[0], str):
                auth_info['clientId'] = env_df['authorization-clientId'].unique()[0]
            if isinstance(env_df['authorization-token'].unique()[0], str):
                auth_info['token'] = env_df['authorization-token'].unique()[0]
            if isinstance(env_df['authorization-requestUrl'].unique()[0], str):
                auth_info['requestUrl'] = env_df['authorization-requestUrl'].unique()[0]
            if isinstance(env_df['authorization-permitId'].unique()[0], str):
                auth_info['permitId'] = env_df['authorization-permitId'].unique()[0]
            if isinstance(env_df['authorization-loginId'].unique()[0], str):
                auth_info['loginId'] = env_df['authorization-loginId'].unique()[0]
            carrier_endpoint = {
                "integrationType": integration_type,
                "environmentType": each_env,
                "processingComponents": processing_components,
            }
            if auth_info:
                carrier_endpoint["authorizationInfos"] = auth_info
            api_request = self.create_api_request(env_df)
            if api_request:
                carrier_endpoint["apiRequests"] = api_request
            if isinstance(env_df['baseBridgeUrl'].unique()[0], str):
                carrier_endpoint['baseBridgeUrl'] = env_df['baseBridgeUrl'].unique()[0]
            result.append(carrier_endpoint)
        return result

    def create_config(self):
        """create documents for md_carrierInformation

        Raises:
            SGException: Exception if any

        Returns:
            list: documents used for md_carrierInformation
        """
        try:
            appointment_file_path = os.path.join(csv_path, 'AppointmentSheet.csv')
            auth_file_path = os.path.join(csv_path, 'AuthorizationProcessing.csv')
            appointment_df = load_csv(appointment_file_path)
            auth_df = load_csv(auth_file_path)
            appointment_df = appointment_df[
                (appointment_df['environmentType'] == self.environment_type) &
                (appointment_df['integrationType'] != 'RENEGADE_APPOINTED')]
            appointment_df.drop(columns=['templateId','environmentType'], inplace=True)
            all_docs = dict((id_comb, df) for id_comb, df in appointment_df.groupby([
                'agencyId','productCode','carrierCode']))
            carrier_info_container = []
            for each_doc in all_docs:
                doc_data_frame = all_docs.get(each_doc)
                integration_type = doc_data_frame['integrationType'].value_counts().idxmax()
                create_document = {
                    "_id": "_".join(each_doc),
                    "carrierCode": each_doc[-1],
                    "carrierEndpointConfigs": self.create_carrier_endpoint_config(
                        auth_df, integration_type, each_doc[-1]),
                    "carrierName": "".join(set(doc_data_frame['carrierName'])),
                    "productType": each_doc[1],
                    "stateConfig": self.create_state_config(doc_data_frame),
                    "agencyId": each_doc[0]
                }
                create_document = {key:val for key,val in create_document.items() if val}
                carrier_info_container.append(create_document)
        except SGException as exe_unknown:
            raise SGException(message="Exception occured", 
                              scope="create_config in carrier_information") from exe_unknown
        else:
            logger.info('Carrier Information Configuration Created')
            return carrier_info_container
