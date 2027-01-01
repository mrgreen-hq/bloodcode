"""Build the portable application with a JDK, without a dependency resolver."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "build"
APP = TARGET / "desktop"
DEPS = {
    "com/fifesoft/rsyntaxtextarea/3.6.0/rsyntaxtextarea-3.6.0.jar":
        "bf00ec1015798edd433c3dfadf0c34a12a395b8c010f8f9fd8ec6ff4f44eb94c",
    "com/google/code/gson/gson/2.13.2/gson-2.13.2.jar":
        "dd0ce1b55a3ed2080cb70f9c655850cda86c206862310009dcb5e5c95265a5e0",
    "com/formdev/flatlaf/3.6.2/flatlaf-3.6.2.jar":
        "32c79dee6d51341a3f8603598415841b4461fe535de2c34bcc8ee40e91e72267",
    "com/google/errorprone/error_prone_annotations/2.41.0/error_prone_annotations-2.41.0.jar":
        "a56e782b5b50811ac204073a355a21d915a2107fce13ec711331ad036f660fcc",
}


def dependencies(offline):
    cache = TARGET / "deps"
    cache.mkdir(exist_ok=True)
    for path, digest in DEPS.items():
        dep = cache / Path(path).name
        if not offline and not dep.exists():
            with urllib.request.urlopen("https://repo.maven.apache.org/maven2/" + path, timeout=45) as src:
                data = src.read(4_000_000)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Invalid download: " + path)
            dep.write_bytes(data)
        if hashlib.sha256(dep.read_bytes()).hexdigest() != digest:
            raise ValueError("Invalid dependency: " + path)
        shutil.copy(dep, APP / "lib")
        for prefix, filename in [("flatlaf", "Apache-2.0.txt"), ("rsyntax", "RSyntaxTextArea.txt")]:
            if dep.name.startswith(prefix):
                with zipfile.ZipFile(dep) as jar:
                    (APP / "licenses" / filename).write_bytes(jar.read("META-INF/LICENSE"))
    for filename in ["LICENSE", "THIRD_PARTY_NOTICES.md"]:
        shutil.copy(ROOT / filename, APP / "licenses")


def run(*args):
    subprocess.run(args, check=True, cwd=ROOT)


def compile_java(source, output, cp):
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    sources = sorted((ROOT / "desktop" / source).rglob("*.java"))
    run("javac", "--release", "21", "-encoding", "UTF-8", "-Xlint:all", "-Werror",
        "-d", output, "-cp", cp, *sources)
    return sources


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="Use verified build/deps only")
    parser.add_argument("--test", action="store_true", help="Run tests and launch the packaged UI")
    args = parser.parse_args()
    if APP.exists():
        shutil.rmtree(APP)
    (APP / "lib").mkdir(parents=True)
    (APP / "licenses").mkdir()
    dependencies(args.offline)
    version = (ROOT / "VERSION").read_text().strip()
    classes = TARGET / "classes"
    compile_java("src", classes, str(APP / "lib" / "*"))
    libs = " ".join("lib/" + Path(path).name for path in DEPS)
    manifest = TARGET / "manifest.mf"
    manifest.write_text(f"Main-Class: bloodcode.BloodCode\nImplementation-Version: {version}\n"
                        f"Class-Path: {libs}\n\n", encoding="ascii")
    jar = APP / "BloodCode.jar"
    run("jar", "--create", "--file", jar, "--manifest", manifest,
        "-C", classes, ".", "-C", ROOT / "desktop/resources", ".")
    if args.test:
        tests = TARGET / "tests"
        for test in compile_java("test", tests, str(jar)):
            if test.name.endswith("Test.java"):
                run("java", "-ea", "-cp", str(tests) + os.pathsep + str(jar), "bloodcode." + test.stem)
        run("java", "-jar", jar, "--smoke-test")
        run(sys.executable, "-B", "scripts/security.py", "--profile", "desktop")


if __name__ == "__main__":
    main()
