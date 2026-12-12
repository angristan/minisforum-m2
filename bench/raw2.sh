set -eu
cd /home/user/m2-data/bench
FIO=$(nix build --no-link --print-out-paths nixpkgs#fio)/bin/fio
E2=$(nix build --no-link --print-out-paths nixpkgs#e2fsprogs.bin)/bin
F=/var/tmp/fio-raw
$FIO --name=fill --filename=$F --size=16G --rw=write --bs=1M --iodepth=32 --ioengine=io_uring --direct=1 --output=/dev/null
sync
$E2/filefrag -v -b4096 $F > filefrag.txt
# Largest extent: physical start block and length (in 4 KiB blocks).
read pb len < <(awk '/^ *[0-9]+:/ { split($4, p, "[.]+"); l=$6; sub(":", "", l); print p[1], l }' filefrag.txt | sort -k2 -n -r | head -1)
pstart=$(( $(cat /sys/class/block/nvme0n1p2/start) * 512 ))
off=$(( pstart + 32768*512 + pb*4096 ))
sz=$(( len*4096 / 1048576 ))M
echo "partition_start=$pstart luks_payload_offset=$((32768*512)) extent_block=$pb extent_blocks=$len raw_offset=$off size=$sz" > raw-extent.txt
cat raw-extent.txt
f(){ $FIO --name=$1 --output-format=json --output=fio-$1.json --ioengine=io_uring --direct=1 --time_based --runtime=30 --ramp_time=5 "${@:2}"; }
f raw2-seqread --filename=/dev/nvme0n1 --readonly --offset=$off --size=$sz --rw=read --bs=1M --iodepth=32 --numjobs=1
f raw2-randread-qd1 --filename=/dev/nvme0n1 --readonly --offset=$off --size=$sz --rw=randread --bs=4k --iodepth=1 --numjobs=1
f raw2-randread-qd32x4 --filename=/dev/nvme0n1 --readonly --offset=$off --size=$sz --rw=randread --bs=4k --iodepth=32 --numjobs=4 --group_reporting
rm -f $F; fstrim / 
echo ok
