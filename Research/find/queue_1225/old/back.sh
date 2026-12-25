cd /home/dev-ai/trellis-test/probe_de2/repo_k
for y in 2010 2009 2008 2007 2006 2005 2004 2003; do
  [ -e ../back.hold ] && { echo hold $y >> ../back.done; exit 0; }
  a=$y-01-01; [ $y = 2003 ] && a=2003-05-05
  nice -n 19 ../../python/bin/python3.11 -u -I -B Scripts/de2_data.py fetch ../raw $a $y-12-31 1 > ../back_$y.out 2>&1
  echo $y exit=$? $(date -u +%FT%TZ) >> ../back.done
  grep -q "ติดกัน 5" ../back_$y.out && exit 1
done
