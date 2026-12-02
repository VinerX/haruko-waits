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

    start() {
      this.stop();
      this.source = new EventSource(`${this.baseUrl}/api/events`);
      this.source.addEventListener("status", (event) => {
        try {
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
        this.connected = false;
        this.emit("status", this.status || { python: { connected: false }, bridge: null });
      };
      this.healthTimer = setInterval(() => this.checkHealth(), 5000);
      this.checkHealth();
    }

    stop() {
      if (this.source) this.source.close();
      this.source = null;
      if (this.healthTimer) clearInterval(this.healthTimer);
      this.healthTimer = null;
    }

    async checkHealth() {
      try {
        const response = await fetch(`${this.baseUrl}/api/health`, { cache: "no-store" });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        this.status = await response.json();
        this.connected = Boolean(this.status?.python?.connected);
        this.emit("status", this.status);
      } catch {
        this.connected = false;
        this.emit("status", { bridge: null, python: { connected: false } });
      }
    }

    async send(payload) {
      let response;
      try {
        response = await fetch(`${this.baseUrl}/api/rpc`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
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
      if (/^https?:/i.test(relative)) return relative;
      return `${this.baseUrl}${relative}`;
    }
  }

  NH.BridgeClient = BridgeClient;
})(window.NeuroHaruko = window.NeuroHaruko || {});
