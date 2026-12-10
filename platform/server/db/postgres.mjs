// PostgreSQL adapter. Requires the optional "pg" package and DATABASE_URL.
// Same interface as the SQLite adapter; SQL is written with "?" placeholders
// and converted to $1..$n here.
const toDollar = (sql) => { let n = 0; return sql.replace(/\?/g, () => `$${++n}`); };
const bind = (params = []) => params.map((p) => (p === undefined ? null : typeof p === 'boolean' ? Number(p) : p));
// Database-local advisory lock reserved for Healthcare InSilico migrations.
const MIGRATION_LOCK = [0x48495349, 1];

function executor(client) {
  const self = {
    dialect: 'postgres',
    run: async (sql, params) => { await client.query(toDollar(sql), bind(params)); },
    all: async (sql, params) => (await client.query(toDollar(sql), bind(params))).rows,
    get: async (sql, params) => (await client.query(toDollar(sql), bind(params))).rows[0] ?? null,
    exec: async (sql) => { await client.query(sql); },
    transaction: (fn) => fn(self),
  };
  return self;
}

async function transaction(client, fn) {
  await client.query('BEGIN ISOLATION LEVEL SERIALIZABLE');
  try {
    const result = await fn(executor(client));
    await client.query('COMMIT');
    return result;
  } catch (err) {
    try { await client.query('ROLLBACK'); } catch { /* connection lost */ }
    throw err;
  }
}

export class PostgresAdapter {
  dialect = 'postgres';

  static async connect(url, { max = 10 } = {}) {
    let pg;
    try {
      pg = (await import('pg')).default;
    } catch {
      throw new Error('DB_BACKEND=postgres needs the "pg" package. Run: npm install pg');
    }
    const adapter = new PostgresAdapter();
    adapter.pool = new pg.Pool({ connectionString: url, max });
    Object.assign(adapter, executor(adapter.pool), { dialect: 'postgres' });
    adapter.transaction = async (fn) => {
      const client = await adapter.pool.connect();
      try {
        return await transaction(client, fn);
      } finally {
        client.release();
      }
    };
    return adapter;
  }

  async withMigrationLock(fn) {
    const client = await this.pool.connect();
    let locked = false;
    let unlockError;
    try {
      // Start each migration transaction after acquiring the lock so it takes a
      // fresh snapshot after the preceding worker commits.
      await client.query('SELECT pg_advisory_lock($1, $2)', MIGRATION_LOCK);
      locked = true;
      return await fn({
        ...executor(client),
        transaction: (callback) => transaction(client, callback),
      });
    } finally {
      if (locked) {
        try {
          const { rows } = await client.query('SELECT pg_advisory_unlock($1, $2) AS unlocked', MIGRATION_LOCK);
          if (rows[0]?.unlocked !== true) {
            unlockError = new Error('PostgreSQL did not confirm migration lock release');
          }
        } catch (err) {
          unlockError = err;
        }
      }
      client.release(unlockError || !locked);
    }
  }

  backup() {
    throw new Error('Use pg_dump for PostgreSQL backups. See docs/DEPLOY.md.');
  }

  async close() { await this.pool.end(); }
}
