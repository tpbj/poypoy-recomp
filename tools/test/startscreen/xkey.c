/* Send real key presses to the X display named by $DISPLAY (XTest), for tests
 * on a private virtual screen (Xvfb). Never run it against a real desktop.
 *
 *   gcc -O1 -o xkey xkey.c -lX11 -lXtst
 *   xkey TOKEN...     Escape | F11 | Down | Return | Alt_L+Return | focus | sleep:MS
 *
 * "focus" gives the keyboard focus to the largest top-level window and moves
 * the pointer into it (there is no window manager on the virtual screen).
 */
#include <X11/Xlib.h>
#include <X11/keysym.h>
#include <X11/extensions/XTest.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void key(Display* d, const char* name, int down) {
    KeySym ks = XStringToKeysym(name);
    if (ks == NoSymbol) { fprintf(stderr, "xkey: unknown key %s\n", name); exit(2); }
    XTestFakeKeyEvent(d, XKeysymToKeycode(d, ks), down, CurrentTime);
    XFlush(d);
}

int main(int argc, char** argv) {
    Display* d = XOpenDisplay(NULL);
    if (!d) { fprintf(stderr, "xkey: no display\n"); return 1; }
    for (int i = 1; i < argc; i++) {
        char* t = argv[i];
        if (!strncmp(t, "sleep:", 6)) { usleep(atoi(t + 6) * 1000); continue; }
        if (!strcmp(t, "focus")) {
            Window root = DefaultRootWindow(d), r, p, *kids = NULL, best = 0; unsigned n = 0; long area = 0;
            XWindowAttributes a, ba; memset(&ba, 0, sizeof ba);
            XQueryTree(d, root, &r, &p, &kids, &n);
            for (unsigned k = 0; k < n; k++)
                if (XGetWindowAttributes(d, kids[k], &a) && a.map_state == IsViewable && (long)a.width * a.height > area) {
                    area = (long)a.width * a.height; best = kids[k]; ba = a;
                }
            if (best) {
                XSetInputFocus(d, best, RevertToPointerRoot, CurrentTime);
                XTestFakeMotionEvent(d, DefaultScreen(d), ba.x + ba.width / 2, ba.y + ba.height / 2, CurrentTime);
                printf("window %dx%d at %d,%d\n", ba.width, ba.height, ba.x, ba.y);
            } else printf("window none\n");
            if (kids) XFree(kids);
            XFlush(d); usleep(200000);
            continue;
        }
        char buf[128]; strncpy(buf, t, sizeof buf - 1); buf[sizeof buf - 1] = 0;
        char* plus = strchr(buf, '+');
        if (plus) { *plus = 0; key(d, buf, 1); usleep(40000); key(d, plus + 1, 1); usleep(80000); key(d, plus + 1, 0); key(d, buf, 0); }
        else { key(d, buf, 1); usleep(80000); key(d, buf, 0); }
        usleep(350000);
    }
    XCloseDisplay(d);
    return 0;
}
