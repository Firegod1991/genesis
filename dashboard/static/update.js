// Updates: the card at the top of Get more, and a line on the home page when there is one. No build step.
// Genesis itself comes down file by file, only what changed, and the dashboard starts again with it. Newer versions
// of what the drive carries come down the way Get more brings anything.
const $ = (sel) => document.querySelector(sel);
const el = (tag, props = {}, ...kids) => {
  const node = Object.assign(document.createElement(tag), props);
  for (const k of kids.flat()) if (k != null) node.append(k);
  return node;
};
const bytes = (n) => {
  if (!n && n !== 0) return "?";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1000 && i < units.length - 1) { n /= 1000; i++; }
  return (i < 2 ? Math.round(n) : n.toFixed(1)) + " " + units[i];
};
const day = (t) => (t ? new Date(t * 1000).toISOString().slice(0, 10) : "");
const count = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
const get = (path) => fetch("api/" + path).then((r) => r.json()).catch(() => null);
const post = (path, data) => fetch("api/" + path, { method: "POST", headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data || {}) }).then((r) => r.json()).catch(() => ({ error: "The box did not answer." }));

let timer = 0, waitingFor = "", said = "", seen = null;

function button(text, onClick, can) {
  const b = el("button", { type: "button", className: "act", textContent: text, disabled: !can });
  b.addEventListener("click", async () => {
    b.disabled = true;
    const r = await onClick();
    said = (r && r.error) || "";
    draw();
  });
  return b;
}

function programPart(u) {
  const job = u.job || {}, done = job.result;
  if (waitingFor || u.restarting) {
    return [el("p", { textContent: "Brought up to date. Genesis starts again with the new version: this page comes back by itself." })];
  }
  if (job.running) {
    return [el("p", { textContent: "Bringing the new Genesis down, only the files that changed, each one checked." }),
      el("pre", { textContent: (job.log || []).join("\n") })];
  }
  const out = [];
  if (done && done.code !== 0) out.push(el("p", { className: "hint", textContent: `The last update did not finish: ${done.error || "see what it did"}. Genesis is as it was.` }));
  if (done && done.code === 0 && done.changed && done.to === u.running_commit) out.push(el("p", { textContent: `Updated: ${count(done.files || 0, "file")} came down.` }));
  if (u.kind === "git") {
    out.push(el("p", { textContent: u.git ? "This copy of Genesis is a git clone: Update brings the newest from GitHub with git." :
      "This copy of Genesis is a git clone and this machine has no git: update it where git is, with git pull." }));
    if (u.git) out.push(el("div", { className: "actions" }, button("Update Genesis", () => post("update/start"), u.can)));
    return out;
  }
  if (u.error) {
    out.push(el("p", { className: "hint", textContent: "Genesis looks for a newer version of itself when this box is online. It could not look just now." }));
  } else if (u.available) {
    const away = u.removed ? `, and ${count(u.removed, "old file")} taken away` : "";
    out.push(el("p", {}, el("strong", { textContent: `A newer Genesis is out${u.newest_time ? `, from ${day(u.newest_time)}` : ""}.` }),
      ` Only what changed comes down: ${count(u.files, "file")}, ${bytes(u.bytes)}${away}. The vault and everything on it stay as they are.`));
    out.push(el("div", { className: "actions" }, button("Update Genesis", () => post("update/start"), u.can)));
  } else {
    out.push(el("p", { textContent: `Genesis is up to date${u.time ? `: the version from ${day(u.time)}` : ""}.` }));
  }
  return out;
}

function vaultPart(g) {
  const more = g && g.options && g.options.updates;
  if (!more || !more.items) return [];
  const running = g.status && g.status.running;
  return [el("p", {}, el("strong", { textContent: `Newer versions of ${count(more.items, "thing")} on this drive: ${bytes(more.to_get)}.` }),
    " Books, maps and programs the catalog has a newer version of."),
  el("div", { className: "actions" }, button("Bring the newer versions", async () => {
    const r = await post("get/start", { choices: [{ set: "updates" }] });
    if (!r.error) dispatchEvent(new HashChangeEvent("hashchange"));  // Get more shows it coming down
    return r;
  }, g.can && !running))];
}

async function draw() {
  clearTimeout(timer);
  const onGet = location.hash === "#get", onHome = !location.hash || location.hash === "#home";
  if (!onGet && !onHome) return;
  const [u, g] = await Promise.all([get("update"), get("get")]);
  if (!u) {  // the server is starting again with the new version
    if (waitingFor) timer = setTimeout(draw, 1500);
    return;
  }
  // The server started again with a new Genesis: this page comes from it too, so load it again.
  if (seen !== null && u.running_commit !== seen) { location.reload(); return; }
  if (seen === null) seen = u.running_commit;
  if (u.restarting) waitingFor = u.on_disk || "new";
  const program = u.available || (u.job && u.job.running) || waitingFor, things = g && g.options && g.options.updates && g.options.updates.items;
  const line = $("#home-update");
  if (line) {
    line.hidden = !(program || things);
    if (program || things) line.replaceChildren(el("a", { href: "#get", textContent: "An update is ready" }),
      program ? " for Genesis itself" : "", program && things ? " and" : "", things ? ` for ${count(things, "thing")} on the drive` : "", ".");
  }
  const card = $("#get-update");
  if (card) {
    const parts = [...programPart(u), ...vaultPart(g)];
    card.replaceChildren(el("h2", { textContent: "Updates" }), ...parts);
    if (said) card.append(el("p", { className: "hint", textContent: said }));
    card.hidden = false;
    if (!u.can && u.why && (u.available || things)) card.append(el("p", { className: "hint", textContent: u.why }));
  }
  if ((u.job && u.job.running) || waitingFor) timer = setTimeout(draw, waitingFor ? 1500 : 2000);
}

addEventListener("hashchange", draw);
draw();
