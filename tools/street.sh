# bash tools/street.sh "name=e,n,te,tn,up,fov[,hour[,camera height]];..." : pictures from given ground points (metres east/north of the Empire State Building)
I='globalThis.at=(e,n,te,tn,up,fov,h=14,ht=1.8)=>(globalThis.g=app.tiles.height(e,-n),app.cam.position.set(e,g+ht,-n),app.cam.lookAt(te,g+up,-tn),app.cam.fov=fov,app.cam.updateProjectionMatrix(),app.set({h}))'
L="init=$I"; IFS=';' read -ra A <<< "$1"; for a in "${A[@]}"; do L="$L;${a%%=*}=at(${a#*=})"; done
node tools/colour.mjs fifth "$L"
