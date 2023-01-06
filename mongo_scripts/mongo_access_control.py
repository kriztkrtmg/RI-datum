#!/usr/bin/env python
#!/usr/bin python
# -*-coding:utf-8 -*-
'''
@File    :   mongo_access_control.py
@Time    :   2023/01/03 09:51:23
@Author  :   Kushal Gajurel 
@Version :   1.0
@Contact :   kushal.gajurel@renegadeinsurance.com
@Desc    :   This modules is used to manage mongo access control
'''
# Standard Library imports
import argparse
import logging
import json
import sys
import re

# Third party imports
from pymongo import errors as mongoError
from pymongo import MongoClient

# Local application imports
# No Imports

#############################################
### Argument Parser Configuration Section ###
#############################################

parser = argparse.ArgumentParser(
    description="Manage Access Control", usage='%(prog)s [options]',)
parser.add_argument(
    '--action', '-a', default="createUser",
    choices=["createUser", "revokeRolesFromUser",
             "grantRolesToUser", 'createRole',
             'grantPrivilegesToRole', 'dropUser', 'dropRole', 'revokePrivilegesFromRole'],
    help='This is the name of lob you want to deploy for Personal Line namely HOME or AUTO \
        (default: %(default)s)S'
)
args = parser.parse_args()

#############################################
### Argument Parser Configuration Section ###
#############################################

# Mongo Connection String
URI = "mongodb://rgdadmin:07frSJ47F6WOn8UV@192.168.23.129"

# DB to do the actions on
DB = "devRatingDB"

# Collection list that you need to add privileges to
collections = ['md_boolean_maps', 'md_ezlynx_templates']

# Actions Defination for privileges
readonly_actions = ['find']
readwrite_actions = ['find', 'remove', 'update', 'insert']

# Common default roles defination
read_only = {"role": "read", "db": DB}
read_write = {"role": "readWrite", "db": DB}
db_admin = {"role": "dbAdmin", "db": DB}
user_admin = {"role": "userAdmin", "db": DB}

# Privilege Defination for the specific DB
privileges = [{"resource": {"db": DB, "collection": collection}, "actions": readonly_actions}
              for collection in collections]


# Generic actions, to be done on a DB and its configuration
db_action_mapping = {
    "createUser": {
        "db": "admin",
        "user": "testUser",
        "pwd": "QQQQQQQQQ",
        "roles": [read_only]
    },
    "dropUser": {
        "db": "admin",
        "user": "testUser"
    },
    "grantRolesToUser": {
        "user": "testUser",
        "roles": [read_write]
    },
    "revokeRolesFromUser": {
        "db": "admin",
        "user": "testUser",
        "roles": [read_only]
    },
    "createRole": {
        "db": DB,
        "role": "roleNAme",
        "privileges": privileges,
        "roles": []
    },
    "dropRole": {
        "db": DB,
        "role": "roleNAme"
    },
    "grantPrivilegesToRole": {
        "db": DB,
        "role": "roleNAme",
        "privileges": privileges
    },
    "revokePrivilegesFromRole": {
        "db": DB,
        "role": "roleNAme",
        "privileges": privileges
    }
}


class MongoAccessControl():
    """_summary_
    """

    __slots__ = "action", "action_mapping", "mongo_client", "logger"

    def __init__(self, action) -> None:
        self.action = action
        self.action_mapping = db_action_mapping.get(args.action)
        self.mongo_client = MongoClient(URI)
        logging.basicConfig(
            stream=sys.stdout,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%d-%b-%y %H:%M:%S',
            level=logging.INFO)
        self.logger = logging.getLogger("MongoAccessControl Logger")

    def create_user(self):
        """
        This method is used to creade a user in specified db with provided roles
        """
        user_db = self.action_mapping.get('db')
        user = self.action_mapping.get('user')
        pwd = self.action_mapping.get('user')
        roles = self.action_mapping.get('roles')
        result = None
        self.logger.info(
            "Creating a user with user name: %s and roles: %s",
            user,
            json.dumps(roles, indent=4)
        )
        try:
            result = self.mongo_client[user_db].command(
                self.action, user, pwd=pwd, roles=roles
            )
        except mongoError.OperationFailure as error:
            self.logger.info("%s: FAILED", self.action)
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info(
                "user created in db: %s", user_db
            )

    def drop_user(self):
        """
        This method is used to delete a user from specified db
        """
        user_db = self.action_mapping.get('db')
        user = self.action_mapping.get('user')
        result = None
        self.logger.info("Deleting the user: %s", user)
        try:
            result = self.mongo_client[user_db].command(self.action, user)
        except mongoError.OperationFailure as error:
            self.logger.info("%s: FAILED", self.action)
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info("Deleted the user: %s", user)

    def grant_roles_to_user(self):
        """
        This method is used to grant roles to specified user
        """
        user_db = self.action_mapping.get("db")
        user = self.action_mapping.get('user')
        roles = self.action_mapping.get('roles')
        result = None
        self.logger.info(
            "Granting roles to user: %s roles: %s", user, json.dumps(
                roles, indent=4)
        )
        try:
            result = self.mongo_client[user_db].command(
                self.action, user, roles=roles
            )
        except mongoError.OperationFailure as error:
            self.logger.info("%s: FAILED", self.action)
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info(
                "Roles granted to user: %s roles: %s",
                user,
                json.dumps(roles, indent=4)
            )

    def revoke_roles_from_user(self):
        """
        This method is used to revoke roles from specified user
        """
        user_db = self.action_mapping.get("db")
        user = self.action_mapping.get('user')
        roles = self.action_mapping.get('roles')
        result = None
        self.logger.info(
            "Revoking roles from user: %s roles: %s",
            user,
            json.dumps(roles, indent=4)
        )
        try:
            result = self.mongo_client[user_db].command(
                self.action, user, roles=roles
            )
        except mongoError.OperationFailure as error:
            self.logger.info("%s: FAILED", self.action)
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info(
                "Roles has been revoked from user: %s roles: %s",
                user,
                json.dumps(roles, indent=4)
            )

    def create_role(self):
        """
        This method is used create new roles with specified privilege in specified db
        """
        database = self.action_mapping.get('db')
        role = self.action_mapping.get('role')
        _privileges = self.action_mapping.get('privileges')
        roles = self.action_mapping.get('roles')
        result = None
        self.logger.info(
            "Creating role: %s in db: %s with privileges: %s",
            role,
            database,
            json.dumps(_privileges, indent=4)
        )
        try:
            result = self.mongo_client[database].command(
                self.action, role, privileges=_privileges, roles=roles,
            )
        except mongoError.OperationFailure as error:
            self.logger.info("%s: FAILED", self.action)
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info(
                "Role: %s created in db: %s", role, database
            )

    def drop_role(self):
        """
        This method is used to delete role for specified db
        """
        database = self.action_mapping.get('db')
        role = self.action_mapping.get('role')
        result = None
        self.logger.info(
            "Dropping role: %s in db: %s", role, database
        )
        try:
            result = self.mongo_client[database].command(
                self.action, role
            )
        except mongoError.OperationFailure as error:
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info(
                "Role: %s is dropped in db: %s", role, database
            )

    def grant_privileges_to_role(self):
        """
        This method is used to grant privileges to specified role in specified db
        """
        database = self.action_mapping.get('db')
        role = self.action_mapping.get('role')
        _privileges = self.action_mapping.get('privileges')
        result = None
        result = None
        self.logger.info(
            "Granting privileges to role: %s in db: %s", role, database
        )
        try:
            result = self.mongo_client[database].command(
                self.action, role, privileges=_privileges
            )
        except mongoError.OperationFailure as error:
            self.logger.info("%s: FAILED", self.action)
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info(
                "Privilege granted to role: %s in db: %s", role, database
            )

    def revoke_privileges_from_role(self):
        """
        This method is used to revoke privileges form specified role in specified db
        """
        database = self.action_mapping.get('db')
        role = self.action_mapping.get('role')
        _privileges = self.action_mapping.get('privileges')
        result = None
        result = None
        self.logger.info(
            "Revoking privileges from role: %s in db: %s", role, database
        )
        try:
            result = self.mongo_client[database].command(
                self.action, role, privileges=_privileges
            )
        except mongoError.OperationFailure as error:
            self.logger.info("%s: FAILED", self.action)
            self.logger.error(error)
            SystemExit(0)
        else:
            self.logger.info(result)
            self.logger.info(
                "Privilege revoked from role: %s in db: %s", role, database
            )


if __name__ == "__main__":
    cls = globals()['MongoAccessControl']
    mac = cls(args.action)
    method_name = re.sub('([A-Z]+)', r'_\1', args.action).lower()
    _method = getattr(mac, method_name)
    _method()
