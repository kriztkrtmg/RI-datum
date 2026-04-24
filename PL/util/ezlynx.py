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
    # Nothing to expand into → keep existing carrierCode as-is.
    # (This allows carrier-specific rows like carrierCode='X' to generate for X only.)
    if not carrier_list:
        return data_frame.drop_duplicates()

    is_ezlynx = data_frame['integrationType'] == 'EZLYNX'
    ezlynx_df = data_frame[is_ezlynx].copy()
    if not ezlynx_df.empty:
        # Expand EZLYNX rows ONLY when carrierCode  placeholder 'EZLYNX_CARRIERS'.
        carrier_code = ezlynx_df.get('carrierCode')
        if carrier_code is None:
            expand_mask = pd.Series([True] * len(ezlynx_df.index), index=ezlynx_df.index)
        else:
            carrier_code_str = carrier_code.astype(str).str.strip()
            expand_mask = (carrier_code_str.str.upper().eq('EZLYNX_CARRIERS'))

        ezlynx_keep = ezlynx_df[~expand_mask].copy()
        ezlynx_expand = ezlynx_df[expand_mask].copy()

        # For questionIds that have an EZLYNX_CARRIERS placeholder AND specific-carrier
        # rows, the placeholder is the source of truth for premiumFactor/mapped/discount.
        # Overriding here makes specific + expanded rows share the same groupby key
        # (fullQuote is intentionally left alone) so the same carrier no longer
        # appears as multiple outer objects.
        inherited_cols = ['premiumFactor', 'mapped', 'discount']
        if ('questionId' in ezlynx_expand.columns
                and 'questionId' in ezlynx_keep.columns
                and all(c in ezlynx_expand.columns for c in inherited_cols)
                and all(c in ezlynx_keep.columns for c in inherited_cols)):
            placeholder_flags = (ezlynx_expand[['questionId'] + inherited_cols]
                                 .drop_duplicates(subset=['questionId'], keep='first'))
            ezlynx_keep = ezlynx_keep.merge(
                placeholder_flags, on='questionId', how='left', suffixes=('', '_ph'))
            for col in inherited_cols:
                ph_col = f'{col}_ph'
                if ph_col in ezlynx_keep.columns:
                    mask = ezlynx_keep[ph_col].notna()
                    ezlynx_keep.loc[mask, col] = ezlynx_keep.loc[mask, ph_col]
                    ezlynx_keep.drop(columns=[ph_col], inplace=True)

        if not ezlynx_expand.empty:
            ezlynx_expand['carrierCode'] = pd.Series(
                [carrier_list] * len(ezlynx_expand.index),
                index=ezlynx_expand.index,
                dtype='object',
            )
            ezlynx_expand = ezlynx_expand.explode('carrierCode')

        ezlynx_df = pd.concat([ezlynx_keep, ezlynx_expand], ignore_index=True)

    other_df = data_frame[~is_ezlynx]
    data_frame = pd.concat([other_df, ezlynx_df], ignore_index=True)
    return data_frame.drop_duplicates()