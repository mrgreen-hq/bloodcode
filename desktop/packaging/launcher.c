/* Windows GUI launcher. All paths are relative to this executable, never PATH. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wchar.h>

#define LIMIT 32768

static int fail(const wchar_t *reason) {
    MessageBoxW(NULL, reason, L"BloodCode", MB_ICONERROR | MB_OK);
    return 1;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR args, int show) {
    static wchar_t root[LIMIT], java[LIMIT], command[LIMIT];
    DWORD length = GetModuleFileNameW(NULL, root, LIMIT);
    if (!length || length >= LIMIT || !wcsrchr(root, L'\\'))
        return fail(L"Could not locate the BloodCode folder.");
    *wcsrchr(root, L'\\') = L'\0';

    int n = swprintf(java, LIMIT, L"%ls\\runtime\\bin\\javaw.exe", root);
    if (n < 0 || n >= LIMIT)
        return fail(L"The BloodCode folder path is too long.");

    /* Pass the original UTF-16 argument string directly, without a shell. */
    n = swprintf(command, LIMIT, L"\"%ls\" -Djdk.lang.Process.allowAmbiguousCommands=false "
                 L"-jar \"%ls\\BloodCode.jar\" %ls",
                 java, root, args);
    if (n < 0 || n >= LIMIT)
        return fail(L"The command line is too long.");

    STARTUPINFOW startup = {0};
    PROCESS_INFORMATION process;
    startup.cb = sizeof(startup);
    if (!CreateProcessW(java, command, NULL, NULL, FALSE, 0, NULL, NULL,
                        &startup, &process))
        return fail(L"Could not start Java. Extract the complete BloodCode ZIP before launching.");

    CloseHandle(process.hThread);
    DWORD status = 1;
    if (WaitForSingleObject(process.hProcess, INFINITE) == WAIT_OBJECT_0)
        GetExitCodeProcess(process.hProcess, &status);
    CloseHandle(process.hProcess);
    return (int)status;
}
