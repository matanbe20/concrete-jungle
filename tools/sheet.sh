# sheet.sh a,b,c,d [view] -> shots/sheet.png: up to four street.sh pictures side by side
cd "$(dirname "$0")/.."; PYTHONUTF8=1 uv run --no-sync python - "$1" "${2:-fifth}" <<'P'
import sys; from PIL import Image
o=Image.new('RGB',(1920,1080))
for i,n in enumerate(sys.argv[1].split(',')): o.paste(Image.open(f'shots/col_{sys.argv[2]}_{n}.png').convert('RGB').resize((960,540)),(i%2*960,i//2*540))
o.save('shots/sheet.png')
P
