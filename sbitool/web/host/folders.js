/* folders.js -- the folder dialog over GET /api/folders (specs/SPEC.md 96.7): "Load results" here, the front page's
 * dialogs in block 103.
 *
 * pickFolder({api, title, button, start, files, accept, choose}) -> a promise of the absolute path chosen, or null (Cancel,
 * Escape)
 *   start    the folder shown first (absent, or gone: the user's home)
 *   files    'model' or 'project': those files' names are listed too, and with choose: 'file' one of them is chosen
 *   accept   accept(kind) -> whether a folder of that kind ("project", "empty", "files") can be chosen from the list
 *   button   the word on the button that chooses the folder shown
 * The path is also a typed field. The browser never sees a file's contents: names only.
 *
 * Pure ASCII, LF only.
 */

function el(tag, attrs, kids) {
  const e = document.createElement(tag);
  Object.keys(attrs || {}).forEach(function (k) {
    if (k === 'text') e.textContent = attrs[k];
    else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), attrs[k]);
    else if (attrs[k] !== null && attrs[k] !== undefined) e.setAttribute(k, attrs[k]);
  });
  (kids || []).forEach(function (c) { e.appendChild(c); });
  return e;
}
/** The path of `name` in the folder `path`. */
export function inside(path, name) { return path.replace(/\/+$/, '') + '/' + name; }

const KIND = { project: 'project', empty: 'empty', files: '' };

export function pickFolder(o) {
  const api = o.api, back = document.activeElement;
  return new Promise(function (resolve) {
    let at = null, seq = 0;
    const field = el('input', { class: 'fd-path mono', 'aria-label': 'Folder', spellcheck: 'false',
      onkeydown: function (e) { if (e.key === 'Enter') { e.preventDefault(); go(field.value.trim()); } } });
    const up = el('button', { type: 'button', class: 'btn', text: 'Up', 'data-fd': 'up', onclick: function () { if (at && at.parent) go(at.parent); } });
    const list = el('ul', { class: 'fd-list', 'aria-label': 'Folders' }), line = el('p', { class: 'fd-line', role: 'alert' });
    const choose = el('button', { type: 'button', class: 'btn', text: o.button || 'Choose', 'data-fd': 'choose', onclick: async function () {
      if (at && field.value.trim() !== at.path && !(await go(field.value.trim()))) return;
      if (at) done(at.path);
    } });
    if (o.choose === 'file') choose.hidden = true;
    const box = el('div', { class: 'fd', role: 'dialog', 'aria-modal': 'true', 'aria-label': o.title, 'data-tour': 'folders' }, [
      el('h2', { class: 'fd-title', text: o.title }), el('div', { class: 'fd-row' }, [field, up]), line, list,
      el('div', { class: 'fd-row fd-end' }, [el('button', { type: 'button', class: 'btn quiet', text: 'Cancel', 'data-fd': 'cancel', onclick: function () { done(null); } }), choose])]);
    const cover = el('div', { class: 'fd-cover', onmousedown: function (e) { if (e.target === cover) done(null); }, onkeydown: keys }, [box]);

    function keys(e) {
      if (e.key === 'Escape') { e.stopPropagation(); done(null); return; }
      if (e.key !== 'Tab') return;                     // the focus stays in the dialog
      const all = Array.from(box.querySelectorAll('button:not([hidden]):not([disabled]), input')), i = all.indexOf(document.activeElement);
      const n = e.shiftKey ? i - 1 : i + 1;
      if (n < 0 || n >= all.length) { e.preventDefault(); all[n < 0 ? all.length - 1 : 0].focus(); }
    }
    function done(v) { seq++; cover.remove(); if (back && back.focus) back.focus(); resolve(v); }
    function item(name, note, act, off) {
      const b = el('button', { type: 'button', class: 'fd-item', onclick: act }, [el('span', { text: name }), el('span', { class: 'fd-kind', text: note })]);
      b.disabled = !!off;
      list.appendChild(el('li', {}, [b]));
    }
    async function go(path) {
      const mine = ++seq;
      let d;
      try { d = await api.folders(path, o.files); }
      catch (err) { if (mine === seq) line.textContent = api.problemOf(err).line; return false; }
      if (mine !== seq) return false;
      at = d; line.textContent = ''; field.value = d.path; up.disabled = !d.parent;
      list.textContent = '';
      d.entries.forEach(function (e) {
        const p = inside(d.path, e.name), take = o.accept && o.accept(e.kind) && e.kind === 'project';
        item(e.name, KIND[e.kind] || '', function () { if (take) done(p); else go(p); });
      });
      (d.files || []).forEach(function (f) { item(f, 'file', function () { done(inside(d.path, f)); }, o.choose !== 'file'); });
      if (!list.children.length) list.appendChild(el('li', { class: 'fd-none', text: 'No folder in here' }));
      return true;
    }
    document.body.appendChild(cover);
    field.focus();
    go(o.start || null).then(function (fine) { if (!fine && o.start && at === null) go(null); });
  });
}
