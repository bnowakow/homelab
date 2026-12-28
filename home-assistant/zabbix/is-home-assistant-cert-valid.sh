#!/bin/bash

check_certificate() {
    local domain=$1 tls_output expiry expiry_epoch now remaining days

    if ! tls_output=$(timeout 8s openssl s_client -connect "$domain:443" \
        -servername "$domain" -verify_hostname "$domain" </dev/null 2>/dev/null) ||
        ! expiry=$(openssl x509 -noout -enddate <<< "$tls_output" 2>/dev/null) ||
        ! expiry_epoch=$(date -u -d "${expiry#notAfter=}" +%s 2>/dev/null); then
        printf ',%s=unavailable' "$domain"
        return
    fi

    now=$(date +%s)
    remaining=$((expiry_epoch - now))
    days=$((remaining / 86400))
    if (( remaining < 0 && remaining % 86400 != 0 )); then
        days=$((days - 1))
    fi

    if (( remaining <= 14 * 86400 )) ||
        [[ $tls_output != *'Verify return code: 0 (ok)'* ]]; then
        printf ',%s=%s' "$domain" "$days"
    fi
}

failures=$(check_certificate home-assistant.localdomain.bnowakowski.pl)
failures+=$(check_certificate home-assistant.tailscale.bnowakowski.pl)

if [[ -z $failures ]]; then
    echo true
else
    printf 'false%s\n' "$failures"
fi
