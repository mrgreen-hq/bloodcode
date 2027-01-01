// All application decisions live in Blood. This file only loads the Tk ABI,
// marshals UTF-8 values as data and evaluates the embedded, fixed UI program.
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "view.h"

static char path[131072];
#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
static HMODULE tcl, tk;
#define symbol(module, name) GetProcAddress(module, name)
static wchar_t exe[32768];
const char *bc_path(void) {
    DWORD n = GetModuleFileNameW(NULL, exe, 32768);
    if (!n || n >= 32768 || !WideCharToMultiByte(CP_UTF8,0,exe,-1,path,sizeof path,NULL,NULL)) return "";
    return path;
}

static int load_libs(void) {
    if (!*bc_path()) return 0;
    wchar_t *tail = wcsrchr(exe,L'\\');
    if (!tail || tail-exe > 32720) return 0;
    ++tail;
    wcscpy(tail,L"tcl86t.dll");
    tcl = LoadLibraryExW(exe,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    wcscpy(tail,L"tk86t.dll");
    tk = LoadLibraryExW(exe,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    wcscpy(tail,L"lib\\tcl8.6");
    SetEnvironmentVariableW(L"TCL_LIBRARY",exe);
    wcscpy(tail,L"lib\\tk8.6");
    SetEnvironmentVariableW(L"TK_LIBRARY",exe);
    SetEnvironmentVariableW(L"TCLLIBPATH",NULL);
    return tcl && tk;
}
#else
#include <dlfcn.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
static void *tcl, *tk;
#define symbol(module, name) dlsym(module, name)
const char *bc_path(void) {
#ifdef __APPLE__
    uint32_t n = sizeof path;
    if (_NSGetExecutablePath(path,&n)) return "";
#else
    ssize_t n = readlink("/proc/self/exe",path,sizeof path - 1);
    if (n < 1 || n >= sizeof path - 1) return "";
    path[n] = 0;
#endif
    return path;
}

static int load_libs(void) {
    unsetenv("TCLLIBPATH");
    unsetenv("TCL_LIBRARY");
    unsetenv("TK_LIBRARY");
#ifdef __APPLE__
    // Optional development build only. macOS ships AppKit, not Tk 8.5.
    tcl = dlopen("/opt/homebrew/opt/tcl-tk@8/lib/libtcl8.6.dylib", RTLD_NOW|RTLD_GLOBAL);
    tk = dlopen("/opt/homebrew/opt/tcl-tk@8/lib/libtk8.6.dylib", RTLD_NOW|RTLD_GLOBAL);
#else
    tcl = dlopen("libtcl8.6.so", RTLD_NOW|RTLD_GLOBAL);
    tk = dlopen("libtk8.6.so", RTLD_NOW|RTLD_GLOBAL);
#endif
    return tcl && tk;
}
#endif

// Public Tcl 8.x DString ABI. Tcl uses modified UTF-8 internally.
typedef struct { char *string; int length, space; char data[200]; } DString;
typedef void Interp;
static Interp *app;
static void *utf;
static DString result;
static void (*find_executable)(const char *);
static Interp *(*create_interp)(void);
static int (*init_tcl)(Interp *), (*init_tk)(Interp *);
static int (*evaluate)(Interp *, const char *, int, int);
static const char *(*set_var)(Interp *,const char *,const char *,const char *,int);
static const char *(*get_result)(Interp *);
static void *(*encoding)(Interp *,const char *);
static char *(*to_tcl)(void *,const char *,int,DString *);
static char *(*from_tcl)(void *,const char *,int,DString *);
static void (*release)(DString *);
static void (*destroy)(Interp *);
static void (*free_enc)(void *);

#define LOAD(fn,module,name) do { \
    *(void **)(&fn) = (void *)symbol(module,name); if (!fn) return 0; \
} while(0)

int32_t bc_start(void) {
    if (!load_libs()) return 0;
    LOAD(find_executable,tcl,"Tcl_FindExecutable");
    LOAD(create_interp,tcl,"Tcl_CreateInterp");
    LOAD(init_tcl,tcl,"Tcl_Init");
    LOAD(init_tk,tk,"Tk_Init");
    LOAD(evaluate,tcl,"Tcl_EvalEx");
    LOAD(set_var,tcl,"Tcl_SetVar2");
    LOAD(get_result,tcl,"Tcl_GetStringResult");
    LOAD(encoding,tcl,"Tcl_GetEncoding");
    LOAD(to_tcl,tcl,"Tcl_ExternalToUtfDString");
    LOAD(from_tcl,tcl,"Tcl_UtfToExternalDString");
    LOAD(release,tcl,"Tcl_DStringFree");
    LOAD(free_enc,tcl,"Tcl_FreeEncoding");
    LOAD(destroy,tcl,"Tcl_DeleteInterp");
    find_executable(bc_path());
    app = create_interp();
    if (!app || init_tcl(app) || init_tk(app)) return 0;
    utf = encoding(app,"utf-8");
    if (!utf) return 0;
    DString view;
    to_tcl(utf,(const char *)bc_view,sizeof bc_view,&view);
    int rc = evaluate(app,view.string,view.length,0);
    release(&view);
    if (rc) fprintf(stderr,"Cannot initialize BloodCode UI: %s\n",get_result(app));
    return rc == 0;
}

static int argument(const char *name,const char *bytes,size_t n) {
    if (n>32*1024*1024 || (n && memchr(bytes,0,n))) return 0;
    DString value;
    to_tcl(utf,n ? bytes : "",(int)n,&value);
    int ok = set_var(app,name,NULL,value.string,0)!=NULL;
    release(&value);
    return ok;
}

// The script argument is a literal from the application. Values never
// become commands or fragments of script, even for hostile filenames.
const char *bc_call(const char *script,const char *a,size_t na,const char *b,size_t nb,
                    const char *c,size_t nc,const char *d,size_t nd) {
    if (result.string) release(&result);
    int ok = argument("bcA",a,na) && argument("bcB",b,nb)
          && argument("bcC",c,nc) && argument("bcD",d,nd);
    if (ok) ok = evaluate(app,script,-1,0)==0;
    if (ok) from_tcl(utf,get_result(app),-1,&result);
    if (!ok) fprintf(stderr,"BloodCode: UI command failed: %s\n",script);
    set_var(app,"bcA",NULL,"",0); set_var(app,"bcB",NULL,"",0);
    set_var(app,"bcC",NULL,"",0); set_var(app,"bcD",NULL,"",0);
    if (!ok || memchr(result.string,0,(size_t)result.length)) return NULL;
    return result.string;
}

void bc_stop(void) {
    if (result.string) release(&result);
    free_enc(utf);
    destroy(app);
}
