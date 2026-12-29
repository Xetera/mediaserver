#!/bin/bash

ip route del default || true
ip route add default via 10.8.0.2 mtu 1420
ip -6 route del default || true
ip -6 route add default via fd00:0:0:2::2 mtu 1420

# Start Caddy
caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
