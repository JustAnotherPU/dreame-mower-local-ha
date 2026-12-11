"use strict";
// Dreame Mower Local setup page, trimmed from mova-local's (see THIRD_PARTY_NOTICES.md). Relative URLs only:
// ingress prefixes the path. Loading the page only reads (status and pre-flight); every change is a button press.

// ---------------------------------------------------------------- pure functions (no DOM)

const IPV4 = /^((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$/;
const HOST = /^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$/i;

// D3 recipes: copy-paste blocks for the exact names given and this machine's address, or a name's own address from
// `overrides` (the API name answers integration_host). Nothing else goes in.
function recipes(names, ip, overrides) {
  const at = n => (overrides || {})[n] || ip;
  const ok = (Array.isArray(names) ? names : []).filter(n => typeof n === "string" && HOST.test(n) && IPV4.test(at(n)));
  if (!ok.length || typeof ip !== "string" || !IPV4.test(ip)) return [];
  const each = f => ok.map(f).join("\n");
  const host = n => n.slice(0, n.indexOf("."));
  const domain = n => n.slice(n.indexOf(".") + 1);
  return [
    {title: "AdGuard Home", where: "Filters, DNS rewrites: add one rewrite per line (domain, then answer).",
     text: each(n => `${n}  ${at(n)}`)},
    {title: "Pi-hole", where: "Settings, Local DNS Records: add one record per line (address, then domain).",
     text: each(n => `${at(n)} ${n}`)},
    {title: "dnsmasq", where: "Add these lines to the dnsmasq configuration, then restart dnsmasq.",
     text: each(n => `host-record=${n},${at(n)}`)},
    {title: "OpenWrt", where: "Run on the router over SSH (one host entry per name).",
     text: each(n => `uci add dhcp domain\nuci set dhcp.@domain[-1].name='${n}'\nuci set dhcp.@domain[-1].ip='${at(n)}'`)
       + "\nuci commit dhcp\nservice dnsmasq restart"},
    {title: "UniFi", where: "Network application, Settings, DNS records: one record of type A per line.",
     text: each(n => `A  ${n}  ${at(n)}`)},
    {title: "OPNsense or pfSense (Unbound)", where: "Unbound DNS (pfSense: DNS Resolver), Host Overrides: one override per line.",
     text: each(n => `${n}:  Host: ${host(n)}  Domain: ${domain(n)}  Type: A  IP: ${at(n)}`)},
    {title: "MikroTik", where: "Paste in the RouterOS terminal.",
     text: each(n => `/ip dns static add name=${n} type=A address=${at(n)} ttl=5m`)},
    {title: "Technitium DNS", where: "Zones, Add Zone (Primary) named exactly the name, then an A record at @. " +
       "Use a short TTL such as 300 s, so a change of address reaches the mower soon.",
     text: each(n => `Zone: ${n}  Record: @  Type: A  IPv4: ${at(n)}  TTL: 300`)},
  ];
}

function checksOf(data) {
  if (Array.isArray(data)) return data;
  return data && Array.isArray(data.checks) ? data.checks : null;
}

function dnsChecks(checks) {
  return (checks || []).filter(c => c && typeof c.id === "string" && c.id.startsWith("dns:"));
}

function dnsNames(data, checks) {
  if (data && Array.isArray(data.dns_names)) return data.dns_names;
  return dnsChecks(checks).map(c => c.detail && c.detail.name).filter(n => typeof n === "string");
}

async function request(method, path, body) {
  const headers = method === "POST" ? {"Accept": "application/json", "Content-Type": "application/json"}
    : {"Accept": "application/json"};
  return fetch(path, {method, headers, cache: "no-store", credentials: "same-origin",
                      body: method === "POST" ? JSON.stringify(body) : undefined});
}

async function readJson(r) {
  try { return await r.json(); } catch (e) { return null; }
}

async function get(path) {
  try {
    const r = await request("GET", path);
    return {status: r.status, data: await readJson(r)};
  } catch (e) {
    return {status: 0, data: null};
  }
}

async function post(path, body, asFile) {
  try {
    const r = await request("POST", path, body);
    if (asFile && r.ok) return {status: r.status, file: await r.blob()};
    return {status: r.status, data: await readJson(r)};
  } catch (e) {
    return {status: 0, data: null};
  }
}

// ---------------------------------------------------------------- page state and rendering

const S = {status: null, statusCode: 0, statusError: "", checks: null, checksCode: 0, names: [], restartPending: false,
           fill: true};

function $(id) { return document.getElementById(id); }

function say(id, text) { $(id).textContent = text || ""; }

function why(res) {
  if (res.status === 0) return "The add-on did not answer.";
  return (res.data && res.data.error) || `HTTP ${res.status}`;
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

async function loadStatus() {
  const res = await get("api/setup/status");
  S.statusCode = res.status;
  S.statusError = res.data && res.data.error ? String(res.data.error) : "";
  S.status = res.status === 200 && res.data && res.data.ok ? res.data : null;
}

async function loadChecks() {
  const res = await get("api/setup/preflight");
  S.checksCode = res.status;
  S.checks = res.status === 200 ? checksOf(res.data) : null;
  S.names = S.checks ? dnsNames(res.data, S.checks) : [];
  S.overrides = res.data && res.data.dns_overrides;
  S.seen = res.data && Array.isArray(res.data.dns_seen) ? res.data.dns_seen.filter(n => typeof n === "string") : null;
}

async function refresh() {
  await Promise.all([loadStatus(), loadChecks()]);
  render();
}

function renderChecks() {
  const list = $("pf-list");
  list.replaceChildren();
  if (!S.checks) {
    say("pf-summary", S.checksCode === 404 ? "Pre-flight checks are not available in this version of the add-on."
      : `Pre-flight checks could not be loaded: HTTP ${S.checksCode || "no answer"}.`);
    return;
  }
  const sorted = [...S.checks].sort((a, b) => Number(a.ok) - Number(b.ok));
  const passed = S.checks.filter(c => c.ok).length;
  say("pf-summary", `${passed} of ${S.checks.length} checks pass.`);
  for (const c of sorted) {
    const li = el("li");
    li.append(el("span", "badge " + (c.ok ? "pass" : "fail"), c.ok ? "PASS" : "FAIL"));
    const text = el("div");
    text.append(el("div", "", String(c.message || c.outcome || "")), el("div", "check-id", String(c.id || "")));
    li.append(text);
    list.append(li);
  }
}

function renderCertificate() {
  const c = S.status && S.status.certificate;
  say("cert-state", !c ? "" : !c.set ? "No certificate set yet."
    : c.source === "option" ? "A certificate is set in the add-on options (it wins over this page)."
    : "A certificate is set on this page.");
}

function renderRecipes() {
  const box = $("recipes");
  box.replaceChildren();
  const ip = S.status && S.status.settings ? S.status.settings.advertise_host : "";
  const list = recipes(S.names, ip, S.overrides);
  const own = Object.entries(S.overrides || {}).map(([n, v]) => `, ${n}: ${v}`).join("");
  say("recipes-note", list.length ? `Names the mower needs: ${S.names.length}. Answer: ${ip}${own}.`
    : !ip ? "Set this machine's address (step 2) to see the recipes."
    : "The names are not known yet: they come from the pre-flight DNS checks (step 1).");
  for (const r of list) {
    const d = el("details");
    d.append(el("summary", "", r.title), el("p", "", r.where), el("pre", "", r.text));
    box.append(d);
  }
}

async function runChecks() {
  busy("btn-preflight", true);
  say("pf-summary", "Running the checks...");
  await refresh();
  busy("btn-preflight", false);
}

async function watchRobot() {
  busy("btn-watch", true);
  const end = Date.now() + 180000;
  let robot = null;
  while (Date.now() < end) {
    await loadChecks();
    renderChecks();
    robot = (S.checks || []).find(c => c && c.id === "robot");
    if (!S.checks || (robot && robot.ok)) break;
    say("pf-summary", "Waiting for the mower to connect...");
    await new Promise(done => setTimeout(done, 10000));
  }
  await refresh();
  say("status", robot ? robot.message : "No mower check available.");
  busy("btn-watch", false);
}

function after(res) {
  if (res.data && res.data.restart) S.restartPending = true;
}

function certResult(res) {
  if (res.status !== 200) return why(res);
  const c = res.data.certificate || {};
  const until = c.detail && c.detail.not_after ? ` Valid until ${c.detail.not_after}.` : "";
  const over = res.data.overridden_by_option ? " Note: the add-on options set another certificate, which wins." : "";
  return `Stored: ${c.message || "certificate accepted"}.${until}${over} Restart to apply.`;
}

async function uploadCert() {
  const cert = $("in-cert-file").files[0];
  const key = $("in-key-file").files[0];
  if (!cert || !key) { say("cert-msg", "Choose both files first."); return; }
  if (cert.size > 65536 || key.size > 65536) { say("cert-msg", "Each file must be at most 64 KiB."); return; }
  busy("btn-cert-upload", true);
  const res = await post("api/setup/certificate", {cert_pem: await cert.text(), key_pem: await key.text()});
  $("in-cert-file").value = "";
  $("in-key-file").value = "";
  say("cert-msg", certResult(res));
  after(res);
  await loadStatus();
  render();
  busy("btn-cert-upload", false);
}

async function certPaths() {
  const certPath = $("in-cert-path").value.trim();
  const keyPath = $("in-key-path").value.trim();
  if (!certPath || !keyPath) { say("cert-msg", "Give both paths first."); return; }
  busy("btn-cert-paths", true);
  const res = await post("api/setup/certificate", {cert_path: certPath, key_path: keyPath});
  say("cert-msg", certResult(res));
  after(res);
  await loadStatus();
  render();
  busy("btn-cert-paths", false);
}

async function restartAddon() {
    busy("btn-restart-top", true);
  const res = await post("api/setup/restart", {});
  if (res.status === 404) {
    say("restart-msg", "This version cannot restart itself. Restart the add-on from its page in Home Assistant " +
      "(Settings, Add-ons), then reload this page.");
  } else if (res.status !== 200 && res.status !== 0) {
    say("restart-msg", why(res));
  } else {
    say("restart-msg", "Restarting...");
    let down = res.status === 0;
    const end = Date.now() + 120000;
    while (Date.now() < end) {
      await new Promise(done => setTimeout(done, 3000));
      const probe = await get("api/setup/status");
      if (probe.status !== 200) down = true;
      else if (down) break;
    }
    S.restartPending = !down;
    say("restart-msg", down ? "The add-on restarted. Run the checks (step 1)." :
      "Could not see the add-on restart; check its log, or restart it from its page in Home Assistant.");
    await refresh();
  }
    busy("btn-restart-top", false);
}

function render() {
  say("status", S.status ? "" : S.statusError ? `Cannot read the setup state: ${S.statusError}.`
    : `Cannot read the setup state: HTTP ${S.statusCode || "no answer"}. Open this page from the add-on's page in Home Assistant.`);
  $("restart-banner").hidden = !S.restartPending;
  renderChecks();
  renderSettings();
  renderCertificate();
  renderRecipes();
  renderSeen();
  renderDid();
}

const SETTINGS = [["advertise_host", "in-advertise"], ["device_ip", "in-device-ip"], ["dns", "in-dns"]];

function renderSettings() {
  const st = S.status && S.status.settings;
  for (const [key, id] of SETTINGS) {
    const input = $(id);
    const src = st && st.source ? st.source[key] : "";
    input.disabled = !st || src === "option";
    if (S.fill && st) input.value = st[key] || (key === "dns" ? "off" : "");
    const hint = src === "option" ? "Set in the add-on options (locked here)."
      : src === "setup" ? "Set on this page." : "Not set.";
    say("src-" + key, st ? hint : "");
  }
  if (st) S.fill = false;
  const adv = (S.checks || []).find(c => c && c.id === "advertise_host");
  const suggested = adv && adv.detail && adv.detail.suggested;
  $("in-advertise").placeholder = typeof suggested === "string" && IPV4.test(suggested) ? `suggested: ${suggested}` : "";
}

function renderSeen() {
  say("dns-seen", !S.seen ? "" : S.seen.length ? `The mower asked the built-in DNS for: ${S.seen.join(", ")}.`
    : "The built-in DNS has seen no name yet.");
}

function renderDid() {
  const d = S.status && S.status.did;
  const online = S.status && S.status.mower && S.status.mower.online;
  say("did-state", !d ? "" : d.source === "option" ? "The DID is set in the add-on options."
    : d.source === "learned" ? `A DID was learned from the mower${online ? "; the mower is connected now" : ""}.`
    : "No DID yet: it is learned when the mower first connects.");
  $("btn-did-forget").disabled = !d || d.source !== "learned";
}

function busy(id, on) { $(id).disabled = on; }

async function saveSettings() {
  const st = S.status && S.status.settings;
  if (!st) return;
  const body = {};
  for (const [key, id] of SETTINGS) {
    const input = $(id);
    const value = input.value.trim();
    if (input.disabled) continue;
    if (value !== (st[key] || (key === "dns" ? "off" : ""))) body[key] = value;
  }
  if (!Object.keys(body).length) { say("settings-msg", "Nothing changed."); return; }
  busy("btn-settings", true);
  const res = await post("api/setup/settings", body);
  S.fill = res.status === 200;
  say("settings-msg", res.status === 200 ? `Saved: ${res.data.stored.join(", ")}. Restart to apply.` : why(res));
  after(res);
  await loadStatus();
  render();
  busy("btn-settings", false);
}

async function forgetDid() {
  busy("btn-did-forget", true);
  const res = await post("api/setup/did/forget", {});
  say("did-msg", res.status === 200 ? "Forgotten. Restart the add-on; the next mower to connect is learned." : why(res));
  after(res);
  await loadStatus();
  render();
}

const CLICKS = {
  "btn-preflight": runChecks, "btn-watch": watchRobot, "btn-settings": saveSettings,
  "btn-cert-upload": uploadCert, "btn-cert-paths": certPaths, "btn-restart-top": restartAddon,
  "btn-did-forget": forgetDid,
};

function wire() {
  for (const [id, fn] of Object.entries(CLICKS)) $(id).addEventListener("click", fn);
}

async function load() {
  wire();
  await refresh();
}

if (typeof document !== "undefined") document.addEventListener("DOMContentLoaded", load);
