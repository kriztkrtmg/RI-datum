####/scripts/Permission.sh#####

#!/bin/bash
sudo find /opt/codedeploy-agent/deployment-root/ -type f -exec chmod 644 {} \;
sudo find /opt/codedeploy-agent/deployment-root/ -type d -exec chmod 755 {} \;
sudo find /opt/codedeploy-agent/deployment-root/ -type f -name *install*.sh -exec chmod 755 {} \;
sudo find /opt/codedeploy-agent/deployment-root/ -type f -name *deploy*.sh -exec chmod 755 {} \;
sudo find /opt/codedeploy-agent/deployment-root/ -type f -name *backup*.sh -exec chmod 755 {} \;
sudo find /opt/codedeploy-agent/deployment-root/ -type f -name *.py -exec chmod 755 {} \;
sudo chown -R ubuntu:ubuntu /home/ubuntu/datum/
sudo chmod 755 -R /home/ubuntu/datum