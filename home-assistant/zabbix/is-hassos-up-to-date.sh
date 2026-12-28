#!/bin/bash

home_assistant_running_in_vagrant=false

cd /mnt/MargokPool/home/sup/code/homelab/home-assistant/zabbix;
source lib/ha-running-in-vagrant-on-in-proxmox.sh

# when we're running ha in supervised or in contenerized we're logging into vm/host and exacuting command against docker container
#os_version_local=$(ssh root@$ssh_host $ssh_port 'docker exec hassio_cli ha info' 2>/dev/null | grep 'hassos:' | sed 's/\"//g' | sed 's/.*\ //')
# when we're running haos on proxmox then we're not logging into VM but into ssh add-on
os_version_local=$(ssh root@$ssh_host $ssh_port 'ha info' 2>/dev/null | grep 'hassos:' | sed 's/\"//g' | sed 's/.*\ //')
# Hardware-specific stable releases may omit the Proxmox VM image.
page=1
while :; do
    if ! releases=$(curl -fsS --max-time 8 \
        "https://api.github.com/repos/home-assistant/operating-system/releases?per_page=30&page=$page" 2>/dev/null) ||
        ! os_version_current=$(jq -r '
            [
                .[]
                | select(.draft == false and .prerelease == false)
                | .assets[].name
                | capture("^haos_ova-(?<version>[0-9]+([.][0-9]+)+)[.]qcow2[.]xz$")
                | .version
            ]
            | sort_by(split(".") | map(tonumber))
            | last // empty
        ' <<< "$releases" 2>/dev/null); then
        echo 'error,github-release-lookup-failed'
        exit 0
    fi

    if [[ -n $os_version_current ]]; then
        break
    fi
    if [[ $(jq length <<< "$releases") -lt 30 ]]; then
        echo 'error,no-stable-ova-qcow2-release'
        exit 0
    fi
    ((page += 1))
done

if [ "$os_version_local" = "$os_version_current" ]; then
    echo true;
else
    echo false,$os_version_local,$os_version_current
fi
