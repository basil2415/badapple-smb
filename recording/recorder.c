/* Preloaded into Mesen: starts and stops its sound recorder when the Lua script asks. */
#include <dlfcn.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static void touch(const char *base, const char *end) {
    char p[4096]; snprintf(p, sizeof p, "%s.%s", base, end); fclose(fopen(p, "w"));
}
static int exists(const char *base, const char *end) {
    char p[4096]; snprintf(p, sizeof p, "%s.%s", base, end); return access(p, F_OK) == 0;
}
static void *watch(void *unused) {
    char *wav = getenv("BA_WAVE"), lib[4096];
    snprintf(lib, sizeof lib, "%s/Mesen2/MesenCore.so", getenv("HOME"));
    while (!exists(wav, "go")) usleep(1000);
    void *core = dlopen(lib, RTLD_NOW | RTLD_NOLOAD);
    if (!core) { fprintf(stderr, "wave: core not loaded: %s\n", dlerror()); return 0; }
    ((void (*)(char *))dlsym(core, "WaveRecord"))(wav);
    touch(wav, "started");
    while (!exists(wav, "stop")) usleep(1000);
    ((void (*)(void))dlsym(core, "WaveStop"))();
    touch(wav, "stopped");
    return 0;
}
__attribute__((constructor)) static void start(void) {
    pthread_t t;
    if (getenv("BA_WAVE")) pthread_create(&t, 0, watch, 0);
}
