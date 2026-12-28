#!/bin/bash

check_certificate() {
    local domain=$1 tls_output expiry expiry_epoch now remaining days
    local verified=false
    local -a proxy_args

    if [[ $domain == home-assistant.tailscale.bnowakowski.pl ]]; then
        proxy_args=(--proxy socks5://127.0.0.1:1055 --noproxy '')
        if tls_output=$(curl -q -sS --max-time 6 --head --output /dev/null \
            --write-out '%{certs}' "${proxy_args[@]}" "https://$domain/" 2>/dev/null); then
            verified=true
        else
            # Read the expiry for diagnostics even when certificate validation fails.
            tls_output=$(curl -q -ksS --max-time 6 --head --output /dev/null \
                --write-out '%{certs}' "${proxy_args[@]}" "https://$domain/" 2>/dev/null)
        fi
    elif tls_output=$(timeout 8s openssl s_client -connect "$domain:443" \
        -servername "$domain" -verify_hostname "$domain" </dev/null 2>/dev/null) &&
        [[ $tls_output == *'Verify return code: 0 (ok)'* ]]; then
        verified=true
    fi

    # curl can prefix the first PEM header with its Cert: field label.
    tls_output=${tls_output//Cert:-----BEGIN CERTIFICATE-----/-----BEGIN CERTIFICATE-----}

    if ! expiry=$(openssl x509 -noout -enddate <<< "$tls_output" 2>/dev/null) ||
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
        [[ $verified != true ]]; then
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
