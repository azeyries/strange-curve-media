#!/bin/sh
# join the rendered parts and add the sound
for i in 0 1 2 3; do echo "file 'parts/$i.mp4'"; done > parts.txt
ffmpeg -v error -y -f concat -safe 0 -i parts.txt -i mix.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 18 -maxrate 12M -bufsize 24M -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest pisa_3d_test.mp4
rm parts.txt
