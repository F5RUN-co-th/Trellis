cd /home/dev-ai/trellis-test/probe_de2/repo_k
nice -n 19 ../../python/bin/python3.11 -u -I -B Scripts/de2_data.py fetch ../raw0310 2003-05-05 2010-12-31 1 > ../fetch.out 2>&1
echo exit=$? > ../fetch.done
