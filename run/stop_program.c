/* The emergency stop's pitch program for OpenFAST, whose own manoeuvre knows only one rate.
   Stands between OpenFAST and its controller library: hands everything through, and from the loss of the grid on replaces the pitch the controller asks for by the program.
   stop_program.txt in the folder of the run: path of the real library / time of the loss, s / switch angle, deg (0: one program) / n, then n times "seconds after the loss, deg/s" (below) / the same (above)
   Built by run/openfast.py:  cc -std=c99 -shared -fPIC -O2 -o libstop.so stop_program.c -ldl */
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
typedef void (*discon)(float *, int *, char *, char *, char *);
static discon real; static double lost, turn, at[2][16], rate[2][16], start; static int n[2], way = -1;
static void stop(const char *why) { fprintf(stderr, "stop_program: %s\n", why); exit(3); }
void DISCON(float *swap, int *fail, char *in, char *out, char *msg) {
  if (!real) {
    char path[1024]; FILE *f = fopen("stop_program.txt", "r"); if (!f || fscanf(f, " %1023[^\n]", path) != 1 || fscanf(f, "%lf %lf", &lost, &turn) != 2) stop("cannot read stop_program.txt");
    for (int w = 0; w < 2; w++) { if (fscanf(f, "%d", &n[w]) != 1 || n[w] < 1 || n[w] > 16) stop("bad program"); for (int i = 0; i < n[w]; i++) if (fscanf(f, "%lf %lf", &at[w][i], &rate[w][i]) != 2) stop("bad program"); }
    fclose(f); void *h = dlopen(path, RTLD_NOW); if (!h || !(real = (discon)dlsym(h, "DISCON"))) stop("no controller library"); }
  real(swap, fail, in, out, msg);
  double t = swap[1] - lost, deg = 57.295779513082321; if (t < -1e-4) return;
  if (way < 0) { start = swap[3] * deg; way = turn > 0 && start >= turn; }
  double p = start; for (int i = 0; i < n[way]; i++) { double a = at[way][i], b = i + 1 < n[way] ? at[way][i + 1] : 1e9; if (t > a) p += rate[way][i] * ((t < b ? t : b) - a); }
  if (p > 90) p = 90;
  for (int b = 41; b < 45; b++) swap[b] = (float)(p / deg);   /* records 42 to 44 blade by blade, 45 all together */
}
