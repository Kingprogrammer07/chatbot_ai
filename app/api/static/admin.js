/* Mandarin Cargo AI — Admin SPA logic. Pure vanilla + Alpine. */

const API = "/api/v1";

function adminApp() {
  return {
    token: localStorage.getItem("mc_token") || "",
    claims: {},
    busy: false,
    page: "dashboard",
    toast: { text: "", kind: "ok" },
    nav: [
      { id: "dashboard", icon: "📊", label: "Dashboard" },
      { id: "knowledge", icon: "📚", label: "Knowledge" },
      { id: "pending", icon: "⏳", label: "Pending" },
      { id: "users", icon: "👥", label: "Users" },
      { id: "groups", icon: "👨‍👩‍👧", label: "Groups" },
      { id: "apis", icon: "🌐", label: "External APIs" },
      { id: "live", icon: "📡", label: "Live" },
    ],
    loginForm: { username: "admin", password: "" },
    loginError: "",
    // Dashboard
    dashboardStats: [],
    topQuestions: [],
    convChart: null,
    // KB
    kb: { items: [], total: 0, page: 1, size: 20, search: "", activeFilter: "true" },
    kbEditor: { open: false, id: null, form: {} },
    // Pending
    pending: { items: [], total: 0, statusFilter: "waiting" },
    answerModal: { open: false, id: null, question: "", answer: "" },
    // Users
    users: { items: [], total: 0 },
    // Groups
    groups: { items: [], total: 0 },
    groupModal: {
      open: false,
      form: {
        group_title: "",
        group_username: "",
        group_id: 0,
        is_admin_group: false,
        learn_from_group: false,
      },
    },
    // APIs
    apis: { items: [], total: 0 },
    apiModal: {
      open: false,
      form: {
        name: "",
        description: "",
        base_url: "",
        auth_type: "none",
        auth_value: "",
        endpoint_template: "",
        timeout_seconds: 10,
      },
      triggerStr: "",
      mappingStr: "",
    },
    // Live
    ws: null,
    wsConnected: false,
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
          this.loginError = err.detail || `Login failed (${res.status})`;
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
      setTimeout(() => (this.toast.text = ""), 3000);
    },

    fmtDate(s) {
      if (!s) return "—";
      try { return new Date(s).toLocaleString(); } catch { return s; }
    },

    onPageChange(p) {
      switch (p) {
        case "dashboard": this.loadDashboard(); break;
        case "knowledge": this.loadKB(); break;
        case "pending": this.loadPending(); break;
        case "users": this.loadUsers(); break;
        case "groups": this.loadGroups(); break;
        case "apis": this.loadAPIs(); break;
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
          { day: "24h", count: ov.messages_last_24h ?? 0 },
          { day: "Total", count: ov.conversations_total ?? 0 },
        ]);
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    renderConvChart(series) {
      const el = document.getElementById("convChart");
      if (!el) return;
      const labels = series.map((p) => p.day || p.date);
      const data = series.map((p) => p.count);
      if (this.convChart) this.convChart.destroy();
      this.convChart = new Chart(el, {
        type: "line",
        data: {
          labels,
          datasets: [{
            label: "Conversations",
            data,
            borderColor: "#f59e0b",
            backgroundColor: "rgba(245,158,11,0.15)",
            tension: 0.3,
            fill: true,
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
      }
    },

    openKBEditor(row) {
      this.kbEditor.open = true;
      this.kbEditor.id = row?.id || null;
      this.kbEditor.form = row
        ? {
            question_uz: row.question_uz || "",
            question_uz_cyr: row.question_uz_cyr || "",
            question_ru: row.question_ru || "",
            question_en: row.question_en || "",
            answer_uz: row.answer_uz || "",
            answer_uz_cyr: row.answer_uz_cyr || "",
            answer_ru: row.answer_ru || "",
            answer_en: row.answer_en || "",
          }
        : {
            question_uz: "", question_uz_cyr: "", question_ru: "", question_en: "",
            answer_uz: "", answer_uz_cyr: "", answer_ru: "", answer_en: "",
          };
    },

    async saveKB() {
      this.busy = true;
      try {
        const body = {};
        for (const k of Object.keys(this.kbEditor.form)) {
          const v = (this.kbEditor.form[k] || "").trim();
          if (v) body[k] = v;
        }
        if (this.kbEditor.id) {
          await this.api("PATCH", `/knowledge/${this.kbEditor.id}`, body);
          this.showToast("Updated");
        } else {
          // question_original is required by the API; derive it from the first
          // filled question variant (uz → uz_cyr → ru → en).
          const qo =
            body.question_uz || body.question_uz_cyr || body.question_ru || body.question_en;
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

    // ---------- Pending ----------
    async loadPending() {
      try {
        const params = new URLSearchParams({ page: "1", size: "50" });
        if (this.pending.statusFilter) params.set("status", this.pending.statusFilter);
        const r = await this.api("GET", `/pending/?${params.toString()}`);
        this.pending.items = r.items || [];
        this.pending.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    openAnswer(row) {
      this.answerModal = {
        open: true,
        id: row.id,
        question: row.original_message,
        answer: "",
      };
    },

    async submitAnswer() {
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
      try {
        const r = await this.api("GET", "/users/?page=1&size=100");
        this.users.items = r.items || [];
        this.users.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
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
      try {
        const r = await this.api("GET", "/groups/?page=1&size=100");
        this.groups.items = r.items || [];
        this.groups.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    openGroupModal() {
      this.groupModal = {
        open: true,
        form: {
          group_title: "",
          group_username: "",
          group_id: 0,
          is_admin_group: false,
          learn_from_group: false,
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
        await this.api("POST", "/groups/", {
          group_id: Number(f.group_id),
          group_title: f.group_title || null,
          group_username: f.group_username || null,
          is_admin_group: !!f.is_admin_group,
          learn_from_group: !!f.learn_from_group,
        });
        this.groupModal.open = false;
        this.showToast("Group added");
        this.loadGroups();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    async deleteGroup(id) {
      if (!confirm("Delete this group binding?")) return;
      try {
        await this.api("DELETE", `/groups/${id}`);
        this.showToast("Deleted");
        this.loadGroups();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // ---------- External APIs ----------
    async loadAPIs() {
      try {
        const r = await this.api("GET", "/external-apis/?page=1&size=100");
        this.apis.items = r.items || [];
        this.apis.total = r.total || 0;
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    openAPIModal() {
      this.apiModal = {
        open: true,
        form: {
          name: "",
          description: "",
          base_url: "",
          auth_type: "none",
          auth_value: "",
          endpoint_template: "",
          timeout_seconds: 10,
        },
        triggerStr: "",
        mappingStr: "",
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
          auth_value: f.auth_value || null,
          endpoint_template: f.endpoint_template || null,
          timeout_seconds: Number(f.timeout_seconds) || 10,
          trigger_keywords: this.apiModal.triggerStr
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          response_mapping: this.parseJSON(this.apiModal.mappingStr, {}),
        };
        await this.api("POST", "/external-apis/", body);
        this.apiModal.open = false;
        this.showToast("Saved");
        this.loadAPIs();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    async deleteAPI(id) {
      if (!confirm("Delete this API config?")) return;
      try {
        await this.api("DELETE", `/external-apis/${id}`);
        this.showToast("Deleted");
        this.loadAPIs();
      } catch (e) {
        this.showToast(e.message, "error");
      }
    },

    // ---------- WebSocket /ws/live ----------
    connectWS() {
      try {
        const proto = location.protocol === "https:" ? "wss" : "ws";
        const url = `${proto}://${location.host}/ws/live?token=${encodeURIComponent(this.token)}`;
        this.ws = new WebSocket(url);
        this.ws.onopen = () => { this.wsConnected = true; };
        this.ws.onclose = () => { this.wsConnected = false; };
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
      }
    },
  };
}
