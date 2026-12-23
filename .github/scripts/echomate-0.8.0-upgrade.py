from pathlib import Path
import json

ROOT = Path('EchoMate')

def replace_once(rel, old, new):
    p = ROOT / rel
    s = p.read_text(encoding='utf-8')
    if old in s:
        s = s.replace(old, new, 1)
    elif new not in s:
        raise SystemExit(f'Patch anchor missing in {rel}: {old[:100]!r}')
    p.write_text(s, encoding='utf-8')

replace_once('build.gradle', "version = '0.7.0'", "version = '0.8.0'")
replace_once('src/main/resources/META-INF/mods.toml', 'version="0.7.0"', 'version="0.8.0"')
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', 'public class CompanionEntity extends PathfinderMob {', 'public class CompanionEntity extends Monster {')
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', 'public CompanionEntity(EntityType<? extends PathfinderMob> type, Level level) {', 'public CompanionEntity(EntityType<? extends Monster> type, Level level) {')

anchor = '''    public static AttributeSupplier.Builder attributes() {
        return Mob.createMobAttributes()
'''
insert = '''    @Override
    public boolean isPreventingPlayerRest(Player player) { return false; }

    @Override
    protected boolean shouldDespawnInPeaceful() { return false; }

    @Override
    public boolean shouldDropExperience() { return false; }

    @Override
    protected boolean shouldDropLoot() { return false; }

    public static AttributeSupplier.Builder attributes() {
        return Mob.createMobAttributes()
'''
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', anchor, insert)
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', '''        goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.2, true));
        goalSelector.addGoal(3, new QueueGoal(this));
        goalSelector.addGoal(4, new FollowOwnerGoal(this));
        goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8) {''', '''        goalSelector.addGoal(2, new QueueGoal(this));
        goalSelector.addGoal(3, new FollowOwnerGoal(this));
        goalSelector.addGoal(4, new WaterAvoidingRandomStrollGoal(this, 0.8) {''')
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', '''        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8.0F));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));''', '''        goalSelector.addGoal(5, new LookAtPlayerGoal(this, Player.class, 8.0F));
        goalSelector.addGoal(6, new RandomLookAroundGoal(this));''')
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', '''        // The helper must not abandon its owner to retaliate while following.
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Mob.class, 10, true, false,
                this::isProactiveTarget));''', '''        // No autonomous combat target selector: movement remains owned by work/follow goals.''')
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', '    private int quietUntil, stuckSeconds;', '    private int quietUntil, stuckSeconds, threatNoticeUntil;')
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', '''        if (tickCount % 20 == 0) reflexes();
        tickHunger();''', '''        if (tickCount % 20 == 0) {
            watchNearbyThreats();
            reflexes();
        }
        tickHunger();''')
replace_once('src/main/java/dev/echomate/entity/CompanionEntity.java', '''    private void tickHunger() {
''', '''    /** Notice nearby hostile entities without chasing or engaging them. */
    private void watchNearbyThreats() {
        ServerPlayer owner = owner();
        if (owner == null || owner.level() != level() || tickCount < threatNoticeUntil) return;
        List<Mob> threats = level().getEntitiesOfClass(Mob.class,
                getBoundingBox().inflate(12.0D), mob -> mob.isAlive()
                        && mob != this && CompanionManager.isHostile(mob)
                        && mob.distanceToSqr(owner) <= 144.0D);
        if (threats.isEmpty()) return;
        Mob nearest = threats.stream().min((a, b) -> Double.compare(
                distanceToSqr(a), distanceToSqr(b))).orElse(null);
        if (nearest == null) return;
        getLookControl().setLookAt(nearest, 20.0F, getMaxHeadXRot());
        say("say.threat", nearest.getName().getString());
        threatNoticeUntil = tickCount + 1200;
    }

    private void tickHunger() {
''')

for lang, value in [('th_th', 'พบศัตรูอยู่ใกล้ ๆ: %s'), ('en_us', 'Hostile nearby: %s')]:
    p = ROOT / f'src/main/resources/assets/echomate/lang/{lang}.json'
    data = json.loads(p.read_text(encoding='utf-8'))
    data['echomate.say.threat'] = value
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

readme = ROOT / 'README.md'
s = readme.read_text(encoding='utf-8')
s += '''\n\n## 0.8.0 — Monster-base และการรับรู้ภัยใกล้ตัว\n\n- **Monster superclass:** Companion ใช้ `Monster` เป็นคลาสพื้นฐาน แต่ยังลงทะเบียนเป็น `MobCategory.MISC` จึงไม่เกิดตามธรรมชาติแบบมอนสเตอร์; ปิดการขัดขวางการนอน การ despawn ใน Peaceful และการดรอป XP/loot จากคลาส Monster\n- **Threat awareness:** ตรวจจับ hostile mobs ในบริเวณใกล้เจ้าของ หันมองและแจ้งเตือนเป็นระยะ โดยไม่ไล่ตามและไม่เริ่มการต่อสู้เอง\n- **Movement ownership:** ไม่มี autonomous combat target selector; งานในคิวและ FollowOwnerGoal เป็นผู้ควบคุมการเคลื่อนที่ ลดโอกาสที่คู่หูจะทิ้งเจ้าของเพราะเป้าหมายอื่น\n- **Modded hostiles:** ใช้ตัวจำแนก Monster subclass และ MobCategory.MONSTER เดิมในการตรวจจับภัยจากม็อด โดยไม่เลือก Companion เป็นภัย\n\n**ข้อจำกัด:** ยังเป็น Mob/Monster entity ไม่ใช่ `ServerPlayer` จริง และเวอร์ชันนี้ยังไม่เพิ่มระบบต่อสู้\n'''
readme.write_text(s, encoding='utf-8')

plan = ROOT / 'docs/TEST_PLAN_TH.md'
p = plan.read_text(encoding='utf-8')
p = p.replace('# EchoMate 0.7.0 — Manual Test Plan', '# EchoMate 0.8.0 — Manual Test Plan', 1)
p += '''\n\n## J. Monster-base / threat awareness (0.8.0)\n1. ตรวจว่าคู่หูไม่หายไปเมื่อเปลี่ยนโลกเป็น Peaceful และไม่ขัดขวางการนอนของเจ้าของ\n2. ตรวจว่าคู่หูไม่ดรอป XP หรือ loot เพิ่มจากการสืบทอด Monster\n3. เมื่อมี hostile ใกล้เจ้าของ คู่หูหันมองและแจ้งเตือน แต่ไม่วิ่งไล่และไม่โจมตี\n4. ทดสอบ hostile จากม็อดทั้งที่สืบทอด Monster และใช้ MobCategory.MONSTER\n5. ขณะมี hostile อยู่ใกล้ ๆ ให้เจ้าของเดินหนี: คู่หูต้องยังคงติดตามเจ้าของ ไม่เปลี่ยนเส้นทางไปหา hostile\n'''
plan.write_text(p, encoding='utf-8')

matrix = ROOT / 'docs/FEATURE_MATRIX_TH.md'
s = matrix.read_text(encoding='utf-8')
s += '''\n\n## Monster-base / threat awareness (0.8.0)\n- Companion สืบทอด `Monster` แต่ลงทะเบียนเป็น `MobCategory.MISC`\n- ตรวจจับ hostile จาก vanilla และม็อดเพื่อหันมอง/แจ้งเตือนเท่านั้น\n- ไม่มี autonomous combat target selector; FOLLOW และ task queue ไม่ถูกแย่งการเคลื่อนที่โดยการไล่ศัตรู\n'''
matrix.write_text(s, encoding='utf-8')
print('EchoMate 0.8.0 safe upgrade applied')
