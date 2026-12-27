source "$KP_ROOT/engine/lib.sh"
mkns q01-cart q01-fraud q01-invoice q01-maps q01-tax
k label ns q01-cart    owner=shop    tier=live --overwrite
k label ns q01-fraud   owner=finance tier=live --overwrite
k label ns q01-invoice owner=finance tier=live --overwrite
k label ns q01-maps    owner=travel  tier=live --overwrite
k label ns q01-tax     owner=finance tier=test --overwrite
