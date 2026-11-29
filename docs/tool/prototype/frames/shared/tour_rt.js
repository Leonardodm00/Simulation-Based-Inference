// Shared runtime of the tutorials (D-202): tours that highlight one control at a time and wait for the user to act.
// Pure functions; a frame inlines this file at /*TOUR_RT*/ and keeps the state key `tour` = null | { id, i }.
// A tour file: { frame, data: "<what synthetic data it runs on, one sentence>", tours: [ { id, title, about, minutes,
//   steps: [ { target, title, text: { guided, standard, expert, author }, action?, expect? } ] } ] }
//   target: the value of a data-tour="..." attribute in the frame's markup (the element the ring is drawn round).
//   action: a key of the frame's _tourDo map (a function that performs the step for the user: "Do it for me").
//   expect: a key of the frame's _tourOk map (a predicate on the frame's state: the step is done when it is true);
//           a step without expect is a reading step and can be passed at once.
function tourList(T) { return (T.tours || []).map(function (t) { return { id: t.id, title: t.title, about: t.about, minutes: t.minutes + ' min', steps: t.steps.length + ' steps' }; }); }
function tourFind(T, id) { return (T.tours || []).filter(function (t) { return t.id === id; })[0] || null; }
function tourStep(T, st) { var t = st && tourFind(T, st.id); return t ? t.steps[Math.max(0, Math.min(t.steps.length - 1, st.i))] : null; }
// The values a frame's coach card shows.  ok: the result of the step's predicate (true when it has none).
function tourView(T, st, layer, ok) {
  var t = st && tourFind(T, st.id);
  if (!t) return { on: false, title: '', stepTitle: '', text: '', count: '', hasAction: false, waiting: false, canNext: false, isFirst: true, isLast: false, target: '', data: T.data || '' };
  var i = Math.max(0, Math.min(t.steps.length - 1, st.i)), s = t.steps[i], L = ['guided', 'standard', 'expert', 'author'];
  var text = typeof s.text === 'string' ? s.text : (s.text[layer] || s.text[L[Math.max(0, L.indexOf(layer))]] || s.text.guided);
  var done = s.expect ? !!ok : true;
  return { on: true, title: t.title, stepTitle: s.title, text: text, count: (i + 1) + ' of ' + t.steps.length, hasAction: !!s.action && !done,
           waiting: !done, canNext: done, isFirst: i === 0, isLast: i === t.steps.length - 1, target: s.target, data: T.data || '' };
}
function tourNext(T, st) { var t = tourFind(T, st.id); return !t || st.i >= t.steps.length - 1 ? null : { id: st.id, i: st.i + 1 }; }
function tourPrev(T, st) { return { id: st.id, i: Math.max(0, st.i - 1) }; }
if (typeof module !== 'undefined') module.exports = { tourList: tourList, tourFind: tourFind, tourStep: tourStep, tourView: tourView, tourNext: tourNext, tourPrev: tourPrev };
