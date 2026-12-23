from pathlib import Path
import json

ROOT = Path("EchoMate")

def patch(rel, old, new):
    p = ROOT / rel
    s = p.read_text(encoding="utf-8")
    if old in s:
        s = s.replace(old, new, 1)
    elif new not in s:
        raise SystemExit(f"Patch anchor missing: {rel}")
    p.write_text(s, encoding="utf-8")

# Smart tree: identify and clear only the natural leaf that blocks the selected trunk.
patch("src/main/java/dev/echomate/task/GatherTask.java",
"""import net.minecraft.world.phys.Vec3;""",
"""import net.minecraft.world.phys.Vec3;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;""")
patch("src/main/java/dev/echomate/task/GatherTask.java",
"""    private int remaining, radius = 8, explores, wait;
    private BlockPos target;""",
"""    private int remaining, radius = 8, explores, wait;
    private int blockedTicks, clearedLeaves;
    private BlockPos target, leafTarget;""")
patch("src/main/java/dev/echomate/task/GatherTask.java",
"""        if (target == null) {
            target = BlockPos.findClosestMatch""",
"""        if (leafTarget != null) {
            int leafNear = work.approach(leafTarget);
            int leafMined = leafNear == 1 ? work.mine(leafTarget) : 0;
            if (leafMined == 1) {
                clearedLeaves++;
                leafTarget = null;
                blockedTicks = 0;
                wait = 3;
            } else if (leafNear < 0 || leafMined < 0) {
                leafTarget = null;
            }
            return Result.RUNNING;
        }
        if (target == null) {
            target = BlockPos.findClosestMatch""")
patch("src/main/java/dev/echomate/task/GatherTask.java",
"""        int near = work.approach(target);
        int mined = near == 1 ? work.mine(target) : 0;
        if (near < 0 || mined < 0) {
            skip.add(target);
            target = null;
        } else if (mined == 1) {
            remaining--;
            target = null;
            wait = 12; // let the drop be picked up
        }
        return Result.RUNNING;
    }
}""",
"""        int near = work.approach(target);
        int mined = near == 1 ? work.mine(target) : 0;
        if (treesOnly && mate.settings("smartTree") && near == 0 && ++blockedTicks >= 30 && clearedLeaves < 8) {
            BlockPos leaf = findBlockingLeaf(target);
            if (leaf != null) {
                leafTarget = leaf;
                return Result.RUNNING;
            }
        }
        if (near < 0 || mined < 0) {
            BlockPos leaf = treesOnly && mate.settings("smartTree") && clearedLeaves < 8
                    ? findBlockingLeaf(target) : null;
            if (leaf != null) {
                leafTarget = leaf;
                return Result.RUNNING;
            }
            skip.add(target);
            target = null;
            blockedTicks = 0;
            clearedLeaves = 0;
        } else if (mined == 1) {
            remaining--;
            target = null;
            blockedTicks = 0;
            clearedLeaves = 0;
            wait = 12;
        } else if (near == 1) {
            blockedTicks = 0;
        }
        return Result.RUNNING;
    }

    private BlockPos findBlockingLeaf(BlockPos log) {
        Vec3 eye = mate.getEyePosition();
        Vec3 aim = log.getCenter();
        if (eye.distanceToSqr(aim) > 36.0D) return null;
        BlockHitResult hit = mate.level().clip(new ClipContext(eye, aim,
                ClipContext.Block.OUTLINE, ClipContext.Fluid.NONE, mate));
        if (hit.getType() != HitResult.Type.BLOCK || hit.getBlockPos().equals(log)) return null;
        BlockPos pos = hit.getBlockPos();
        BlockState state = mate.level().getBlockState(pos);
        if (!(state.getBlock() instanceof LeavesBlock) || state.getValue(LeavesBlock.PERSISTENT)) return null;
        return pos.immutable();
    }
}""")

patch("src/main/java/dev/echomate/entity/CompanionEntity.java",
"""import net.minecraft.world.InteractionHand;""",
"""import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;""")

# Player-like hunger starvation; beneficial modded food is allowed, harmful-effect food is skipped.
patch("src/main/java/dev/echomate/entity/CompanionEntity.java",
"""        if (stuckSeconds >= 5) {
            stuckSeconds = 0;
            int height = (int) Math.ceil(owner.getY() - getY());
            queue.runNow(findSlot(PillarTask::isFiller) >= 0 && level().getBlockState(blockPosition().above(2)).isAir()
                    && height <= 5 ? TaskType.PILLAR : TaskType.STAIRS_UP);
            say("say.rescue");
        }""",
"""        if (stuckSeconds >= 5 && settings("autoTerrain")) {
            stuckSeconds = 0;
            int height = (int) Math.ceil(owner.getY() - getY());
            boolean canPillar = findSlot(PillarTask::isFiller) >= 0
                    && level().getBlockState(blockPosition().above(2)).isAir() && height <= 5;
            if (!canPillar) {
                double dx = owner.getX() - getX();
                double dz = owner.getZ() - getZ();
                float yaw = (float) (Math.atan2(dz, dx) * 180.0D / Math.PI) - 90.0F;
                setYRot(yaw);
                setYHeadRot(yaw);
                setYBodyRot(yaw);
            }
            queue.runNow(canPillar ? TaskType.PILLAR : TaskType.STAIRS_UP);
            say("say.rescue");
        }""")
patch("src/main/java/dev/echomate/entity/CompanionEntity.java",
"""        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Monster.class, 10, true, false,
                this::isProactiveTarget));""",
"""        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Mob.class, 10, true, false,
                this::isProactiveTarget));""")
patch("src/main/java/dev/echomate/entity/CompanionEntity.java",
"""        if (!settings("proactive") || !CompanionManager.isHostile(target)) return false;""",
"""        if (!settings("proactive") || !CompanionManager.isHostile(target)) return false;
        if (!settings("moddedTargets") && !(target instanceof Monster)) return false;""")
patch("src/main/java/dev/echomate/entity/CompanionEntity.java",
"""        if (exhaustion >= 4.0F) {
            exhaustion -= 4.0F;
            food = Math.max(0, food - 1);
        }
        if (eatingSlot >= 0 && !isUsingItem()) swapOffhand(eatingSlot, true);""",
"""        if (exhaustion >= 4.0F) {
            exhaustion -= 4.0F;
            food = Math.max(0, food - 1);
        }
        if (food == 0 && tickCount % 80 == 0 && level().getDifficulty() != Difficulty.PEACEFUL) {
            Difficulty difficulty = level().getDifficulty();
            float healthFloor = difficulty == Difficulty.EASY ? 10.0F : 1.0F;
            if (getHealth() > healthFloor) hurt(level().damageSources().starve(), 1.0F);
        }
        if (eatingSlot >= 0 && !isUsingItem()) swapOffhand(eatingSlot, true);""")
patch("src/main/java/dev/echomate/entity/CompanionEntity.java",
"""                // foods with side effects (rotten flesh, etc.) are skipped
                if (stack.isEdible() && stack.getFoodProperties(this).getEffects().isEmpty()) {""",
"""                if (isSafeAutoFood(stack)) {""")
patch("src/main/java/dev/echomate/entity/CompanionEntity.java",
"""    /** Starts a normal drink animation with a healing potion stored in the backpack. */
    public boolean useHealingPotion() {""",
"""    private boolean isSafeAutoFood(ItemStack stack) {
        if (!stack.isEdible()) return false;
        return stack.getFoodProperties(this).getEffects().stream()
                .allMatch(effect -> effect.getFirst().getEffect().isBeneficial());
    }

    /** Starts a normal drink animation with a healing potion stored in the backpack. */
    public boolean useHealingPotion() {""")

# Include modded entities registered as hostile-category mobs.
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.NeutralMob;""",
"""import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.NeutralMob;""")
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""    public static boolean isHostile(LivingEntity e) {
        return e instanceof Monster && !(e instanceof NeutralMob) && !(e instanceof Creeper)
                && !(e instanceof Spider) && !(e instanceof AbstractPiglin);
    }""",
"""    public static boolean isHostile(LivingEntity e) {
        return e instanceof Mob mob
                && mob.getType().getCategory() == MobCategory.MONSTER
                && !(e instanceof NeutralMob);
    }""")
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""        mate.moveTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, owner.getYRot(), 0);
        if (rec.contains("State")) mate.readState(rec.getCompound("State"));""",
"""        if (rec.contains("State")) mate.readState(rec.getCompound("State"));""")
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""        if (!level.addFreshEntity(mate)) return false;
        ACTIVE.put(owner.getUUID(), mate);""",
"""        BlockPos safePos = findSafeSpawn(level, mate, pos);
        if (safePos == null) return false;
        mate.moveTo(safePos.getX() + 0.5, safePos.getY(), safePos.getZ() + 0.5, owner.getYRot(), 0);
        if (!level.addFreshEntity(mate)) return false;
        ACTIVE.put(owner.getUUID(), mate);""")
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""    private static void save(MinecraftServer server, UUID id, CompanionEntity mate) {""",
"""    private static BlockPos findSafeSpawn(ServerLevel level, CompanionEntity mate, BlockPos center) {
        BlockPos best = null;
        double bestScore = Double.MAX_VALUE;
        for (int radius = 1; radius <= 4; radius++) {
            for (int dy = -1; dy <= 2; dy++) {
                for (int dx = -radius; dx <= radius; dx++) {
                    for (int dz = -radius; dz <= radius; dz++) {
                        if (Math.max(Math.abs(dx), Math.abs(dz)) != radius) continue;
                        BlockPos candidate = center.offset(dx, dy, dz);
                        if (!level.hasChunkAt(candidate) || !level.getFluidState(candidate).isEmpty()) continue;
                        BlockPos floor = candidate.below();
                        if (level.getBlockState(floor).getCollisionShape(level, floor).isEmpty()) continue;
                        net.minecraft.world.phys.AABB moved = mate.getBoundingBox().move(
                                candidate.getX() + 0.5D - mate.getX(),
                                candidate.getY() - mate.getY(),
                                candidate.getZ() + 0.5D - mate.getZ());
                        if (!level.noCollision(mate, moved)) continue;
                        double score = dx * dx + dz * dz + dy * dy * 1.5D;
                        if (score < bestScore) { bestScore = score; best = candidate.immutable(); }
                    }
                }
            }
            if (best != null) break;
        }
        return best;
    }

    private static void save(MinecraftServer server, UUID id, CompanionEntity mate) {""")
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""            boolean following = mate.mode() == Mode.FOLLOW || mate.mode() == Mode.GUARD;
            boolean tooFar = mate.settings("catchUp") && following && !mate.queue().active() && (mate.level() != owner.level() || mate.distanceTo(owner) > 48);""",
"""            boolean following = mate.mode() == Mode.FOLLOW || mate.mode() == Mode.GUARD;
            boolean dimensionMismatch = mate.level() != owner.level();
            boolean tooFar = following && !mate.queue().active()
                    && (dimensionMismatch ? mate.settings("dimensionFollow")
                    : mate.settings("catchUp") && mate.distanceTo(owner) > 48);""")
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""            if ((mate.isRemoved() || tooFar) && (owner.onGround() || owner.isInWater())) {
                save(server, id, mate);
                ACTIVE.remove(id);
                mate.discard();
                spawn(server, owner, owner.serverLevel(), owner.blockPosition());
            }""",
"""            if ((mate.isRemoved() || tooFar) && (owner.onGround() || owner.isInWater())) {
                save(server, id, mate);
                if (spawn(server, owner, owner.serverLevel(), owner.blockPosition())) {
                    mate.discard();
                }
            }""")
patch("src/main/java/dev/echomate/life/CompanionManager.java",
"""        if (!event.getLevel().isClientSide() && event.getEntity() instanceof Monster mob && isHostile(mob)) {""",
"""        if (!event.getLevel().isClientSide() && event.getEntity() instanceof Mob mob && isHostile(mob)) {""")

patch("src/main/java/dev/echomate/net/Actions.java",
"""            "friendlyFire", "vehicles", "catchUp", "chatter", "learning", "strict", "english");""",
"""            "friendlyFire", "vehicles", "catchUp", "chatter", "learning", "strict", "english",
            "autoTerrain", "dimensionFollow", "moddedTargets", "smartTree");""")

# Eight-tab AI panel.
patch("src/main/java/dev/echomate/client/ControlScreen.java",
"""/** The seven-tab control panel. */""",
"""/** The eight-tab control panel. */""")
patch("src/main/java/dev/echomate/client/ControlScreen.java",
"""        for (int i = 0; i < 7; i++) {
            int index = i;
            button(left + i * 48, top, 47, (tab == i ? "• " : "") + t("tab." + i), () -> {""",
"""        for (int i = 0; i < 8; i++) {
            int index = i;
            button(left + i * 42, top, 41, (tab == i ? "• " : "") + t("tab." + i), () -> {""")
patch("src/main/java/dev/echomate/client/ControlScreen.java",
"""                cell(7, next, t("task.RELEASE_CARAVAN"), "task RELEASE_CARAVAN");
            }
            default -> { }""",
"""                cell(7, next, t("task.RELEASE_CARAVAN"), "task RELEASE_CARAVAN");
            }
            case 7 -> {
                toggle(0, y, "autoTerrain");
                toggle(1, y, "dimensionFollow");
                toggle(2, y, "moddedTargets");
                toggle(3, y, "proactive");
                toggle(4, y, "autoEat");
                toggle(5, y, "autoPotion");
                toggle(6, y, "autoEquip");
                toggle(7, y, "smartTree");
            }
            default -> { }""")
patch("src/main/java/dev/echomate/client/ControlScreen.java",
"""                toggle(6, next, "autoPotion");
            }""",
"""                toggle(6, next, "autoPotion");
                toggle(7, next, "smartTree");
            }""")
patch("src/main/java/dev/echomate/client/ControlScreen.java",
"""            for (int i = first; i < log.size(); i++) {
                String line = log.getString(i);
                if (line.length() > 52) line = line.substring(0, 49) + "...";
                g.drawString(font, line, left, top + 189 + (i - first) * 10, 0xAAAAAA);
            }
        }
    }""",
"""            for (int i = first; i < log.size(); i++) {
                String line = log.getString(i);
                if (line.length() > 52) line = line.substring(0, 49) + "...";
                g.drawString(font, line, left, top + 189 + (i - first) * 10, 0xAAAAAA);
            }
        } else if (tab == 7) {
            g.drawString(font, t("status.effects"), left, top + 112, 0xFFFFFF);
            ListTag effects = data.getList("Effects", Tag.TAG_COMPOUND);
            if (effects.isEmpty()) {
                g.drawString(font, t("status.none"), left, top + 124, 0xAAAAAA);
            } else {
                for (int i = 0; i < Math.min(5, effects.size()); i++) {
                    CompoundTag effect = effects.getCompound(i);
                    String id = effect.getString("id");
                    if (id.isEmpty()) id = "effect";
                    int duration = effect.getInt("Duration");
                    int seconds = Math.max(0, duration / 20);
                    int amp = effect.getInt("Amplifier") + 1;
                    String line = id + "  Lv." + amp + "  " + (seconds / 60) + ":"
                            + String.format(java.util.Locale.ROOT, "%02d", seconds % 60);
                    g.drawString(font, line, left, top + 124 + i * 11, 0xAAAAAA);
                }
            }
        }
    }""")

# Add matching Thai and English labels.
for file, values in {
    "en_us.json": {
        "echomate.tab.7": "AI",
        "echomate.set.autoTerrain": "Auto terrain rescue",
        "echomate.set.dimensionFollow": "Follow dimensions",
        "echomate.set.moddedTargets": "Modded hostile mobs",
        "echomate.set.smartTree": "Smart tree clearing",
        "echomate.status.effects": "Active effects:",
        "echomate.status.none": "No active status effects"
    },
    "th_th.json": {
        "echomate.tab.7": "AI",
        "echomate.set.autoTerrain": "แก้ทางตันอัตโนมัติ",
        "echomate.set.dimensionFollow": "ตามข้ามมิติ",
        "echomate.set.moddedTargets": "ตรวจจับศัตรูจากม็อด",
        "echomate.set.smartTree": "เคลียร์ใบไม้ที่ขวางต้นไม้",
        "echomate.status.effects": "เอฟเฟกต์สถานะที่กำลังมีผล:",
        "echomate.status.none": "ไม่มีเอฟเฟกต์สถานะ"
    }
}.items():
    p = ROOT / "src/main/resources/assets/echomate/lang" / file
    data = json.loads(p.read_text(encoding="utf-8"))
    data.update(values)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

patch("build.gradle", "version = '0.4.1'", "version = '0.5.0'")
patch("src/main/resources/META-INF/mods.toml", 'version="0.4.1"', 'version="0.5.0"')

# Make the mod discoverable in-game: /mate and the explicit /echomate alias.
patch("src/main/java/dev/echomate/MateCommands.java",
"""    @SubscribeEvent
    public static void register(RegisterCommandsEvent event) {
        var root = Commands.literal("mate")""",
"""    @SubscribeEvent
    public static void register(RegisterCommandsEvent event) {
        event.getDispatcher().register(buildRoot("mate"));
        event.getDispatcher().register(buildRoot("echomate"));
    }

    private static LiteralArgumentBuilder<CommandSourceStack> buildRoot(String rootName) {
        var root = Commands.literal(rootName)
                .executes(c -> help(c))
                .then(Commands.literal("help").executes(c -> help(c)))""")
patch("src/main/java/dev/echomate/MateCommands.java",
"""        event.getDispatcher().register(root.then(mode));
    }

    private static LiteralArgumentBuilder<CommandSourceStack> simple""",
"""        return root.then(mode);
    }

    private static int help(CommandContext<CommandSourceStack> c) throws CommandSyntaxException {
        ServerPlayer p = c.getSource().getPlayerOrException();
        p.sendSystemMessage(Component.literal("EchoMate commands:"));
        p.sendSystemMessage(Component.literal("/echomate join  - summon your companion"));
        p.sendSystemMessage(Component.literal("/echomate gui  - open the control panel"));
        p.sendSystemMessage(Component.literal("/echomate status  - show companion status"));
        p.sendSystemMessage(Component.literal("/echomate mode follow|stay|wander|guard"));
        p.sendSystemMessage(Component.literal("/echomate task <task>  - start a listed task"));
        p.sendSystemMessage(Component.literal("/echomate queue list|pause|resume|clear"));
        p.sendSystemMessage(Component.literal("/echomate leave  - dismiss your companion"));
        p.sendSystemMessage(Component.literal("Tip: right-click your companion with an empty hand to open the panel."));
        return 1;
    }

    private static LiteralArgumentBuilder<CommandSourceStack> simple""")
# Add a concise, actionable quick-start guide to the packaged README.
p = ROOT / "README.md"
readme = p.read_text(encoding="utf-8")
quick = """## วิธีเริ่มเล่น (Quick Start)

1. เข้าโลก Minecraft ด้วย Forge 1.20.1 (Forge 47.3.0) และติดตั้งมอด EchoMate ในโฟลเดอร์ mods
2. เข้าโลกแล้วพิมพ์ /echomate join เพื่อเรียกคู่หู (คำสั่งเดิม /mate join ใช้ได้เหมือนกัน)
3. คลิกขวาที่ตัวคู่หูด้วยมือเปล่าเพื่อเปิดหน้าต่างควบคุม หรือพิมพ์ /echomate gui
4. ถ้าต้องการดูคำสั่งทั้งหมด พิมพ์ /echomate help
5. กด Shift + คลิกขวาขณะถือไอเทม เพื่อใส่ไอเทมลงกระเป๋าคู่หู
6. ใช้แท็บในหน้าต่างเพื่อเลือกโหมด งาน กระเป๋า คิวงาน และการตั้งค่า AI

คำสั่งพื้นฐาน:
- /echomate join — เรียกคู่หู
- /echomate gui — เปิดหน้าต่างควบคุม
- /echomate status — ดูสถานะคู่หู
- /echomate mode follow — ให้ติดตาม
- /echomate mode stay — ให้รออยู่กับที่
- /echomate mode wander — ให้เดินสำรวจ
- /echomate mode guard — ตั้งโหมดเฝ้าพื้นที่
- /echomate queue list — ดูคิวงาน
- /echomate queue pause และ /echomate queue resume — หยุด/ทำคิวต่อ
- /echomate leave — เรียกคู่หูออกจากโลก

หมายเหตุ: คำสั่งต้องพิมพ์ในแชตของโลกที่ติดตั้งมอด และผู้เล่นต้องมีสิทธิ์ใช้คำสั่งในเซิร์ฟเวอร์นั้น

"""
if "## วิธีเริ่มเล่น (Quick Start)" not in readme:
    idx = readme.find("\n")
    readme = readme[:idx+1] + "\n" + quick + readme[idx+1:]
p.write_text(readme, encoding="utf-8")

print("EchoMate 0.5.0 gameplay upgrades applied")
