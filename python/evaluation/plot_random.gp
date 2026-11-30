set terminal pdf enhanced font "Palatino,11" size 4.5in,3in
set output "plot_random.pdf"

set xlabel "k (number of cycle-SCCs)"
set ylabel "Time (ms)"
set grid
set key top left

set style line 1 lc rgb "#cc0000" lw 4 pt 7 ps 0.5
set style line 2 lc rgb "#0066cc" lw 4 pt 5 ps 0.5

set datafile separator ","

plot "bench_random.csv" every ::1 using 1:8 with linespoints ls 1 title "Witness enumeration", \
     "bench_random.csv" every ::1 using 1:13 with linespoints ls 2 title "SCC-based"
