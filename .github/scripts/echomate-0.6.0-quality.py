from pathlib import Path
import base64
import json
import lzma
import tarfile
import io

ROOT = Path("EchoMate").resolve()
PAYLOAD_DIR = Path(".source/echomate")
PAYLOADS = sorted(PAYLOAD_DIR.glob("echomate-0.6.0-patch-*.b64"))
if len(PAYLOADS) != 6:
    raise SystemExit(f"Expected 6 EchoMate 0.6.0 source payload parts; found {len(PAYLOADS)}")

encoded = "".join(p.read_text(encoding="ascii").strip() for p in PAYLOADS)
raw = lzma.decompress(base64.b64decode(encoded))
with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
    members = archive.getmembers()
    for member in members:
        if not member.isfile():
            raise SystemExit(f"Unexpected non-file source entry: {member.name}")
        rel = Path(member.name)
        if rel.is_absolute() or ".." in rel.parts:
            raise SystemExit(f"Unsafe source path: {member.name}")
        target = (ROOT / rel).resolve()
        if target != ROOT and ROOT not in target.parents:
            raise SystemExit(f"Source path escaped project root: {member.name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        source = archive.extractfile(member)
        if source is None:
            raise SystemExit(f"Cannot read source entry: {member.name}")
        target.write_bytes(source.read())

def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")

build = read("build.gradle")
mods = read("src/main/resources/META-INF/mods.toml")
assert "version = '0.6.0'" in build
assert 'version="0.6.0"' in mods
assert "1.20.1" in build and "47.3.0" in build and "JavaLanguageVersion.of(17)" in build

en = json.loads(read("src/main/resources/assets/echomate/lang/en_us.json"))
th = json.loads(read("src/main/resources/assets/echomate/lang/th_th.json"))
assert set(en) == set(th), f"Localization mismatch: en-only={set(en)-set(th)}, th-only={set(th)-set(en)}"

work = read("src/main/java/dev/echomate/task/Work.java")
gather = read("src/main/java/dev/echomate/task/GatherTask.java")
pillar = read("src/main/java/dev/echomate/task/PillarTask.java")
build_task = read("src/main/java/dev/echomate/task/BuildTask.java")
queue_goal = read("src/main/java/dev/echomate/entity/QueueGoal.java")
data = read("src/main/java/dev/echomate/life/CompanionData.java")
manager = read("src/main/java/dev/echomate/life/CompanionManager.java")
screen = read("src/main/java/dev/echomate/client/ControlScreen.java")
follow = read("src/main/java/dev/echomate/entity/FollowOwnerGoal.java")

assert "MAX_PATH_CANDIDATES = 16" in work and "navigation.recomputePath()" in work
assert "findTreeLogs" in gather and "collectDrops()" in gather and "collectTaskDrops()" in gather
assert "setWantedPosition" not in pillar and "navigation.createPath(next, 0)" in pillar
assert 'return fail("fail.buildblocked")' in build_task
assert "if (success && mate.queue().entries().isEmpty())" in queue_goal
assert 'tag.putBoolean("AutoJoin", true)' in data
assert "PENDING.put(player.getUUID()" in manager and "server.getTickCount() + 60" in manager
assert 'cell(8, y, t("set.autojoin")' in screen
assert "navigation.shouldRecomputePath(owner.blockPosition())" in follow
assert "private void clearBreaking(ServerLevel level)" in work
assert "Comparator.comparingInt((BlockPos p) -> p.getY())" in gather
assert "part.mat().test.test(placed)" in build_task

java_files = list((ROOT / "src/main/java").rglob("*.java"))
assert len(java_files) >= 30, f"Unexpectedly small Java source tree: {len(java_files)}"
print(
    f"EchoMate 0.6.0 source checks passed: {len(members)} patched files, "
    f"{len(java_files)} Java files, {len(en)} matched localization keys; "
    "tree harvesting, drop collection, replanning, bridge, build failure, "
    "auto-spawn and GUI invariants checked."
)
