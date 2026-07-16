/* Mandarin Cargo AI — Admin SPA logic. Pure vanilla + Alpine. */

const API = "/api/v1";

function adminApp() {
  return {
    token: localStorage.getItem("mc_token") || "",
    claims: {},
    busy: false,
    page: "dashboard",
    toast: { text: "", kind: "ok" },
    _toastTimer: null,
    nav: [
      { id: "dashboard", icon: "📊", label: "Dashboard" },
      { id: "knowledge", icon: "📚", label: "Knowledge" },
      { id: "pending", icon: "⏳", label: "Pending" },
      { id: "users", icon: "👥", label: "Users" },
      { id: "groups", icon: "👨‍👩‍👧", label: "Groups" },
      { id: "apis", icon: "🌐", label: "External APIs" },
      { id: "templates", icon: "📥", label: "Import / Export" },
      { id: "live", icon: "📡", label: "Live" },
    ],
    loginForm: { username: "admin", password: "" },
    loginError: "",
    // Dashboard
    dashboardStats: [],
    topQuestions: [],
    convChart: null,
    // KB
    kb: { items: [], total: 0, page: 1, size: 20, search: "", activeFilter: "true", loading: false },
    kbEditor: { open: false, id: null, form: {} },
    // KB vector "test match"
    match: { query: "", hits: [], loading: false },
    // Pending
    pending: { items: [], total: 0, page: 1, size: 25, statusFilter: "waiting", loading: false },
    answerModal: { open: false, id: null, question: "", answer: "" },
    // Users
    users: { items: [], total: 0, page: 1, size: 25, loading: false },
    // Groups
    groups: { items: [], total: 0, page: 1, size: 25, loading: false },
    groupModal: { open: false, id: null, form: {} },
    // APIs
    apis: { items: [], total: 0, page: 1, size: 25, loading: false },
    apiModal: { open: false, id: null, form: {}, triggerStr: "", mappingStr: "" },
    // Import/Export
    imports: { items: [], total: 0, loading: false },
    // Live
    ws: null,
    wsConnected: false,
    wsRetries: 0,
    liveEvents: [],

    navTitle() {
      const item = this.nav.find((n) => n.id === this.page);
      return item ? item.label : "";
    },

    init() {
      if (this.token) {
        this.loadMe().then(() => {
          this.loadDashboard();
          this.connectWS();
        });
      }
      this.$watch("page", (p) => this.onPageChange(p));
    },

    // ---------- Auth ----------
    async login() {
      this.busy = true;
      this.loginError = "";
      try {
        const res = await fetch(`${API}/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(this.loginForm),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          this.loginError = err.detail || err.message || `Login failed (${res.status})`;
          return;
        }
        const data = await res.json();
        this.token = data.access_token;
        localStorage.setItem("mc_token", this.token);
        await this.loadMe();
        this.loadDashboard();
        this.connectWS();
      } catch (e) {
        this.loginError = e.message || "Network error";
      } finally {
        this.busy = false;
      }
    },

    logout() {
      this.token = "";
      localStorage.removeItem("mc_token");
      if (this.ws) this.ws.close();
      this.claims = {};
    },

    async loadMe() {
      try {
        const r = await this.api("GET", "/auth/me");
        this.claims = r;
      } catch {
        this.logout();
      }
    },

    async api(method, path, body) {
      const opts = {
        method,
        headers: {
          "Authorization": `Bearer ${this.token}`,
          "Content-Type": "application/json",
        },
      };
      if (body !== undefined) opts.body = JSON.stringify(body);
      const res = await fetch(API + path, opts);
      if (res.status === 401) {
        this.showToast("Session expired — please log in again", "error");
        this.logout();
        throw new Error("Unauthorized");
      }
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || err.message || `HTTP ${res.status}`);
      }
      return res.headers.get("content-type")?.includes("json") ? res.json() : res.text();
    },

    showToast(text, kind = "ok") {
      this.toast = { text, kind };
      if (this._toastTimer) clearTimeout(this._toastTimer);
      this._toastTimer = setTimeout(() => (this.toast.text = ""), 3000);
    },

    fmtDate(s) {
      if (!s) return "—";
      try { return new Date(s).toLocaleString(); } catch { return s; }
    },

    pageCount(state) {
      return Math.max(1, Math.ceil((state.total || 0) / state.size));
    },

    go(state, delta, loader) {
      const next = Math.min(Math.max(1, state.page + delta), this.pageCount(state));
      if (next !== state.page) {
        state.page = next;
        loader();
      }
    },

    onPageChange(p) {
      switch (p) {
        case "dashboard": this.loadDashboard(); break;
        case "knowledge": this.loadKB(); break;
        case "pending": this.loadPending(); break;
        case "users": this.loadUsers(); break;
        case "groups": this.loadGroups(); break;
        case "apis": this.loadAPIs(); break;
        case "templates": this.loadImports(); break;
      }
    },

    // ---------- Dashboard ----------
    async loadDashboard() {
      try {
        const ov = await this.api("GET", "/analytics/overview");
        this.dashboardStats = [
          { label: "KB rows (active)", value: ov.knowledge_total ?? 0 },
          { label: "Pending (waiting)", value: ov.pending_waiting ?? 0 },
          { label: "Users", value: ov.users_total ?? 0 },
          { label: "Messages (24h)", value: ov.messages_last_24h ?? 0 },
        ];
        this.topQuestions = await this.api("GET", "/analytics/top-questions?limit=10");
        this.renderConvChart([
          { label: "Messages (24h)", value: ov.messages_last_24h ?? 0 },
          { label: "Conversations (total)", value: ov.conversations_total ?? 0 },
          { label: "Pending (waiting)", value: ov.pending_waiting ?? 0 },
        ]);
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    renderConvChart(series) {
      const el = document.getElementById("convChart");
      if (!el) return;
      const labels = series.map((p) => p.label);
      const data = series.map((p) => p.value);
      if (this.convChart) this.convChart.destroy();
      this.convChart = new Chart(el, {
        type: "bar",
        data: {
          labels,
          datasets: [{
            label: "Count",
            data,
            backgroundColor: ["#f59e0b", "#3b82f6", "#10b981"],
            borderRadius: 6,
          }],
        },
        options: {
          responsive: true,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true } },
        },
      });
    },

    // ---------- KB ----------
    async loadKB() {
      this.kb.loading = true;
      try {
        const params = new URLSearchParams({
          page: String(this.kb.page),
          size: String(this.kb.size),
        });
        if (this.kb.search) params.set("search", this.kb.search);
        if (this.kb.activeFilter !== "") params.set("is_active", this.kb.activeFilter);
        const r = await this.api("GET", `/knowledge/?${params.toString()}`);
        this.kb.items = r.items || [];
        this.kb.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.kb.loading = false;
      }
    },

    openKBEditor(row) {
      this.kbEditor.open = true;
      this.kbEditor.id = row?.id || null;
      const langs = ["uz", "uz_cyr", "ru", "en"];
      const form = {};
      for (const l of langs) {
        form["question_" + l] = row?.["question_" + l] || "";
        form["answer_" + l] = row?.["answer_" + l] || "";
      }
      this.kbEditor.form = form;
    },

    async saveKB() {
      this.busy = true;
      try {
        const form = this.kbEditor.form;
        const hasAnswer = ["uz", "uz_cyr", "ru", "en"].some((l) => (form["answer_" + l] || "").trim());
        if (!hasAnswer) {
          this.showToast("At least one answer is required", "error");
          return;
        }
        if (this.kbEditor.id) {
          // Edit: send every field (incl. empty) so a bad translation can be cleared.
          const body = {};
          for (const k of Object.keys(form)) body[k] = (form[k] || "").trim();
          await this.api("PATCH", `/knowledge/${this.kbEditor.id}`, body);
          this.showToast("Updated");
        } else {
          const body = {};
          for (const k of Object.keys(form)) {
            const v = (form[k] || "").trim();
            if (v) body[k] = v;
          }
          const qo = body.question_uz || body.question_uz_cyr || body.question_ru || body.question_en;
          if (!qo) {
            this.showToast("At least one question is required", "error");
            return;
          }
          body.question_original = qo;
          await this.api("POST", `/knowledge/`, body);
          this.showToast("Created");
        }
        this.kbEditor.open = false;
        this.loadKB();
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.busy = false;
      }
    },

    async deleteKB(id) {
      if (!confirm("Soft-delete this KB row?")) return;
      try {
        await this.api("DELETE", `/knowledge/${id}`);
        this.showToast("Deleted");
        this.loadKB();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // Vector similarity "test match" — preview what the bot would match.
    async testMatch() {
      const q = (this.match.query || "").trim();
      if (!q) return;
      this.match.loading = true;
      this.match.hits = [];
      try {
        this.match.hits = await this.api("POST", "/knowledge/search", {
          query: q, threshold: 0.0, limit: 5,
        });
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.match.loading = false;
      }
    },

    // ---------- Pending ----------
    async loadPending() {
      this.pending.loading = true;
      try {
        const params = new URLSearchParams({
          page: String(this.pending.page),
          size: String(this.pending.size),
        });
        if (this.pending.statusFilter) params.set("status", this.pending.statusFilter);
        const r = await this.api("GET", `/pending/?${params.toString()}`);
        this.pending.items = r.items || [];
        this.pending.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.pending.loading = false;
      }
    },

    openAnswer(row) {
      this.answerModal = { open: true, id: row.id, question: row.original_message, answer: "" };
    },

    async submitAnswer() {
      if (!(this.answerModal.answer || "").trim()) {
        this.showToast("Answer cannot be empty", "error");
        return;
      }
      try {
        await this.api("POST", `/pending/${this.answerModal.id}/answer`, {
          answer: this.answerModal.answer,
        });
        this.answerModal.open = false;
        this.showToast("Saved + KB updated");
        this.loadPending();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    async cancelPending(id) {
      if (!confirm("Cancel this pending question?")) return;
      try {
        await this.api("DELETE", `/pending/${id}`);
        this.showToast("Cancelled");
        this.loadPending();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // ---------- Users ----------
    async loadUsers() {
      this.users.loading = true;
      try {
        const r = await this.api("GET", `/users/?page=${this.users.page}&size=${this.users.size}`);
        this.users.items = r.items || [];
        this.users.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.users.loading = false;
      }
    },

    async toggleBlock(u) {
      try {
        await this.api("PATCH", `/users/${u.telegram_id}`, { is_blocked: !u.is_blocked });
        this.showToast(u.is_blocked ? "Unblocked" : "Blocked");
        this.loadUsers();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // ---------- Groups ----------
    async loadGroups() {
      this.groups.loading = true;
      try {
        const r = await this.api("GET", `/groups/?page=${this.groups.page}&size=${this.groups.size}`);
        this.groups.items = r.items || [];
        this.groups.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.groups.loading = false;
      }
    },

    openGroupModal(row) {
      this.groupModal = {
        open: true,
        id: row?.id || null,
        form: {
          group_title: row?.group_title || "",
          group_username: row?.group_username || "",
          group_id: row?.group_id || 0,
          is_admin_group: !!row?.is_admin_group,
          learn_from_group: !!row?.learn_from_group,
        },
      };
    },

    async saveGroup() {
      try {
        const f = this.groupModal.form;
        if (!f.group_id) {
          this.showToast("Group ID is required", "error");
          return;
        }
        const body = {
          group_id: Number(f.group_id),
          group_title: f.group_title || null,
          group_username: f.group_username || null,
          is_admin_group: !!f.is_admin_group,
          learn_from_group: !!f.learn_from_group,
        };
        if (this.groupModal.id) {
          await this.api("PATCH", `/groups/${this.groupModal.id}`, body);
          this.showToast("Group updated");
        } else {
          await this.api("POST", "/groups/", body);
          this.showToast("Group added");
        }
        this.groupModal.open = false;
        this.loadGroups();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    async setGroupActive(g, active) {
      try {
        if (active) {
          await this.api("PATCH", `/groups/${g.id}`, { is_active: true });
        } else {
          await this.api("DELETE", `/groups/${g.id}`);
        }
        this.showToast(active ? "Reactivated" : "Deactivated");
        this.loadGroups();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // ---------- External APIs ----------
    async loadAPIs() {
      this.apis.loading = true;
      try {
        const r = await this.api("GET", `/external-apis/?page=${this.apis.page}&size=${this.apis.size}`);
        this.apis.items = r.items || [];
        this.apis.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.apis.loading = false;
      }
    },

    openAPIModal(row) {
      this.apiModal = {
        open: true,
        id: row?.id || null,
        form: {
          name: row?.name || "",
          description: row?.description || "",
          base_url: row?.base_url || "",
          auth_type: row?.auth_type || "none",
          auth_value: "", // never prefilled — API never returns the secret
          endpoint_template: row?.endpoint_template || "",
          timeout_seconds: row?.timeout_seconds || 10,
        },
        triggerStr: (row?.trigger_keywords || []).join(", "),
        mappingStr: row?.response_mapping ? JSON.stringify(row.response_mapping) : "",
      };
    },

    parseJSON(s, fallback) {
      if (!s || !s.trim()) return fallback;
      try { return JSON.parse(s); } catch { throw new Error("Invalid JSON in API form"); }
    },

    async saveAPI() {
      try {
        const f = this.apiModal.form;
        if (!f.name || !f.base_url) {
          this.showToast("Name and Base URL are required", "error");
          return;
        }
        const body = {
          name: f.name,
          description: f.description || null,
          base_url: f.base_url,
          auth_type: f.auth_type || "none",
          endpoint_template: f.endpoint_template || null,
          timeout_seconds: Number(f.timeout_seconds) || 10,
          trigger_keywords: this.apiModal.triggerStr.split(",").map((s) => s.trim()).filter(Boolean),
          response_mapping: this.parseJSON(this.apiModal.mappingStr, {}),
        };
        // Only send auth_value when the admin typed a new secret, so editing
        // other fields doesn't wipe the stored key.
        if ((f.auth_value || "").trim()) body.auth_value = f.auth_value.trim();
        if (this.apiModal.id) {
          await this.api("PATCH", `/external-apis/${this.apiModal.id}`, body);
          this.showToast("Updated");
        } else {
          await this.api("POST", "/external-apis/", body);
          this.showToast("Saved");
        }
        this.apiModal.open = false;
        this.loadAPIs();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    async setAPIActive(a, active) {
      try {
        if (active) {
          await this.api("PATCH", `/external-apis/${a.id}`, { is_active: true });
        } else {
          await this.api("DELETE", `/external-apis/${a.id}`);
        }
        this.showToast(active ? "Reactivated" : "Deactivated");
        this.loadAPIs();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // ---------- Import / Export ----------
    async loadImports() {
      this.imports.loading = true;
      try {
        const r = await this.api("GET", "/templates/imports?page=1&size=50");
        this.imports.items = r.items || [];
        this.imports.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      } finally {
        this.imports.loading = false;
      }
    },

    async uploadTemplate(ev) {
      const file = ev.target.files?.[0];
      if (!file) return;
      const fd = new FormData();
      fd.append("file", file);
      try {
        const res = await fetch(`${API}/templates/import/file`, {
          method: "POST",
          headers: { "Authorization": `Bearer ${this.token}` },
          body: fd,
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || err.message || `HTTP ${res.status}`);
        }
        this.showToast("Import started");
        ev.target.value = "";
        this.loadImports();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    async exportKB() {
      try {
        const data = await this.api("GET", "/templates/exports");
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "knowledge_export.json";
        a.click();
        URL.revokeObjectURL(url);
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // ---------- WebSocket /ws/live ----------
    connectWS() {
      if (!this.token) return;
      try {
        const proto = location.protocol === "https:" ? "wss" : "ws";
        const url = `${proto}://${location.host}/ws/live?token=${encodeURIComponent(this.token)}`;
        this.ws = new WebSocket(url);
        this.ws.onopen = () => { this.wsConnected = true; this.wsRetries = 0; };
        this.ws.onclose = () => { this.wsConnected = false; this._scheduleReconnect(); };
        this.ws.onerror = () => { this.wsConnected = false; };
        this.ws.onmessage = (ev) => {
          try {
            const data = JSON.parse(ev.data);
            if (data.type === "ping") return;
            this.liveEvents.unshift({
              ts: new Date().toLocaleTimeString(),
              channel: data.channel || "event",
              payload: data.data ?? data.payload ?? data,
            });
            if (this.liveEvents.length > 100) this.liveEvents.pop();
          } catch { /* ignore */ }
        };
      } catch {
        this.wsConnected = false;
        this._scheduleReconnect();
      }
    },

    _scheduleReconnect() {
      if (!this.token) return;
      this.wsRetries = Math.min(this.wsRetries + 1, 6);
      const delay = Math.min(1000 * 2 ** this.wsRetries, 30000);
      setTimeout(() => { if (this.token && !this.wsConnected) this.connectWS(); }, delay);
    },
  };
}
