// Tiny helpers shared by the components: escape HTML, then turn `code` into <code>code</code>.
window.Teach = window.Teach || {};
Teach.esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
Teach.md = (s) => Teach.esc(s).replace(/`([^`]+)`/g, "<code>$1</code>");
Teach.data = (el) => JSON.parse(el.querySelector('script[type="application/json"]').textContent);
