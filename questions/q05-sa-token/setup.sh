source "$KP_ROOT/engine/lib.sh"
mkns q05-weather
k -n q05-weather create sa sensor-feed
k -n q05-weather create sa forecast
