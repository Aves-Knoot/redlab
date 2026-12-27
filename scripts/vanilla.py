"""Batch capture with the official server and the exact harness pinned by Cargo."""
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(os.environ.get("REDLAB_CACHE", ROOT / ".cache")).resolve()
SERVER = "https://piston-data.mojang.com/v1/objects/33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c/server.jar"
DIGEST = "d052f14d7a173734fba553711e5b570162e2f2a313267ee31a21b975a679be64"


def prepare(cache):
    cache.mkdir(exist_ok=True, parents=True)
    jar = cache / "server-26.3.jar"
    if not jar.exists():
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            download = Path(tmp) / "download"
            subprocess.run(["curl", "-fsSL", "--retry", "2", SERVER, "-o", download], check=True)
            if sha256(download.read_bytes()).hexdigest() != DIGEST:
                raise ValueError("Server checksum mismatch")
            download.replace(jar)
    if sha256(jar.read_bytes()).hexdigest() != DIGEST:
        raise ValueError(f"Server checksum mismatch. Inspect {jar}")
    meta = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--offline", "--locked", "--format-version", "1",
         "--filter-platform", subprocess.check_output(["rustc", "-vV"], text=True).split("host: ")[1].split()[0]],
        cwd=ROOT))
    engine = next(p for p in meta["packages"] if p["name"] == "tickwright-engine")
    harness = Path(engine["manifest_path"]).parents[2] / "harness"
    # Never unpack over a live JVM. Publish the complete classpath atomically.
    revision = engine["source"].split("#")[-1]
    dest = cache / f"driver-{DIGEST[:12]}-{revision}"
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            build = Path(tmp) / "build"
            build.mkdir()
            compile_driver(build, jar, harness)
            try:
                build.rename(dest)
            except OSError:
                if not dest.is_dir():
                    raise
    agent = dest / "agent.jar"
    libraries = sorted((dest / "META-INF").rglob("*.jar"))
    return agent, os.pathsep.join(map(str, [dest / "driver", agent, *libraries]))


def compile_driver(cache, jar, harness):
    jars = []
    with zipfile.ZipFile(jar) as bundle:
        for name in bundle.namelist():
            if name.endswith(".jar") and name.startswith(("META-INF/versions/", "META-INF/libraries/")):
                jars.append(bundle.extract(name, cache))
    agent = cache / "agent.jar"
    manifest = cache / "agent.mf"
    manifest.write_text("Premain-Class: tickwright.harness.agent.Agent\n")
    subprocess.run(["javac", "-J-XX:ActiveProcessorCount=2", "-d", cache / "hooks", *sorted((harness / "agent").rglob("*.java"))], check=True)
    subprocess.run(["jar", "--create", "--file", agent, "--manifest", manifest,
                    "-C", cache / "hooks", "."], check=True)
    cp = os.pathsep.join([str(agent), *jars])
    subprocess.run(["javac", "-J-XX:ActiveProcessorCount=2", "-nowarn", "-cp", cp, "-d", cache / "driver",
                    *sorted((harness / "src").rglob("*.java"))], check=True)



def limits():
    cpu = int(os.environ.get("REDLAB_JAVA_CPUS", "4"))
    heap = int(os.environ.get("REDLAB_JAVA_HEAP_MIB", "2048"))
    if not (1 <= cpu <= 64 and 1024 <= heap <= 32768):
        raise ValueError("Use 1 to 64 processors and 1024 to 32768 MiB per JVM")
    return [f"-Xmx{heap}m", f"-XX:ActiveProcessorCount={cpu}", "-XX:TieredStopAtLevel=1"]


def capture(run):
    agent, cp = prepare(CACHE)
    out = run / "vanilla"
    out.mkdir()
    with tempfile.TemporaryDirectory() as tmp, (run / "capture.log").open("w") as log:
        subprocess.run(["java", *limits(), "-Djava.awt.headless=true",
                        f"-javaagent:{agent}", "-cp", cp, "tickwright.harness.Capture",
                        "--fixtures", run / "fixtures", "--out", out, "--universe", Path(tmp) / "world"],
                       cwd=tmp, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=600)


if __name__ == "__main__":
    if sys.argv[1] == "--prepare":
        prepare(CACHE)
    else:
        try:
            capture(Path(sys.argv[1]).resolve())
        except subprocess.TimeoutExpired:
            sys.exit("timeout during GameTest capture")
