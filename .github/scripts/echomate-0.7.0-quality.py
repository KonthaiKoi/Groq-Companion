from pathlib import Path
import base64
import io
import json
import lzma
import tarfile

ROOT = Path("EchoMate").resolve()
PAYLOAD_DIR = Path(".source/echomate")
PAYLOADS = sorted(PAYLOAD_DIR.glob("echomate-0.7.0-patch-*.b64"))
if len(PAYLOADS) != 6:
    raise SystemExit(f"Expected 6 EchoMate 0.7.0 source payload parts; found {len(PAYLOADS)}")

encoded = "".join(p.read_text(encoding="ascii").strip() for p in PAYLOADS)
raw = lzma.decompress(base64.b64decode(encoded, validate=True))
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


# Keep bundled documentation aligned with the current build and test plan.
def replace_once(rel: str, old: str, new: str) -> None:
    path = ROOT / rel
    content = path.read_text(encoding="utf-8")
    if old in content:
        content = content.replace(old, new, 1)
    elif new not in content:
        raise SystemExit(f"Documentation anchor missing in {rel}: {old[:80]}")
    path.write_text(content, encoding="utf-8")

replace_once(
    "README.md",
    "ต้องใช้ **JDK 17** และ Gradle 8.8 (หรือให้ GitHub Actions ใช้ workflow ใน `.github/workflows/build.yml`) จากโฟลเดอร์โปรเจกต์สั่ง `gradle build`.\n\n**สถานะตรวจสอบ 0.4.0:** ตรวจโครงสร้างซอร์ส, JSON ภาษา, metadata, การอ้างอิงไฟล์ และแพ็กเกจ ZIP ได้ในสภาพแวดล้อมนี้แล้ว แต่ยังยืนยันการคอมไพล์ Forge หรือการเล่นจริงไม่ได้ เพราะไม่มี Gradle/Gradle Wrapper ติดตั้งอยู่ และดาวน์โหลด Gradle/dependencies ไม่สำเร็จ จึงยังห้ามถือว่า JAR ผ่าน build จนกว่า GitHub Actions หรือ `gradle build` บนเครื่องที่มี JDK 17/Gradle 8.8 จะสำเร็จ",
    "ต้องใช้ **JDK 17** และ Gradle 8.8 (หรือให้ GitHub Actions ใช้ workflow ใน `.github/workflows/echomate-build.yml`) จากโฟลเดอร์โปรเจกต์สั่ง `gradle build`.\n\n**สถานะตรวจสอบ 0.7.0:** GitHub Actions run #20 ผ่าน source checks, Java compile, Forge reobfuscation และตรวจไฟล์ JAR แล้ว ([ดูผล Build](https://github.com/KonthaiKoi/Groq-Companion/actions/runs/51300261715)) อย่างไรก็ตาม ยังไม่ได้ทดสอบเล่นใน Minecraft client จริง จึงต้องทำ manual test ตาม `docs/TEST_PLAN_TH.md` ก่อนถือว่าพฤติกรรม runtime ผ่าน",
)
replace_once(
    "docs/TEST_PLAN_TH.md",
    "7. ทำกระเป๋าให้เต็มหรือวางของตกในตำแหน่งที่เข้าถึงไม่ได้: ต้องรายงานล้มเหลวชัดเจน ไม่บอกว่าสำเร็จ",
    "9. ทำกระเป๋าให้เต็มหรือวางของตกในตำแหน่งที่เข้าถึงไม่ได้: ต้องรายงานล้มเหลวชัดเจน ไม่บอกว่าสำเร็จ",
)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


build = read("build.gradle")
mods = read("src/main/resources/META-INF/mods.toml")
assert "version = '0.7.0'" in build
assert 'modId="echomate"' in mods and 'version="0.7.0"' in mods
assert "1.20.1" in build and "47.3.0" in build and "JavaLanguageVersion.of(17)" in build

en = json.loads(read("src/main/resources/assets/echomate/lang/en_us.json"))
th = json.loads(read("src/main/resources/assets/echomate/lang/th_th.json"))
assert set(en) == set(th), "English/Thai localization keys differ"

entity = read("src/main/java/dev/echomate/entity/CompanionEntity.java")
follow = read("src/main/java/dev/echomate/entity/FollowOwnerGoal.java")
gather = read("src/main/java/dev/echomate/task/GatherTask.java")
screen = read("src/main/java/dev/echomate/client/ControlScreen.java")

# Harvest completion must be based on drops from every mined trunk position.
assert "collectOrigins.add(minedAt)" in gather
assert "private AABB dropSearchArea()" in gather
assert "private boolean belongsToHarvest(ItemEntity item)" in gather
assert "minY - 40.0D" in gather and "dy >= -40.0D" in gather
assert "nearest.hasPickUpDelay()" in gather
assert "++emptyDropTicks >= 20 ? Result.DONE : Result.RUNNING" in gather
assert "if (++collectTicks > 1200)" in gather
assert "collectRepathCooldown == 0" in gather
assert "collectOrigins.clear()" in gather
assert "collectCenter" not in gather

# FOLLOW mode must not autonomously acquire hostile targets or retain old ones.
assert 'mode == Mode.FOLLOW || !settings("proactive")' in entity
assert "HurtByTargetGoal" not in entity
assert "if (mode == Mode.FOLLOW && !duel && getTarget() != null)" in entity
assert "!explicitCombatTask" in entity
assert "lastOwnerBlock.distSqr(owner.blockPosition()) > 25" in follow
assert "navigation.moveTo(owner, speed)" in follow
assert "distanceSqr > 225.0D ? 1.35D" in follow

# Quiet defaults: no low-health chat, optional chatter disabled by default.
quiet_defaults = '&& !key.equals("proactive") && !key.equals("moddedTargets") && !key.equals("chatter")'
assert 'say("say.lowhealth")' not in entity
assert quiet_defaults in entity
assert quiet_defaults in screen
assert "quietUntil = tickCount + 3600" in entity
assert "String line = food <= 4" in entity

java_files = list((ROOT / "src/main/java").rglob("*.java"))
assert len(java_files) >= 30, f"Unexpectedly small Java source tree: {len(java_files)}"
print(
    f"EchoMate 0.7.0 source checks passed: {len(members)} overlay files, "
    f"{len(java_files)} Java files, {len(en)} bilingual keys; tree-drop collection, "
    "FOLLOW target suppression, stateful navigation and quiet-chat invariants checked."
)
