#!/bin/bash

echo "Running Migartion..."
python environment_migration.py --destination=qa
echo "Migration Complete"