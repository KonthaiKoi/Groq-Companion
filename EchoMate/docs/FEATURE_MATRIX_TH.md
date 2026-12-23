# EchoMate 0.5.0 — Feature Matrix

| ระบบ | สถานะในซอร์ส | หมายเหตุ |
|---|---|---|
| Smart Tree Harvesting | มีโค้ด | Ray-test ใบไม้ที่บังลำต้น, จำกัด 8 ใบต่อเป้าหมาย; ต้องทดสอบในเกม |
| Auto terrain rescue | มีโค้ด | ต่อเสาเมื่อมีบล็อก; ไม่มีบล็อกใช้บันไดขุดด้วยมือ; ต้องทดสอบ pathfinding |
| Hunger/exhaustion | มีโค้ด | ลดอาหารตามการใช้งานและการฟื้นเลือด |
| Starvation | มีโค้ด | Peaceful ปิด, Easy คงเลือดขั้นต่ำ 10 HP, Normal/Hard คงขั้นต่ำ 1 HP |
| Beneficial-effect food | มีโค้ด | อาหารที่มีแต่เอฟเฟกต์บวกกินอัตโนมัติได้; ต้องทดสอบอาหารม็อด |
| Status effect persistence | มีโค้ด | บันทึก/โหลดเอฟเฟกต์และแสดงใน AI tab |
| Dimension follow | มีโค้ด | catch-up พร้อมตรวจจุดเกิดที่ปลอดภัย; ต้องทดสอบมิติจากม็อด |
| Modded hostile detection | มีโค้ด | ใช้ MobCategory.MONSTER และไม่ใช่ NeutralMob; ไม่ครอบคลุมหมวดอื่น |
| GUI 8 tabs | มีโค้ด | ต้องทดสอบ GUI scale และความละเอียด |
| Modded item abilities | ไม่รองรับทั่วไป | ต้องมี adapter ตาม API ของม็อด |
| Player-only events | ไม่เหมือนผู้เล่นจริง | คู่หูเป็น Mob ไม่ใช่ ServerPlayer |

คำว่า “มีโค้ด” ไม่ได้แปลว่าผ่านการทดสอบในโลกจริง ต้องทดสอบ Client และ Dedicated Server
