#!/usr/bin/env bash
# Previews of a painted day skyline (one whose <id>.json has "daylight": {"painted": true}).
#
#   tools/daypaint/preview.sh <id> <new_day.svg> <outdir>
#
#   <outdir>/before_after.png  the current look (the README sheet docs/img/skylines.png, 14:30, partly cloudy) above
#                              the same card with the new skyline composited in (the text and timeline stay)
#   <outdir>/light.png         the new skyline through the app's DaylightGrade.painted(): sunny, partly, overcast,
#                              low sun and dusk
# Needs rsvg-convert, ImageMagick 7 (magick) and a JDK (or mise with java 21).
set -euo pipefail
ROOT=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
ID=$1; SVG=$(readlink -f "$2"); OUT=$(mkdir -p "$3" && cd "$3" && pwd)
if [[ -z "${JAVA_TOOL+x}" ]]; then J=""; javac -version >/dev/null 2>&1 || J="mise x java@21 --"; else J=$JAVA_TOOL; fi
T=$(mktemp -d /var/tmp/daypaint.XXXXXX); trap 'rm -rf "$T"' EXIT
FONT=/usr/share/fonts/liberation/LiberationSans-Bold.ttf

# ---- before / after on the README card (3 x 4 grid of 522 x 265 cards with 16 px gaps; 1.376 px per dp)
ORDER=(ulm munich stuttgart chicago barcelona blanes malgrat terrassa alcaniz portell fornoles)
idx=-1; for i in "${!ORDER[@]}"; do [[ "${ORDER[$i]}" == "$ID" ]] && idx=$i; done
[[ $idx -ge 0 ]] || { echo "unknown id $ID (not in docs/img/skylines.png)"; exit 1; }
cx=$(( (idx % 3) * 538 )); cy=$(( (idx / 3) * 281 ))
magick "$ROOT/docs/img/skylines.png" -crop 522x265+$cx+$cy +repage -resize 1044x530! "$T/before.png"
S=2.7517   # px per dp at 1044 px wide
rsvg-convert -w 1044 -h 529 "$SVG" -o "$T/new_raw.png"
# the skyline area: under the text block on the left, the whole height between the text and the timeline, down to
# the daily forecast strip (x < 270 dp, y < 149 dp). TALL_X=<dp> moves the left edge of the full-height part (default
# 160) for a landmark that reaches under the temperature text.
px() { python3 -c "print(round($1*$S))"; }
magick -size 1044x530 xc:none -fill white \
  -draw "rectangle 0,$(px 108) $(px 270),$(px 149)" -draw "rectangle $(px ${TALL_X:-160}),$(px 18) $(px 270),$(px 149)" "$T/mask.png"
lab() { magick "$1" -gravity northeast -fill white -undercolor '#000000a0' -font "$FONT" -pointsize 24 -annotate +30+10 " $2 " "$3"; }

# ---- the app's light on it (sunny is also what goes into the after image)
mkdir -p "$T/cls" "$T/light"
$J javac -nowarn -encoding UTF-8 -d "$T/cls" "$ROOT"/src/dev/livingsky/render/*.java "$ROOT/tools/daypaint/PaintedLight.java"
$J java -cp "$T/cls" PaintedLight "$T/new_raw.png" "$T/light"
# sunny, kept transparent where the SVG is: apply the light without a sky by masking with the SVG's own alpha
magick "$T/light/1_sunny.png" \( "$T/new_raw.png" -alpha extract \) -compose CopyOpacity -composite "$T/new_sunny.png"
magick -size 1044x530 xc:none "$T/new_sunny.png" -composite "$T/mask.png" -compose DstIn -composite "$T/layer.png"
magick "$T/before.png" "$T/layer.png" -compose over -composite "$T/after.png"
lab "$T/before.png" "Now" "$T/b.png"; lab "$T/after.png" "New" "$T/a.png"
magick "$T/b.png" "$T/a.png" -background white -splice 0x6 -append "$OUT/before_after.png"

args=()
for f in "$T"/light/*.png; do
  n=$(basename "$f" .png); n=${n#*_}
  args+=( \( "$f" -crop 1044x260+0+200 +repage -resize 520x -gravity northwest -fill white -undercolor '#00000090' -font "$FONT" -pointsize 18 -annotate +6+4 " $n " \) )
done
magick "${args[@]}" -background white -splice 0x4 -append "$OUT/light.png"
echo "preview: $OUT/before_after.png $OUT/light.png"
