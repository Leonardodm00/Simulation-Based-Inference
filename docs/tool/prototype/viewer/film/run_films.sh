#!/bin/sh
# the five films: frames (30 per second, 1920x1080, JPEG 92) by stepping the page's clock, then H.264 and MPEG-2
M=/home/claude/work/frames_d232/main; O=/home/claude/work/out/opening_video; mkdir -p $O
for p in forest teal rose olive jasmine; do
  F=/tmp/film_frames/$p; rm -rf $F
  flock /tmp/heavy.lock node $M/film/film.js $M/v28k/Main.dc.html $p $F > $M/film/$p.log 2>&1 || { echo "frames $p failed"; continue; }
  flock /tmp/heavy.lock ffmpeg -hide_banner -loglevel error -y -framerate 30 -i $F/%05d.jpg -an -c:v libx264 -pix_fmt yuv420p -crf 18 -preset veryfast -movflags +faststart $O/.tmp_$p.mp4 \
    && mv $O/.tmp_$p.mp4 $O/sbitool_opening_$p.mp4 || echo "mp4 $p failed"
  flock /tmp/heavy.lock ffmpeg -hide_banner -loglevel error -y -framerate 30 -i $F/%05d.jpg -an -c:v mpeg2video -q:v 2 -pix_fmt yuv420p -r 30 $O/.tmp_$p.mpg \
    && mv $O/.tmp_$p.mpg $O/sbitool_opening_$p.mpg || echo "mpg $p failed"
  rm -rf $F; echo "$p done"
done
echo all
