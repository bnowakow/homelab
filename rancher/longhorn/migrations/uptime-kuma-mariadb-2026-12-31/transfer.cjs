/* Run from /app in the same Kuma image as production, inside the migration pod. */
const requireKuma = require("node:module").createRequire("/app/package.json");
const fs = require("node:fs/promises");
const { setTimeout: sleep } = require("node:timers/promises");
const { DatabaseSync } = require("node:sqlite");
const mysql = requireKuma("mysql2/promise");

const dataDir = "/work/";
const cap = 8 * 1024 * 1024;
const metadataTables = new Set(["knex_migrations", "knex_migrations_lock"]);
const quote = name => "`" + name.replaceAll("`", "``") + "`";

async function copySource() {
    const files = await fs.readdir("/source");
    for (const name of ["kuma.db", "kuma.db-wal"]) {
        if (!files.includes(name) && name.endsWith("-wal")) continue;
        const input = await fs.open("/source/" + name, "r");
        const output = await fs.open(dataDir + name, "wx", 0o600);
        const buffer = Buffer.alloc(512 * 1024);
        let copied = 0;
        const started = Date.now();
        try {
            for (;;) {
                const { bytesRead } = await input.read(buffer);
                if (!bytesRead) break;
                await output.writeFile(buffer.subarray(0, bytesRead));
                copied += bytesRead;
                await sleep(Math.max(0, copied * 1000 / cap - (Date.now() - started)));
            }
        } finally {
            await input.close();
            await output.close();
        }
        console.log("Copied %s: %d bytes, cap %d bytes/sec, elapsed %d ms",
            name, copied, cap, Date.now() - started);
    }
}

async function upgradeCopy() {
    const Database = requireKuma("./server/database");
    process.env.DATA_DIR = dataDir;
    Database.initDataDir({});
    await fs.writeFile(dataDir + "db-config.json", JSON.stringify({ type: "sqlite" }), { flag: "wx" });
    await Database.connect();
    await Database.patch();
    await Database.close();
}

async function importCopy() {
    const source = new DatabaseSync(dataDir + "kuma.db", { readOnly: true });
    const check = source.prepare("PRAGMA integrity_check").all();
    if (check.length !== 1 || Object.values(check[0])[0] !== "ok") {
        throw new Error("SQLite integrity check failed");
    }
    const target = await mysql.createConnection({
        host: process.env.UPTIME_KUMA_DB_HOSTNAME,
        port: Number(process.env.UPTIME_KUMA_DB_PORT),
        user: process.env.UPTIME_KUMA_DB_USERNAME,
        password: process.env.UPTIME_KUMA_DB_PASSWORD,
        database: process.env.UPTIME_KUMA_DB_NAME,
        timezone: "Z",
        supportBigNumbers: true,
        bigNumberStrings: true,
    });
    try {
        const [tables] = await target.query(
            "SELECT TABLE_NAME AS name, ENGINE AS engine FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'"
        );
        const targetTables = new Map(tables.map(table => [table.name, table.engine]));
        const [columns] = await target.query(
            "SELECT TABLE_NAME AS tableName, COLUMN_NAME AS name, COLUMN_TYPE AS type FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() ORDER BY ORDINAL_POSITION"
        );
        const [keys] = await target.query(
            "SELECT TABLE_NAME AS child, COLUMN_NAME AS childColumn, REFERENCED_TABLE_NAME AS parent, REFERENCED_COLUMN_NAME AS parentColumn, CONSTRAINT_NAME AS name FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND REFERENCED_TABLE_SCHEMA = DATABASE() ORDER BY ORDINAL_POSITION"
        );

        await target.query("SET SESSION sql_mode = 'STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION,NO_AUTO_VALUE_ON_ZERO'");
        await target.beginTransaction();
        for (const [table, engine] of targetTables) {
            if (metadataTables.has(table)) continue;
            if (engine !== "InnoDB") throw new Error("Nontransactional table: " + table);
            const [[{ count }]] = await target.query("SELECT COUNT(*) AS count FROM " + quote(table));
            if (table === "setting") {
                if (Number(count) > 2) throw new Error("Target has custom settings");
                await target.query("DELETE FROM " + quote(table));
            } else if (Number(count) !== 0) {
                throw new Error("Target table already has data: " + table);
            }
        }
        await target.query("SET SESSION foreign_key_checks = 0");
        const sourceTables = source.prepare("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").all();
        for (const { name: table } of sourceTables) {
            if (metadataTables.has(table)) continue;
            const sourceCount = Number(source.prepare("SELECT COUNT(*) AS count FROM " + quote(table)).get().count);
            if (!targetTables.has(table)) {
                if (sourceCount) throw new Error("Missing target table: " + table);
                continue;
            }
            const available = new Set(source.prepare("SELECT name FROM pragma_table_info(?)").all(table).map(column => column.name));
            const destination = columns.filter(column => column.tableName === table);
            const names = new Set(destination.map(column => column.name));
            for (const column of available) {
                if (!names.has(column) && source.prepare("SELECT 1 FROM " + quote(table) +
                    " WHERE " + quote(column) + " IS NOT NULL LIMIT 1").get()) {
                    throw new Error("Populated column missing from target: " + table + "." + column);
                }
            }
            const common = destination.filter(column => available.has(column.name));
            const identifiers = common.map(column => quote(column.name));
            const read = source.prepare("SELECT " + identifiers.join(",") + " FROM " + quote(table));
            read.setReadBigInts(true);
            let batch = [];
            async function insert() {
                if (!batch.length) return;
                await target.query("INSERT INTO " + quote(table) + " (" + identifiers.join(",") + ") VALUES ?", [batch]);
                batch = [];
                await sleep(50);
            }
            for (const row of read.iterate()) {
                batch.push(common.map(({ name }) => {
                    const value = row[name];
                    if (typeof value === "bigint") return value.toString();
                    if (value instanceof Uint8Array) return Buffer.from(value);
                    return value;
                }));
                if (batch.length >= 100) await insert();
            }
            await insert();
            const [[{ count }]] = await target.query("SELECT COUNT(*) AS count FROM " + quote(table));
            if (Number(count) !== sourceCount) throw new Error("Row count mismatch: " + table);
            console.log("Verified %s: %d rows", table, sourceCount);
        }
        const constraints = new Map();
        for (const key of keys) {
            const id = key.child + "." + key.name;
            if (!constraints.has(id)) constraints.set(id, []);
            constraints.get(id).push(key);
        }
        for (const [id, fields] of constraints) {
            const { child, parent } = fields[0];
            const join = fields.map(field => "p." + quote(field.parentColumn) + "=c." + quote(field.childColumn));
            const present = fields.map(field => "c." + quote(field.childColumn) + " IS NOT NULL");
            const [orphan] = await target.query("SELECT 1 FROM " + quote(child) +
                " c WHERE " + present.join(" AND ") + " AND NOT EXISTS (SELECT 1 FROM " +
                quote(parent) + " p WHERE " + join.join(" AND ") + ") LIMIT 1");
            if (orphan.length) throw new Error("Orphaned foreign key: " + id);
        }
        await target.query("SET SESSION foreign_key_checks = 1");
        if (process.argv[2] === "commit") {
            await target.commit();
            console.log("Committed validated MariaDB import");
        } else {
            await target.rollback();
            console.log("Validated dry run and rolled back the import");
        }
    } finally {
        await target.end();
        source.close();
    }
}

async function main() {
    if (process.argv[2] === "prepare") {
        await copySource();
        await upgradeCopy();
    } else if (["verify", "commit"].includes(process.argv[2])) {
        await importCopy();
    } else {
        throw new Error("Expected prepare, verify or commit");
    }
}

main().then(() => process.exit(0), error => {
    // SQL errors may embed sensitive row values. Report only the error code.
    console.error(error.sql || error.sqlMessage ? error.code : error.message);
    process.exit(1);
});
