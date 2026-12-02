(function (NH) {
  "use strict";

  class BridgeClient {
    constructor(baseUrl) {
      this.baseUrl = baseUrl;
      this.source = null;
      this.connected = false;
      this.status = null;
      this.listeners = { message: [], status: [] };
      this.healthTimer = null;
      this.token = "";
      try { this.token = sessionStorage.getItem("nh.bridge.token") || ""; } catch {}
      if (baseUrl === location.origin && /^#nh-token=[a-f0-9]{48}$/.test(location.hash)) {
        this.token = location.hash.slice("#nh-token=".length);
        history.replaceState(null, "", location.pathname + location.search);
        try { sessionStorage.setItem("nh.bridge.token", this.token); } catch {}
      }
      this.client = NH.uuid();
      this.streamReady = false;
    }

    on(event, handler) {
      if (!this.listeners[event]) this.listeners[event] = [];
      this.listeners[event].push(handler);
      return () => {
        const index = this.listeners[event].indexOf(handler);
        if (index >= 0) this.listeners[event].splice(index, 1);
      };
    }

    emit(event, payload) {
      for (const handler of this.listeners[event] || []) {
        try {
          handler(payload);
        } catch (error) {
          NH.warn(`listener failed (${event})`, error);
        }
      }
    }

    authenticate() {
      if (!this.token) {
        this.token = String(window.prompt(NH.t("NeuroHaruko: вставьте Bridge access token из окна Node.js")) || "").trim();
        if (!this.token) return false;
        try { sessionStorage.setItem("nh.bridge.token", this.token); } catch {}
      }
      if (!this.source) this.start();
      return true;
    }

    headers() { return { "X-NH-Token": this.token, "X-NH-Client": this.client }; }

    start() {
      this.stop();
      if (!this.token) return;
      this.openStream();
      this.healthTimer = setInterval(() => this.checkHealth(), 5000);
      this.checkHealth();
    }

    openStream() {
      const query = new URLSearchParams({ token: this.token, client: this.client });
      this.source = new EventSource(`${this.baseUrl}/api/events?${query}`);
      this.source.addEventListener("status", (event) => {
        try {
          this.streamReady = true;
          this.status = JSON.parse(event.data);
          this.connected = Boolean(this.status?.python?.connected);
          this.emit("status", this.status);
        } catch (error) {
          NH.warn("invalid status frame", error);
        }
      });
      this.source.addEventListener("message", (event) => {
        try {
          this.emit("message", JSON.parse(event.data));
        } catch (error) {
          NH.warn("invalid python message", error);
        }
      });
      this.source.onerror = () => {
        this.streamReady = false;
        this.connected = false;
        this.status = { bridge: null, python: { connected: false } };
        this.emit("status", this.status);
      };
    }

    stop() {
      if (this.source) this.source.close();
      this.source = null;
      this.streamReady = false;
      this.connected = false;
      if (this.healthTimer) clearInterval(this.healthTimer);
      this.healthTimer = null;
    }

    async checkHealth() {
      const source = this.source;
      try {
        const response = await fetch(`${this.baseUrl}/api/health`, { cache: "no-store", headers: this.headers(), signal: AbortSignal.timeout(4000) });
        if (this.source !== source) return;
        if (response.status === 401) {
          this.stop(); this.token = "";
          try { sessionStorage.removeItem("nh.bridge.token"); } catch {}
          this.emit("status", { bridge: null, python: { connected: false, last_error: "bridge_auth_required" } });
          return;
        }
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const status = await response.json();
        if (this.source !== source) return;
        this.status = status;
        if (source?.readyState === EventSource.CLOSED && !status.clients) this.openStream();
        this.connected = this.streamReady && Boolean(this.status?.python?.connected);
        this.emit("status", this.streamReady ? this.status : {
          bridge: status.bridge,
          python: { connected: false, last_error: status.clients ? "bridge_client_busy" : "" },
        });
      } catch {
        if (this.source !== source) return;
        this.connected = false;
        this.emit("status", { bridge: null, python: { connected: false } });
      }
    }

    async send(payload) {
      let response;
      try {
        response = await fetch(`${this.baseUrl}/api/rpc`, {
          method: "POST",
          headers: { "Content-Type": "application/json", ...this.headers() },
          signal: AbortSignal.timeout(5000),
          body: JSON.stringify(payload),
        });
      } catch (error) {
        throw new Error(`bridge_unreachable: ${error.message}`);
      }

      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(body.error || `bridge_http_${response.status}`);
      }
      return body;
    }

    audioUrl(relative) {
      if (!relative) return "";
      if (!/^\/api\/audio\/[a-f0-9-]+$/i.test(relative)) return "";
      return `${this.baseUrl}${relative}`;
    }
  }

  NH.BridgeClient = BridgeClient;
})(window.NeuroHaruko = window.NeuroHaruko || {});
