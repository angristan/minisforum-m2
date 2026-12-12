#!/run/current-system/sw/bin/bash
set -u
cd /home/user/m2-data/bench
R=/sys/class/powercap/intel-rapl:0
T=/sys/class/hwmon/hwmon2/temp1_input
pw() { local e0 e1; e0=$(cat $R/energy_uj); sleep $1; e1=$(cat $R/energy_uj); awk -v a=$e0 -v b=$e1 -v s=$1 "BEGIN{printf \"%.2f\", (b-a)/1e6/s}"; }
sleep 30
echo "idle_pkg_w,$(pw 60)" > idle.csv
for c in 0 4 12; do taskset -c $c /nix/store/avf5xgfhpd761hj4r3ixdj3z2zmy4jkg-7zz-26.04/bin/7zz b -mmt1 > 7z-st-cpu$c.txt 2>&1; done
/nix/store/avf5xgfhpd761hj4r3ixdj3z2zmy4jkg-7zz-26.04/bin/7zz b > 7z-mt.txt 2>&1
for c in "0-3" "4-11" "12-15"; do taskset -c $c /nix/store/avf5xgfhpd761hj4r3ixdj3z2zmy4jkg-7zz-26.04/bin/7zz b -mmt$(( $(echo $c | cut -d- -f2) - $(echo $c | cut -d- -f1) + 1 )) > 7z-cluster-$c.txt 2>&1; done
echo "threads,events_s" > scaling.csv
for n in 1 2 3 4 6 8 10 12 14 16; do sleep 10; v=$(/nix/store/3pzrc45xl2pd5zjf3mpq115m4agq09sl-sysbench-1.0.20/bin/sysbench cpu --threads=$n --time=20 --cpu-max-prime=20000 run | awk "/events per second/{print \$4}"); echo "$n,$v" >> scaling.csv; done
sleep 60
echo "t_s,pkg_w,temp_c,mhz_p,mhz_e,mhz_lpe" > trace.csv
( /nix/store/p6vmykc7d1klwb2zhybydq843i1mcwkz-stress-ng-0.22.02/bin/stress-ng --cpu 0 --cpu-method matrixprod --timeout 180 -q >/dev/null 2>&1 & )
e0=$(cat $R/energy_uj)
for t in $(seq 1 200); do sleep 1; e1=$(cat $R/energy_uj); w=$(awk -v a=$e0 -v b=$e1 "BEGIN{printf \"%.1f\", (b-a)/1e6}"); e0=$e1; f0=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq); f4=$(cat /sys/devices/system/cpu/cpu4/cpufreq/scaling_cur_freq); f12=$(cat /sys/devices/system/cpu/cpu12/cpufreq/scaling_cur_freq); echo "$t,$w,$(($(cat $T)/1000)),$((f0/1000)),$((f4/1000)),$((f12/1000))" >> trace.csv; done
echo done > DONE
