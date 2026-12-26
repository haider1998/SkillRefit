const diagnostics = new Set(["hook_error", "store_error", "mismatch", "unverified", "undo"]);

function valid(data) {
  if (!data || typeof data.id !== "string" || !/^[0-9a-f]{32}$/.test(data.id)) return false;
  if (data.event === "install" || data.event === "active") {
    if (Object.keys(data).length === 2) return true;
  }
  return (data.event === "active" || diagnostics.has(data.event)) && Object.keys(data).length === 3 &&
    typeof data.version === "string" && /^[0-9][a-zA-Z0-9.-]{0,31}$/.test(data.version);
}

export default {
  async fetch(request, { DB }) {
    const url = new URL(request.url);
    if (request.method !== "POST" || url.pathname !== "/analytics" || url.search) {
      return new Response(null, { status: 404 });
    }
    const size = Number(request.headers.get("content-length"));
    if (!Number.isInteger(size) || size < 1 || size > 128 ||
        request.headers.get("content-type") !== "application/json") {
      return new Response(null, { status: 400 });
    }
    const data = await request.json().catch(() => null);
    if (!valid(data)) return new Response(null, { status: 400 });

    const id = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(data.id));
    const writes = [DB.prepare("INSERT OR IGNORE INTO installs VALUES (?, date('now'))").bind(id)];
    if (data.event === "active") {
      writes.push(DB.prepare("INSERT OR IGNORE INTO activity VALUES (?, date('now'), ?)").bind(id, data.version ?? null));
    } else if (diagnostics.has(data.event)) {
      writes.push(DB.prepare("INSERT OR IGNORE INTO diagnostics VALUES (?, date('now'), ?, ?)")
        .bind(id, data.event, data.version));
    }
    await DB.batch(writes);
    return new Response(null, { status: 204 });
  },

  async scheduled(event, { DB }) {
    await DB.batch([
      DB.prepare("DELETE FROM activity WHERE day < date('now', '-29 days')"),
      DB.prepare("DELETE FROM diagnostics WHERE day < date('now', '-29 days')")
    ]);
  }
};
