#!/bin/bash

#Check if python package is already present
package_exist(){
    package=$1
    if pip freeze | grep $package=; then
        echo "$package found, skipping install"
    else
        echo "$package not found"
        echo "Installing $package"
        python -m pip install $package
    fi
}

echo "Installing Python Dependencies..."
while read package
do
    package_exist $package
done < requirements.txt

echo "Python Dependencies are Installed"

echo "Running Migartion..."
python pl_schema_generator.py -l HOME -q -c
echo "Migration Complete"