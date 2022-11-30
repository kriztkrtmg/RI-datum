#!/bin/bash

echo "Running Migartion..."
python pl_schema_generator.py -l HOME -q -c
echo "Migration Complete"