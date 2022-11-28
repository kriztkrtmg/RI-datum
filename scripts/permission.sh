####/scripts/Permission.sh#####

#!/bin/bash
sudo find /opt/codedeploy-agent/ -type f -name *install*.sh -exec chmod 755 {} \;
sudo find /opt/codedeploy-agent/ -type f -name *deploy*.sh -exec chmod 755 {} \;