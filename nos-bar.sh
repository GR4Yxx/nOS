#!/bin/bash
# nOS status bar — wifi · battery · volume · time

while true; do
    # Volume
    vol_raw=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null)
    if echo "$vol_raw" | grep -q MUTED; then
        vol="VOL MUTE"
    else
        vol_pct=$(echo "$vol_raw" | awk '{printf "%d", $2*100}')
        vol="VOL ${vol_pct}%"
    fi

    # Battery
    bat_cap=$(cat /sys/class/power_supply/BAT*/capacity 2>/dev/null | head -1)
    if [ -n "$bat_cap" ]; then
        bat_status=$(cat /sys/class/power_supply/BAT*/status 2>/dev/null | head -1)
        [ "$bat_status" = "Charging" ] && bat_icon="+" || bat_icon=""
        bat="BAT ${bat_icon}${bat_cap}%"
    else
        bat="BAT --"
    fi

    # WiFi
    ssid=$(iwgetid -r 2>/dev/null)
    [ -z "$ssid" ] && ssid="offline"
    wifi="  $ssid"

    # Time
    t=$(date +'%H:%M')

    echo "  $vol    $bat    $wifi    $t"
    sleep 2
done
