// The publishable key identifies this backend; it grants no guest-data access.
// Supabase Auth issues short-lived sessions; Postgres RLS authorizes every row.
export class GuestStore {
  constructor(config, request = globalThis.fetch.bind(globalThis)) {
    if (!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(config.url || "") || !config.key || !config.login) throw new Error("The private list is still being connected. Please try again shortly.");
    this.config = config;
    this.fetch = request;
    this.session = null;
  }
  async raw(path, options = {}, token = null) {
    let response;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20000);
    try {
      response = await this.fetch(this.config.url + path, {
        ...options, signal: controller.signal, cache: "no-store", referrerPolicy: "no-referrer",
        headers: { apikey: this.config.key, "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers },
      });
    } catch { throw new Error("Couldn't reach your shared list. Your changes have not been saved; check your connection and try again."); }
    finally { clearTimeout(timeout); }
    const payload = await response.json().catch(() => null);
    if (!response.ok) {
      const error = new Error(response.status === 401 || response.status === 403 ? "Please unlock the list again." : "Couldn't save or load the shared list. Please try again.");
      error.status = response.status;
      throw error;
    }
    return payload;
  }
  async unlock(password) {
    try {
      this.session = await this.raw('/auth/v1/token?grant_type=password', { method: "POST", body: JSON.stringify({ email: this.config.login, password }) });
    } catch (error) {
      if (error.status === 400 || error.status === 401) throw new Error("That password didn't unlock the list. Please try again.");
      throw error;
    }
  }
  async request(path, options = {}) {
    if (!this.session) throw new Error("Please unlock the list again.");
    try { return await this.raw(path, options, this.session.access_token); }
    catch (error) {
      if (error.status !== 401) throw error;
      try {
        this.session = await this.raw('/auth/v1/token?grant_type=refresh_token', { method: "POST", body: JSON.stringify({ refresh_token: this.session.refresh_token }) });
      } catch { this.session = null; throw new Error("Your session expired. Lock the list, then unlock it again; your saved changes are safe."); }
      return this.raw(path, options, this.session.access_token);
    }
  }
  async load() {
    const rows = [];
    for (let offset = 0; ; offset += 500) {
      const batch = await this.request(`/rest/v1/guests?select=id,source_key,section,name,first_name,last_name,is_child,people,tier,unlikely,relationship,branch,notes,version,archived&archived=eq.false&order=created_at.asc,id.asc&limit=500&offset=${offset}`);
      if (!Array.isArray(batch)) throw new Error("Couldn't read the shared list.");
      rows.push(...batch);
      if (batch.length < 500) return rows;
    }
  }
  async save(row, changes) {
    const path = row ? `/rest/v1/guests?id=eq.${encodeURIComponent(row.id)}&version=eq.${row.version}` : '/rest/v1/guests';
    const result = await this.request(path, { method: row ? "PATCH" : "POST", headers: { Prefer: "return=representation" }, body: JSON.stringify(changes) });
    if (!Array.isArray(result) || result.length !== 1) {
      const error = new Error("This entry changed on another screen. Refresh the list, review that version, then make your change again. Your draft is still here.");
      error.conflict = true;
      throw error;
    }
    return result[0];
  }
  async lock() {
    const token = this.session?.access_token;
    this.session = null;
    if (token) await this.raw('/auth/v1/logout?scope=local', { method: "POST" }, token).catch(() => {});
  }
}
