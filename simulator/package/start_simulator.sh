#!/bin/sh
# macOS / Linux: browser mode
cd "$(dirname "$0")"
( command -v xdg-open >/dev/null && xdg-open ThermoFlow2_Simulator.html ) || open ThermoFlow2_Simulator.html
