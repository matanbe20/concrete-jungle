# bash tools/street.sh "name=e,n,te,tn,up,fov[,hour[,camera height]];..." ; name=S:e,n,turn,up,fov[,hour] stands on the nearest street and turns from its direction : pictures from given ground points (metres east/north of the Empire State Building)
L="init=0"; IFS=';' read -ra A <<< "$1"; for a in "${A[@]}"; do v=${a#*=}; if [[ $v == S:* ]]; then L="$L;${a%%=*}=st(${v#S:})"; else L="$L;${a%%=*}=at($v)"; fi; done
node tools/colour.mjs fifth "$L"
