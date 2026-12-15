import { PGlite } from "@electric-sql/pglite";
import fs from "node:fs";
import assert from "node:assert/strict";
const db = new PGlite();
const file = (n) => db.exec(fs.readFileSync("database/" + n + ".sql", "utf8"));
await db.exec(
  "create role service_role; create role anon; create role authenticated; create schema auth;create table auth.users(id uuid primary key)",
);
await file("001_history");
await db.exec(
  "insert into mandimind_history values(gen_random_uuid(),now(),repeat('a',64),'{}')",
);
await file("002_farmer_accounts");
await file("002_rollback");
await file("002_farmer_accounts");
await db.exec(
  "insert into auth.users values(gen_random_uuid());insert into farmer_profiles(user_id) select id from auth.users; insert into mandimind_history(id,user_id,summary) select gen_random_uuid(),id,'{}' from auth.users",
);
await assert.rejects(
  db.exec("update mandimind_history set owner_hash=repeat('a',64)"),
);
await assert.rejects(db.exec("update farmer_profiles set latitude=12"));
await assert.rejects(file("002_rollback"));
await db.exec("rollback;set role authenticated");
await assert.rejects(db.exec("select * from farmer_profiles"));
await db.exec("reset role;delete from auth.users");
assert.equal(
  (await db.query("select * from mandimind_history")).rows.length,
  1,
);
console.log("SQL OK");
