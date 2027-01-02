#!/usr/bin/env bash
# Mélange la musique du film et de vrais enregistrements (CC0), calés sur les plans.
# Usage : mixer.sh sources/achilles.mp3 sortie.wav
set -euo pipefail
export LC_ALL=C
ici="$(cd "$(dirname "$0")" && pwd)/sources"
F="aformat=sample_rates=48000:channel_layouts=stereo"
# prise <entrée> <début> <durée> <position s> <gain dB> <fondu entrée> <fondu sortie> <filtres>
n=0; G=""; L=""
prise() { local fin; fin=$(awk "BEGIN{print $3-$7}")
  G+="[$1:a]atrim=$2:$(awk "BEGIN{print $2+$3}"),asetpts=PTS-STARTPTS,$F,volume=$5dB,afade=t=in:d=$6,afade=t=out:st=$fin:d=$7,$8,adelay=$(awk "BEGIN{printf \"%d\", $4*1000}"):all=1[p$n];"; L+="[p$n]"; n=$((n+1)); }
CAM=1 PISTE=2 PNEUS=3 SABLE=4 CHOC=5 DEBRIS=6 RESERV=7 VENT=8 EAU=9 PLOUF=10
# Vent : ouverture et final
prise $VENT 36 8 0 14 0.8 1.5 "highpass=f=70"
prise $VENT 46 11 34 9 2 1 "highpass=f=70"
# 1. Camion au loin, qui grossit
prise $CAM 10.5 5.5 1.2 -7 4.5 0.15 "lowpass=f=1100"
# 2. Profil : moteur à pleine charge, pneus, cailloux sous le châssis
prise $CAM 13.5 6.7 6.4 2 0.06 0.15 anull
prise $PNEUS 1 6.7 6.4 -9 0.06 0.15 anull
prise $PISTE 3 6.7 6.4 -5 0.06 0.15 anull
# 3. Roue au ralenti : tout descend en grave
prise $PISTE 12 2.6 13 1 0.1 0.2 "asetrate=26400,aresample=48000"
prise $PNEUS 9 2.6 13 -9 0.1 0.2 "asetrate=24255,aresample=48000"
prise $SABLE 0.2 2.3 13.1 2 0.1 0.3 "asetrate=26400,aresample=48000"
# 4. Élan, décollage (20,7 s), silence du vol, atterrissage (22,28 s)
prise $CAM 15 3.3 17.45 2 0.08 0.2 anull
prise $PNEUS 4 3.3 17.45 -9 0.08 0.12 anull
prise $CAM 16 1.95 20.65 -7 0.1 0.15 "asetrate=57600,aresample=48000"
prise $CHOC 0 2.2 22.26 1 0.002 1.2 "lowpass=f=2600"
prise $DEBRIS 0 1.6 22.28 -3 0.002 0.9 "lowpass=f=5000"
prise $RESERV 9 1.2 22.33 -9 0.01 0.5 anull
# 5. Oued au ralenti : l'eau arrive à 24,45 s (avant) et 24,77 s (arrière)
prise $EAU 20 5.3 22.9 16 0.3 0.6 anull
prise $CAM 14 3 23 -3 0.1 0.25 "asetrate=33600,aresample=48000"
prise $PLOUF 0 2.1 24.42 5 0.002 0.9 "asetrate=36000,aresample=48000"
prise $PLOUF 0 2.1 24.74 3 0.002 0.9 "asetrate=31500,aresample=48000"
prise $SABLE 0.2 2.2 24.6 -1 0.1 0.8 "asetrate=33600,aresample=48000"
# 6. Face caméra
prise $CAM 14 7.9 27.4 2 0.25 0.3 anull
prise $PNEUS 11 7.7 27.4 -8 0.15 0.3 anull
prise $PISTE 20 7 28 -6 0.06 0.3 anull
# 7. Le camion s'éloigne : la prise décroît d'elle-même
prise $CAM 21 9.8 34.9 3 0.2 3 "lowpass=f=5000"
prise $PNEUS 2 7 34.9 -15 0.2 6 "lowpass=f=6000"
ffmpeg -v error -y -i "$1" -i "$ici/406886.mp3" -i "$ici/637192.mp3" -i "$ici/251662.mp3" -i "$ici/859912.mp3" \
  -i "$ici/859154.mp3" -i "$ici/703247.mp3" -i "$ici/698346.mp3" -i "$ici/vent.mp3" -i "$ici/433589.mp3" -i "$ici/442773.mp3" -filter_complex \
  "$G${L}amix=inputs=$n:normalize=0:duration=longest[sfx];[0:a]atrim=4.93:60,asetpts=PTS-STARTPTS,$F,afade=t=in:d=0.6,volume=-3dB[mus];[mus][sfx]amix=inputs=2:normalize=0:duration=longest,atrim=0:49.5,afade=t=out:st=48.6:d=0.9[out]" \
  -map "[out]" -c:a pcm_f32le "$2.tmp.wav"
# Niveau final en gain fixe : pas de pompage, crêtes limitées.
i=$(ffmpeg -hide_banner -nostats -i "$2.tmp.wav" -af ebur128 -f null - 2>&1 | awk '/^ +I:/{v=$2} END{print v}')
ffmpeg -v error -y -i "$2.tmp.wav" -af "volume=$(awk "BEGIN{print -15.5-($i)}")dB,alimiter=limit=0.80:level=0,aresample=48000" -c:a pcm_s16le "$2"
rm "$2.tmp.wav"
