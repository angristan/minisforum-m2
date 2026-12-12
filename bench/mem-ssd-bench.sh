#!/run/current-system/sw/bin/bash
set -u
B=/home/user/m2-data/bench
while [ ! -f $B/DONE ]; do sleep 10; done
cd $B; sleep 30
# RAM
taskset -c 0 /nix/store/g474ha3aln73afrn7mb3kc1fnzjnq12d-tinymembench-0.4.9-unstable-2017-02-15/bin/tinymembench > tinymembench-pcore.txt 2>&1
taskset -c 4 /nix/store/g474ha3aln73afrn7mb3kc1fnzjnq12d-tinymembench-0.4.9-unstable-2017-02-15/bin/tinymembench > tinymembench-ecore.txt 2>&1
echo "op,threads,mib_s" > mem-bw.csv
for op in read write; do for n in 1 4 8 16; do v=$(/nix/store/3pzrc45xl2pd5zjf3mpq115m4agq09sl-sysbench-1.0.20/bin/sysbench memory --threads=$n --memory-block-size=1M --memory-total-size=400G --memory-oper=$op --time=15 run | grep -oE "[0-9.]+ MiB/sec" | cut -d" " -f1); echo "$op,$n,$v" >> mem-bw.csv; done; done
# SSD
cryptsetup benchmark > cryptsetup-bench.txt 2>&1
F=/var/tmp/fio-test
f(){ /nix/store/0xb625g8hsgd7cqbbzg53rfzvsx9nnvg-fio-3.42/bin/fio --name=$1 --output-format=json --output=fio-$1.json --ioengine=io_uring --direct=1 --time_based --runtime=30 --ramp_time=5 "${@:2}"; }
f luks-seqread  --filename=$F --size=16G --rw=read --bs=1M --iodepth=32 --numjobs=1
f luks-seqwrite --filename=$F --size=16G --rw=write --bs=1M --iodepth=32 --numjobs=1
f luks-randread-qd1  --filename=$F --size=16G --rw=randread --bs=4k --iodepth=1 --numjobs=1
f luks-randread-qd32x4 --filename=$F --size=16G --rw=randread --bs=4k --iodepth=32 --numjobs=4 --group_reporting
f luks-randwrite-qd1 --filename=$F --size=16G --rw=randwrite --bs=4k --iodepth=1 --numjobs=1
f luks-randwrite-qd32x4 --filename=$F --size=16G --rw=randwrite --bs=4k --iodepth=32 --numjobs=4 --group_reporting
# Raw device, read-only
f raw-seqread  --filename=/dev/nvme0n1 --readonly --size=200G --offset=100G --rw=read --bs=1M --iodepth=32 --numjobs=1
f raw-randread-qd1 --filename=/dev/nvme0n1 --readonly --size=200G --offset=100G --rw=randread --bs=4k --iodepth=1 --numjobs=1
f raw-randread-qd32x4 --filename=/dev/nvme0n1 --readonly --size=200G --offset=100G --rw=randread --bs=4k --iodepth=32 --numjobs=4 --group_reporting
rm -f $F
# Sustained write: SLC cache exhaustion, 1 s bandwidth log, max 10 min or 250 GB
sleep 60
/nix/store/0xb625g8hsgd7cqbbzg53rfzvsx9nnvg-fio-3.42/bin/fio --name=sustained --filename=/var/tmp/fio-sustained --size=250G --rw=write --bs=1M --iodepth=32 --ioengine=io_uring --direct=1 --runtime=600 --write_bw_log=sustained --log_avg_msec=1000 --output-format=json --output=fio-sustained.json
rm -f /var/tmp/fio-sustained
fstrim -v / > fstrim.txt 2>&1
echo done > DONE2
