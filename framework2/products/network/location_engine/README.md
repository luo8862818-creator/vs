(any) PS C:\Users\wuchengping> 
clear;ssh root@192.168.3.80 -t 'cd /home/wuchengping && exec bash'

clear;rm -rdf vs/;git clone https://codeup.aliyun.com/61fd515f9d9cd9dd5cd934c3/wucp/vs.git
clear;rm -rdf vs/;git clone https://codeup.aliyun.com/61fd515f9d9cd9dd5cd934c3/Automated_testing/vs.git

cd .\repo\att\vs\
clear; python -B -m pytest -k 'engine and fw'
