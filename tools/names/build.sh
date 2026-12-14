set -e
cd "$(dirname "$0")"
AS="sh4-linux-gnu-as --isa=sh2 -big"
$AS -o subs1_names2.o subs1_names2.s
sh4-linux-gnu-ld -EB -e 0 -Ttext=0x06055700 -o subs1_names2.elf subs1_names2.o
sh4-linux-gnu-objcopy -O binary subs1_names2.elf subs1_names2.bin
sh4-linux-gnu-nm subs1_names2.elf | awk '$3 ~ /^(my_|kprw)/{print}' > subs1_names2.sym
$AS -o disp_names2.o disp_names2.s
sh4-linux-gnu-objcopy -O binary disp_names2.o disp_names2.bin
rm -f *.o *.elf
ls -l *.bin; cat subs1_names2.sym
