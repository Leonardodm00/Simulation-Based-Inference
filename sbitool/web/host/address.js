/* address.js -- the addresses of the application over a project (specs/SPEC.md block 96, 96.7, and block G0, point 1):
 *   #/                      the front page
 *   #/<layout>              a layout, in the view its records give (the kit's rule: Results when a step has a result)
 *   #/<layout>/settings     a layout in that view
 *   #/<layout>/results
 * Anything else after the layout is no view: the rule holds, and it is no error.
 *
 * readAddress(hash)          -> {route: the layout's id or null, view: 'settings', 'results' or null}
 * addressOf(route, view)     -> the hash; route null: the front page; view null: without a view
 *
 * Pure ASCII, LF only. */

export const VIEWS = ['settings', 'results'];

export function readAddress(hash) {
  const m = /^#\/([a-z]+)(?:\/([^/]*))?/.exec(hash || '');
  return { route: m ? m[1] : null, view: m && VIEWS.indexOf(m[2]) >= 0 ? m[2] : null };
}
export function addressOf(route, view) { return '#/' + (route || '') + (route && view ? '/' + view : ''); }
