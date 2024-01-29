#Importing Modules
import os
import pandas as pd

root_dir = os.path.dirname(os.path.dirname(__file__))
appointment_path = os.path.join(root_dir, 'csv','AppointmentSheet.csv')
appointment_df = pd.read_csv(appointment_path, dtype=str)

def get_ezlynx_carriers(product):
    """get list of ezlynx carriers per product

    Args:
        product (list): List of products - AUTO, HOME, FLOOD

    Returns:
        list: returns list of carriers
    """
    data_frame = appointment_df[
        (appointment_df['productCode'].isin(product)) &
        (appointment_df['integrationType'] == 'EZLYNX') &
        (appointment_df['environmentType'] == 'UAT') &
        (appointment_df['renegadeAppointment'].str.lower() == 'true') &
        (appointment_df['raterOrCarrierAppointment'].str.lower() == 'true')
    ]
    carriers = set(data_frame['carrierCode'])
    return sorted(carriers)

def process_ezlynx_config(data_frame, carrier_list):
    """config process

    Returns:
        pd.Dataframe: returns dataframe with ezlynx carrierCode configured rows
    """
    ezlynx_df = data_frame[data_frame['integrationType'] == 'EZLYNX']
    ezlynx_df['carrierCode'] = [carrier_list for d in ezlynx_df['carrierCode']]
    ezlynx_df = ezlynx_df.explode('carrierCode')
    other_df = data_frame[data_frame['integrationType'] != 'EZLYNX']
    data_frame = pd.concat([other_df, ezlynx_df])
    data_frame = data_frame.drop_duplicates()
    return data_frame