#!/run/current-system/sw/bin/bash
set -u
cd /home/user/m2-data/bench
F=/var/tmp/fio-test
f(){ /nix/store/0xb625g8hsgd7cqbbzg53rfzvsx9nnvg-fio-3.42/bin/fio --name=$1 --output-format=json --output=fio-$1.json --ioengine=io_uring --direct=1 --time_based --runtime=30 --ramp_time=5 "${@:2}"; }
f nowq-seqread  --filename=$F --size=16G --rw=read --bs=1M --iodepth=32 --numjobs=1
f nowq-seqwrite --filename=$F --size=16G --rw=write --bs=1M --iodepth=32 --numjobs=1
f nowq-randread-qd1  --filename=$F --size=16G --rw=randread --bs=4k --iodepth=1 --numjobs=1
f nowq-randread-qd32x4 --filename=$F --size=16G --rw=randread --bs=4k --iodepth=32 --numjobs=4 --group_reporting
f nowq-randwrite-qd1 --filename=$F --size=16G --rw=randwrite --bs=4k --iodepth=1 --numjobs=1
f nowq-randwrite-qd32x4 --filename=$F --size=16G --rw=randwrite --bs=4k --iodepth=32 --numjobs=4 --group_reporting
sync
# Raw reads over the blocks that hold the test file (ciphertext of real data)
pstart=$(( $(cat /sys/class/block/nvme0n1p2/start) * 512 ))
/nix/store/0n220bmxz80b84y1dgpwasranhlbp06j-e2fsprogs-1.47.4-bin/bin/filefrag -v -b4096 $F > filefrag.txt
ext=$(awk "/^ *[0-9]+:/ {gsub(/\\.\\./,\" \"); print \$4, \$6}" filefrag.txt | sort -k2 -n -r | head -1)
pb=$(echo $ext | cut -d\" \" -f1); len=$(echo $ext | cut -d\" \" -f2)
off=$(( pstart + 32768*512 + pb*4096 )); sz=$(( len*4096 / 1048576 ))M
echo "partition_start=$pstart extent_block=$pb extent_blocks=$len raw_offset=$off size=$sz" > raw-extent.txt
f raw2-seqread --filename=/dev/nvme0n1 --readonly --offset=$off --size=$sz --rw=read --bs=1M --iodepth=32 --numjobs=1
f raw2-randread-qd1 --filename=/dev/nvme0n1 --readonly --offset=$off --size=$sz --rw=randread --bs=4k --iodepth=1 --numjobs=1
f raw2-randread-qd32x4 --filename=/dev/nvme0n1 --readonly --offset=$off --size=$sz --rw=randread --bs=4k --iodepth=32 --numjobs=4 --group_reporting
rm -f $F; fstrim -v / > fstrim2.txt 2>&1
# DRAM bandwidth
for n in 1 2 4 8 16; do /nix/store/p6vmykc7d1klwb2zhybydq843i1mcwkz-stress-ng-0.22.02/bin/stress-ng --stream $n --timeout 20 --metrics -v > stream-$n.txt 2>&1; done
# sysbench pinned
echo "cpu,events_s" > sysbench-pinned.csv
for c in 0 4 12; do v=$(taskset -c $c /nix/store/3pzrc45xl2pd5zjf3mpq115m4agq09sl-sysbench-1.0.20/bin/sysbench cpu --threads=1 --time=15 --cpu-max-prime=20000 run | awk "/events per second/{print \$4}"); echo "$c,$v" >> sysbench-pinned.csv; done
echo done > DONE3
