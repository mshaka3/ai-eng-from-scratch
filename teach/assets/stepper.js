// Stepper component: walk through code one step at a time, showing which lines run and what
// is on disk (or in memory) after each step. Markup:
//   <div class="stepper"><script type="application/json">
//     {"code": ["line 0", "line 1"], "stateLabel": "...",
//      "shared": [step, ...], "branches": {"Name": [step, ...], ...}}
//   </script></div>
// step = {"title": "...", "text": "...", "hl": [lineIndex, ...],
//         "files": [{"name": "...", "content": "...", "note": "...", "new": true}]}
// Each branch continues after the shared steps; buttons switch between branches.
document.querySelectorAll(".stepper").forEach((root) => {
  const d = Teach.data(root);
  const names = Object.keys(d.branches || {});
  let branch = names[0], i = 0;
  root.insertAdjacentHTML("beforeend", `
    <div class="bar">
      <button class="btn prev">← Back</button><button class="btn next">Next →</button>
      <span class="counter"></span><span class="grow"></span><span class="branches"></span>
    </div>
    <p class="title"></p><p class="text"></p><pre></pre><div class="dir"></div>`);
  const $ = (s) => root.querySelector(s);
  const steps = () => (d.shared || []).concat(branch ? d.branches[branch] : []);
  names.forEach((n) => {
    const b = document.createElement("button");
    b.className = "btn"; b.textContent = n;
    b.addEventListener("click", () => { branch = n; i = Math.min(i, steps().length - 1); render(); });
    $(".branches").appendChild(b);
  });
  $(".prev").addEventListener("click", () => { i -= 1; render(); });
  $(".next").addEventListener("click", () => { i += 1; render(); });
  function render() {
    const all = steps(), s = all[i];
    $(".prev").disabled = i === 0;
    $(".next").disabled = i === all.length - 1;
    $(".counter").textContent = `Step ${i + 1} of ${all.length}`;
    root.querySelectorAll(".branches .btn").forEach((b) => b.classList.toggle("on", b.textContent === branch));
    $(".title").innerHTML = Teach.md(s.title);
    $(".text").innerHTML = Teach.md(s.text || "");
    $("pre").innerHTML = d.code.map((line, n) =>
      `<span class="line${(s.hl || []).includes(n) ? " hl" : ""}">${Teach.esc(line) || " "}</span>`).join("");
    const files = (s.files || []).map((f) =>
      `<div class="file${f.new ? " new" : ""}"><span class="name">${Teach.esc(f.name)}</span><span>${Teach.md(f.content)}${f.note ? ` <span class="note">${Teach.md(f.note)}</span>` : ""}</span></div>`).join("");
    $(".dir").innerHTML = `<div class="label">${Teach.esc(d.stateLabel || "On disk")}</div>${files || '<div class="note">(empty)</div>'}`;
  }
  render();
});
