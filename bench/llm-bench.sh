#!/run/current-system/sw/bin/bash
cd /home/user/m2-data/bench
LB=/nix/store/fprg86kpv4hi298ir0h5mbjkhlkfa9cw-llama-cpp-1.0.0/bin/llama-bench
export VK_ICD_FILENAMES=/nix/store/m4sfn2nbwhaq95dvvnsymqwyjmvmax6l-mesa-26.3.1/share/vulkan/icd.d/intel_icd.x86_64.json
R=/sys/class/powercap/intel-rapl:0/energy_uj
for m in Llama-3.2-3B-Instruct-Q4_K_M Meta-Llama-3.1-8B-Instruct-Q4_K_M; do
  for mode in cpu gpu; do
    if [ $mode = cpu ]; then a="-ngl 0 -dev none -t 16"; else a="-ngl 99"; fi
    e0=$(cat $R); t0=$(date +%s.%N)
    $LB -m /var/tmp/models/$m.gguf -p 512 -n 128 -r 3 $a -o csv > llama-$m-$mode.csv 2> llama-$m-$mode.err
    e1=$(cat $R); t1=$(date +%s.%N)
    echo "$m,$mode,$(awk -v a=$e0 -v b=$e1 -v s=$t0 -v t=$t1 "BEGIN{printf \\"%.1f\\", (b-a)/1e6/(t-s)}")" >> llama-power.csv
  done
done
echo done > DONE4
