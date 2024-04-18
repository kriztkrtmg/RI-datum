#Importing Modules
import os
import json
import re
import string
import numpy as np
import pandas as pd
from util.config import SGException, logger
from util.ezlynx import process_ezlynx_config

class QuestionSchemaGenerator(object):

    def __init__(self, func_args):
        """Basic Files for Operations - Will be used to save newly created configs
                Save the global variables for future use
        """
        self.insurance_line, self.lobs, self.csv_path, self.ezlynx_carriers, self.integer_fields, \
            self.bool_fields, self.nested_fields, self.list_fields = func_args
        self.composite_filter = dict()
        self.carrier_defaults = dict()
        self.changed_question_ids = list()
        self.product_lookup = dict()

    def integer_evaluate(self, variable):
        """This method is used to evaluate integer values.
        Making them consistent.

        Args:
            variable (int): The value which is to be evaluated

        Returns:
            int: evaluated integer value
        """
        return int(float(variable))

    def boolean_evaluate(self, variable):
        """This method is used to evaluate boolean values.
        Making them consistent.

        Args:
            variable (str): The value which is to be evaluated

        Returns:
            boolean | None: result of evalution
        """
        if variable in ['True', 'true', 'TRUE', '1', 1]:
            return True
        elif variable in ['False', 'false', 'FALSE', '0', 0]:
            return False
        else:
            return None

    def object_evaluate(self, variable):
        """This method is used to evaluate dictionary values.
        Making them consistent.

        Args:
            variable (str): The value which is to be evaluated

        Returns:
            dict: evaluated object
        """
        return eval(variable)

    def list_evaluate(self, variable):
        """This method is used to evaluate list values.
        Making them consistent.

        Args:
            variable (str): The value which is to be evaluated

        Returns:
            list: evaluated list
        """
        try:
            data = eval(variable)
        except NameError:
            data = sorted(list(set(variable.split(','))))
        return data

    def evaluate_each_field_value(self, updated_field, field_value):
        """This method is used to evaluate each field value
        Args:
            updated_field (_type_): key of the field to evaluate
            field_value (_type_): value of the field to evaluate

        Returns:
            _type_: _description_
        """
        if updated_field in self.integer_fields:
            field_value = self.integer_evaluate(field_value)

        elif updated_field in self.bool_fields:
            field_value = self.boolean_evaluate(field_value)

        elif updated_field in self.nested_fields:
            field_value = self.object_evaluate(field_value)

        elif updated_field in self.list_fields and field_value is not np.nan:
            field_value = self.list_evaluate(field_value)

        return updated_field, field_value

    def split_and_unique_list(self, input_data):
        """Converts CSV Like data structures to sorted list with unique elements

        Args:
            input_data (_type_): list to split and unique

        Returns:
            list: unique list
        """
        if input_data is not np.nan and input_data:
            data = re.split('[;,]', input_data)
            data = [k.strip() for k in data]
            data = sorted(list(set(data)))
            return data

    def _clean_rest(self, rest):
        """
        Clean the 'rest' dictionary.

        Args:
            rest (dict): A dictionary of fields and their corresponding values.

        Returns:
            dict: A new dictionary containing only non-empty fields after
                evaluation using the 'evaluate_each_field_value' method.

        """
        rest_copy = {}
        for key, val in rest.items():
            if val:
                field, value = self.evaluate_each_field_value(key, val)
                rest_copy[field] = value
        return rest_copy

    def _clean_products(self, products):
        """Cleans the `products` dictionary.

        Args:
            products (dict): A dictionary containing product data.

        Returns:
            dict: A cleaned dictionary of product data.

        Raises:
            None

        """
        products_copy = {}
        for key, val in products.items():
            if val:
                if key in ['states', 'excludedStates', 'excludedIndustries', 'ncciCodes']:
                    val = self.split_and_unique_list(val)
                    products_copy[key] = val
                elif key == 'industryCode':
                    val = self.split_and_unique_list(val)
                    products_copy['industries'] = [{"industryCode": val}]
                else:
                    field, value = self.evaluate_each_field_value(key, val)
                    products_copy[field] = value
        return products_copy

    def clean_and_combine_question_documents(self, json_data):
        """This method is used to clean and combine question documents

        Args:
            json_data (dict): questions to clean and combine
        """
        final_doc = []
        document = {}

        for item in json.loads(json_data):
            rest_copy = self._clean_rest(item['rest'])
            products_copy = self._clean_products(item['products'])
            if not document:
                document.update(rest_copy)
                document['products'] = [products_copy]
            else:
                if document.items() > rest_copy.items():
                    document['products'].append(products_copy)
                    final_doc.append(document)
                else:
                    logger.debug(
                        f"scope=clean_and_combine_question_documents message=New Condition Seen: Need to handle \
                        question_id={document['questionId']}")

        return document.copy()

    def process_each_questions_per_carrier(self, carrier_df, group_fields):
        """Process each question for each carrier

        Args:
            carrier_df (pd.Dataframe): Carrier Dataframe
            group_fields (list): list of fields to group by

        Returns:
            dict: a copy of the docuemnt
        """
        combined_df = carrier_df.assign(products=lambda r: list(
            r[['productCode', 'questionCode', 'states', 'excludedStates', 'excludedIndustries', 'industryCode',
            'industryGroup', 'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'ncciCodes','carrierQuestionCategory',
            'integrationType']].to_dict(orient='records')))
        combined_df = combined_df.reindex(columns=group_fields + ['products'])
        combined_df = combined_df.assign(
            rest=lambda r: r[['fullQuote', 'carrierCode', 'premiumFactor', 'mapped', 'discount']]
            .to_dict(orient='records'))
        final_df = combined_df[['rest', 'products']]
        final_df.reset_index(inplace=True, drop=True)
        final_df.dropna(inplace=True)
        each_doc = final_df.to_json(orient='records')
        each_doc = self.clean_and_combine_question_documents(each_doc)
        return each_doc.copy()

    def create_carrier_filter_json(self, sliced_df):
        """Creating carrier specific filter

        Args:
            sliced_df (pd.Dataframe): a sliced dataframe

        Returns:
            list: list of combined filters
        """
        fields_list = ['fullQuote', 'carrierCode', 'productCode', 'questionCode', 'carrierQuestionCategory', 'states',
                    'excludedStates', 'industryCode', 'excludedIndustries', 'ncciCodes', 'industryGroup',
                    'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'premiumFactor', 'mapped', 'discount',
                                        'integrationType']
        group_fields = ['fullQuote', 'carrierCode',
                        'premiumFactor', 'mapped', 'discount']
        refined_df = sliced_df.reindex(columns=fields_list)
        group_by = refined_df.groupby(by=group_fields, as_index=True,
                                sort=True, group_keys=True, observed=False, dropna=True)
        group_by = (dict(list(group_by)))
        combined_filter = list()
        for _, sub_df in group_by.items():
            document = self.process_each_questions_per_carrier(
                sub_df, group_fields)
            combined_filter.append(document)
        return combined_filter

    def create_carrier_specific_filter(self, sheet_name):
        """Create Carrier Specific Filter

        Raises:
            SGException: Schema Generator's Exception
        """
        try:
            csv_file_path = os.path.join(self.csv_path, sheet_name + '.csv')
            dataframe = pd.read_csv(csv_file_path, dtype=str)
            dataframe.replace(r" ", "", inplace=True)
            dataframe = process_ezlynx_config(dataframe, self.ezlynx_carriers)
            unique_question_ids = dataframe['questionId'].unique()
            for unique_question_id in unique_question_ids:
                sliced_df = dataframe[dataframe['questionId'] == unique_question_id]
                # If we donot have questionCode set it to elementName
                products = sliced_df['productCode'].unique()
                self.product_lookup[unique_question_id] = products.tolist()
                carrier_filter = self.create_carrier_filter_json(sliced_df)
                self.composite_filter[unique_question_id] = carrier_filter
        except SGException as exception:
            raise SGException(scope="create_carrier_specific_filter") from exception
        else:
            logger.info('Carrier Specific Filter Created')


    def create_question_defaults(self, filename):
        """creating a question default

        Args:
            filename (str): file name of defaults csv

        Raises:
            SGException: Schema Generator's Exception
        """
        try:
            fields_list = ['questionId', 'carrierCode',
                           'productCode', 'defaultValue']
            csv_file_path = os.path.join(self.csv_path, filename + '.csv')
            dataframe = pd.read_csv(csv_file_path, dtype=str)
            dataframe.replace(r" ", "", inplace=True)
            dataframe = dataframe[pd.notna(dataframe['defaultValue'])]
            if not dataframe.empty:
                refined_df = dataframe.reindex(columns=fields_list)
                unique_question_ids = refined_df['questionId'].unique()
                for unique_question_id in unique_question_ids:
                    sliced_df = dataframe[dataframe['questionId'] == unique_question_id]
                    default_values = sliced_df['defaultValue'].unique().tolist()
                    if len(default_values) > 0:
                        logger.warning(
                            f"QuestionId {unique_question_id} have defaults in carrierSpecificFilter.")
        except SGException as exception:
            raise SGException(scope="create_question_defaults") from exception
        else:
            logger.info('Question Defaults Created')

    def create_agency_standard(self, row, question_document, agency_standard_df):
        """Create agency standard block if exist

        Args:
            agency_standard_df (pd.Dataframe): agency standard sheet
            element_name (string): elementName
            product (string): procuct (HOME/AUTO)

        Returns:
            list: list of objects for agency standard
        """
        ags_df = agency_standard_df[
            (agency_standard_df["elementName"] == row['question-elementName']) &
            (agency_standard_df["products"] == row['question-products'])
        ]
        if not ags_df.empty:
            ags_df["value"] = [str(d) if d is not None and not pd.isna(d) else 'None' for d in ags_df["value"]]
            ags_df["states"] = [d.split(',') for d in ags_df["states"]]
            ags_df = ags_df[["value","states"]]
            if 'defaults' in question_document:
                question_document['defaults']['stateDefaults'] = ags_df.to_dict(orient="records")
            else:
                question_document['defaults'] = {'stateDefaults' : ags_df.to_dict(orient="records")}

    def default_and_parent_question_processing(self, row, columns, question_document):
        """Process the default and parent question fields in a row of a data frame and update a question document.

        Args:
            self: The object itself.
            row (pandas.core.series.Series): A row of a data frame containing question data.
            columns (list): A list of column names in the data frame.
            question_document (dict): A dictionary representing a question document to be updated.
        """
        question_cols = [k for k in columns if k.startswith('question-') and k != 'question-carriers']
        for field in question_cols:
            if pd.notna(row[field]):
                updated_field = field.split('-')[-1]
                field_value = row[field]
                if updated_field == 'parentQuestionId':
                    updated_field = 'parentQuestionIds'
                    updated_field, field_value = self.evaluate_each_field_value(
                        updated_field, field_value)
                else:
                    updated_field, field_value = self.evaluate_each_field_value(
                        updated_field, field_value)
                if updated_field == 'defaultValue':
                    question_document['defaults'] = {'defaultValue': field_value}
                elif updated_field != 'defaultValue':
                    question_document[updated_field] = field_value

    def additional_question_nature_processing(self, row, question_document):
        """Do processing in question with Additonal questionNature

        Args:
            row (pandas.Series): each row of questions csv
            question_document (dict): mongo document for question
        """
        if question_document.get('questionNature') == 'ADDITIONAL':
            question_document['products'] = self.product_lookup.get(
                question_document.get('_id'))
            carriers = self.composite_filter.get(row['question-_id'])
            if carriers:
                question_document['carriers'] = carriers
            else:
                logger.warning(
                    f"Carrier Filter Not found for questionId={question_document.get('_id')} \
                        whose display={question_document.get('display')}")
        else:
            field_value = row['question-products']
            if field_value is not np.nan:
                _, field_value = self.evaluate_each_field_value(
                    'products', field_value)
                question_document['products'] = field_value

    def attributes_and_depencencies_processing(self, row, columns, question_document):
        """Process the attributes and dependencies fields in a row of a data frame and update a question document.

        Args:
            self: The object itself.
            row (pandas.core.series.Series): A row of a data frame containing question data.
            columns (list): A list of column names in the data frame.
            question_document (dict): A dictionary representing a question document to be updated.
        """
        attributes_cols = [
                k for k in columns if k.startswith('attributes-')]
        dependencies_cols = [
                k for k in columns if k.startswith('dependencies-')]
        attributes = dict()
        dependencies = dict()

        for field in attributes_cols:
            updated_field = field.split('-')[-1]
            field_value = row[field]
            if field_value is not np.nan:
                updated_field, field_value = self.evaluate_each_field_value(
                    updated_field, field_value)
                attributes[updated_field] = field_value
        if attributes:
            question_document['attributes'] = attributes

        for field in dependencies_cols:
            updated_field = field.split('-')[-1]
            field_value = row[field]
            if field_value is not np.nan:
                updated_field, field_value = self.evaluate_each_field_value(
                    updated_field, field_value)
                dependencies[updated_field] = field_value
        if dependencies:
            question_document['dependencies'] = [dependencies]

    def change_case(self, label):
        """Change Case

        Args:
            label (str): value to be changed

        Returns:
            str: string with case changed
        """
        label = label.lower()
        return string.capwords(label)

    def miscellaneous_question_processing(self, question_document):
        """Process miscellaneous questions and update the provided question document.

        Args:
        question_document (dict): A dictionary containing the question document.
        """
        # Handle the priority for phoenix
        header_priority = question_document.get('headerPriority')
        sub_header_priority = question_document.get('subHeaderPriority')
        priority = question_document.get('priority')
        updated_priority = str(
            header_priority) + str(sub_header_priority).zfill(3) + str(priority).zfill(3)
        question_document['priority'] = int(updated_priority)

        if self.carrier_defaults.get(question_document.get('_id')):
            question_document['defaults'] = self.carrier_defaults.get(
                question_document.get('_id'))

        if not question_document.get('index') and question_document.get('isArray'):
            question_document['index'] = '0.0'
        else:
            question_document['index'] = '0'

        # Updated Label
            if question_document.get('headerId') == 'SAGE_UNDERWRITING_QUESTIONS_CL':
                updated_label = self.change_case(
                    question_document.get('label'))
                if updated_label:
                    question_document['label'] = updated_label

            # Delete some fields for current flow
            remove_fields = ['questionCategory']
            for field in remove_fields:
                question_document.pop(field, None)


    def create_question_configuration(self, qns_filename, ags_filename):
        """Create Question Configuration

        Args:
            qns_filename (str): CSV file name for questions
        """
        try:
            csv_file_path = os.path.join(self.csv_path, qns_filename + '.csv')
            csv_ags_file_path = os.path.join(self.csv_path, ags_filename + '.csv')
            df_questions = pd.read_csv(csv_file_path, dtype=str)
            df_questions.replace(r" ", "", inplace=True)
            df_agstandard = pd.read_csv(csv_ags_file_path, dtype=str)
            df_agstandard.replace(r" ", "", inplace=True)
            columns = df_questions.columns
            # Create a list based on which processing of nested configs will be easier
            question_container = list()
            df_questions = df_questions[df_questions['question-products'].apply(lambda val: any(item in val.split(',') for item in self.lobs))]
            for _, row in df_questions.iterrows():
                question_document = {
                    'insuranceLine': self.insurance_line,
                    'status': 'CREATED'
                }
                self.default_and_parent_question_processing(row, columns, question_document)
                self.create_agency_standard(row, question_document, df_agstandard)
                self.additional_question_nature_processing(row, question_document)
                self.attributes_and_depencencies_processing(row, columns, question_document)
                self.miscellaneous_question_processing(question_document)
                question_container.append(question_document.copy())
        except SGException as exception:
            raise SGException(scope="create_question_configuration") from exception
        else:
            logger.info('Question Configuration Created')
            return question_container
