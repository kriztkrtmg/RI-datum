# Data deployment process from local machine(data_deployment.py)

1. After successive bitbucket dataSOT repository's  pipeline run, compressed zip file is uploaded in non_prod/prod s3 bucket. Such uploaded zip file is needed for data deployment.
2. Requirement before running *data_deployment.py*.
```
    1. datum.zip (script will download this file if you've aws cli setup, else need to download manually from aws bucket)
    2. .env file
```
3. If you've setup aws cli in your local machine for both non_prod and prod, then *data_deployment.py* script will download the zip file for you. Else you need to download zip file manually from respective aws s3 bucket and store in same directory as of *data_deployment.py*.
4. You should have .env file in same directory as of *data_deployment.py* that will store s3 bucket information and  mongo credential.
```
NON_PROD_CONNECTION = "mongo_non_prod_connection_string"
PROD_CONNECTION = "mongo_prod_connection_string"
non_prod_s3_file_location = "s3://non_prod_bucket_name/datum/datum.zip"
prod_s3_file_location = "s3://prod_bucket_name/datum/datum.zip"
```
5. Finally, you should be able to run *data_deployment.py* script locally after .env file setup and datum.zip file. 
6. Since the script will not delete datum.zip, ***you should delete datum.zip file manually before next local data deployment process***. The reason behind not deleting datum.zip file from script is that you might need to confirm some processes before deployment. Also you might have downloaded zip file manually - so it will be time consuming for you to download again and again if script removes zip file.