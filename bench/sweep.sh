#!/usr/bin/env bash
set -u
r=/sys/class/powercap/intel-rapl:0
restore() { echo 45000000 > $r/constraint_0_power_limit_uw; echo 60000000 > $r/constraint_1_power_limit_uw; }
trap restore EXIT
out=/tmp/sweep.csv
echo "limit_w,bogo_ops_s,pkg_w,temp_avg_c,temp_max_c,mhz_avg" > $out
for L in 15 20 25 30 35 40 45; do
  echo $((L*1000000)) > $r/constraint_0_power_limit_uw
  echo $((L*1000000)) > $r/constraint_1_power_limit_uw
  [ $L = 45 ] && echo 60000000 > $r/constraint_1_power_limit_uw
  /nix/store/p6vmykc7d1klwb2zhybydq843i1mcwkz-stress-ng-0.22.02/bin/stress-ng --cpu 0 --cpu-method matrixprod --timeout 60 -q >/dev/null 2>&1
  e0=$(cat $r/energy_uj); t0=$(date +%s.%N)
  ( n=0; s=0; m=0; f=0; while sleep 2; do t=$(cat /sys/class/hwmon/hwmon2/temp1_input); s=$((s+t)); n=$((n+1)); [ $t -gt $m ] && m=$t; c=$(awk "{s+=\$1} END {printf \"%d\", s/NR/1000}" /sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq); f=$((f+c)); echo "$((s/n)) $m $((f/n))" > /tmp/sweep.temps; done ) &
  mon=$!
  $(grep -o "/nix/store/[^ ]*stress-ng" /tmp/sweep.sh | head -1) --cpu 0 --cpu-method matrixprod --timeout 60 --metrics-brief > /tmp/sng-$L.txt 2>&1; ops=x
  e1=$(cat $r/energy_uj); t1=$(date +%s.%N)
  kill $mon; read ta tm fa < /tmp/sweep.temps
  w=$(awk "BEGIN{printf \"%.1f\", ($e1-$e0)/1e6/($t1-$t0)}")
  echo "$L,$ops,$w,$((ta/1000)),$((tm/1000)),$fa" >> $out
done
