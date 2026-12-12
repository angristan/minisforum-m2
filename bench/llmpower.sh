set -u
cd /home/user/m2-data/bench
LB=$(nix build --no-link --print-out-paths nixpkgs#llama-cpp-vulkan)/bin/llama-bench
export VK_ICD_FILENAMES=$(nix build --no-link --print-out-paths nixpkgs#mesa)/share/vulkan/icd.d/intel_icd.x86_64.json
R=/sys/class/powercap/intel-rapl:0/energy_uj
echo "model,mode,test,pkg_w,tok_s" > llama-power.csv
for mode in cpu gpu; do
  if [ $mode = cpu ]; then a="-ngl 0 -dev none -t 16"; else a="-ngl 99"; fi
  for test in "pp" "tg"; do
    if [ $test = pp ]; then t="-p 512 -n 0"; else t="-p 0 -n 128"; fi
    e0=$(cat $R); t0=$(date +%s.%N)
    ts=$($LB -m /var/tmp/models/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf $t -r 3 $a -o csv 2>/dev/null | tail -1 | awk -F, '{gsub(/"/,""); print $41}')
    e1=$(cat $R); t1=$(date +%s.%N)
    w=$(awk -v a=$e0 -v b=$e1 -v s=$t0 -v t=$t1 'BEGIN{printf "%.1f", (b-a)/1e6/(t-s)}')
    echo "Llama-3.1-8B-Q4_K_M,$mode,$test,$w,$ts" >> llama-power.csv
  done
done
cat llama-power.csv
