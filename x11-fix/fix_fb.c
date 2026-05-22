/*
 * fix_fb.c — LD_PRELOAD shim for Samsung Galaxy S4 (jflte) X11
 *
 * Problem:
 *   xorg-server 21.1.22 fbdevhw.c calls
 *     readlink("/sys/class/graphics/fb0/device/subsystem", ...)
 *   to decide whether the framebuffer is PCI. On kernel 3.4 the MSM
 *   framebuffer is a virtual device (/devices/virtual/graphics/fb0)
 *   with no /device directory in sysfs, so readlink returns ENOENT
 *   → fbdev probe fails → "no screens found".
 *
 * Fix:
 *   Intercept that specific readlink call and return "/sys/bus/platform"
 *   so fbdevhw sees a non-PCI device and continues normally.
 *
 * Build (on host, for ARMv7 musl — no libc deps):
 *   arm-linux-gnueabihf-gcc \
 *     -shared -fPIC -nostdlib \
 *     -march=armv7-a -mfloat-abi=hard -mfpu=neon \
 *     -Os -Wl,--strip-all -Wl,-z,max-page-size=4096 \
 *     -o fix_fb_readlink.so fix_fb.c \
 *     -Wl,-soname,fix_fb_readlink.so
 *
 * Deploy:
 *   scp fix_fb_readlink.so user@172.16.42.1:/usr/local/lib/
 *
 * Usage:
 *   LD_PRELOAD=/usr/local/lib/fix_fb_readlink.so startx ...
 *   (see on-device/xsession-start for the full invocation)
 *
 * Note: must run as root (ruid == euid == 0) so the dynamic linker
 * does not strip LD_PRELOAD when Xorg.wrap (setuid) execs real Xorg.
 */

#include <sys/syscall.h>
#include <asm/unistd.h>

typedef long ssize_t;
typedef unsigned long size_t;

extern long syscall(long number, ...);

static int _has(const char *h, const char *n) {
    if (!h || !n) return 0;
    size_t nl = 0;
    while (n[nl]) nl++;
    if (nl == 0) return 1;
    for (; *h; h++) {
        size_t i = 0;
        while (i < nl && h[i] == n[i]) i++;
        if (i == nl) return 1;
    }
    return 0;
}

ssize_t readlink(const char *pathname, char *buf, size_t bufsiz)
    __attribute__((visibility("default")));

ssize_t readlink(const char *pathname, char *buf, size_t bufsiz) {
    if (pathname &&
        _has(pathname, "/graphics/fb") &&
        _has(pathname, "device/subsystem")) {
        /* fake a platform (non-PCI) subsystem path */
        const char *fake = "/sys/bus/platform";
        size_t n = 0, i;
        while (fake[n]) n++;
        if (n > bufsiz) n = bufsiz;
        for (i = 0; i < n; i++) buf[i] = fake[i];
        return (ssize_t)n;
    }
    return (ssize_t)syscall(SYS_readlink, pathname, buf, bufsiz);
}
