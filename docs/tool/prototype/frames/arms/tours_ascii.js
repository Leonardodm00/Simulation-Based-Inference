// The page's text: arm names from names.json, ASCII only (shared by gen_tours.js and arms_check.js).
const NJ = require('/home/claude/work/proto/shared/names.json');
const NAME = s => String(s).replace(/@(A[125])@/g, (_, a) => NJ.arms[a]);
const TR = { 'ψ': 'psi', 'ω': 'omega', 'θ': 'theta', 'λ': 'lambda', 'Σ': 'sum', 'ℓ': 'l', 'ρ': 'rho', 'ϱ': 'rho', 'γ': 'gamma', 'η': 'eta',
  'ε': 'eps', 'μ': 'mu', 'ϖ': 'varpi', 'Γ': 'Gamma', 'Δ': 'Delta', '∇': 'grad ', '𝓑': 'B', '𝒯': 'T', '∈': 'in', '×': 'x', '−': '-',
  '′': "'", 'τ': 'tau', '\u0303': '~', '⊤': 'T', '⌊': 'floor(', '⌋': ')', '‖': '||', '√': 'sqrt', '…': '...', '·': '.', '≤': '<=', '→': '->', '’': "'", '‘': "'",
  '“': '"', '”': '"', '–': '-', '—': '-', '̂': '^', '̄': '-bar', 'Ĉ': 'C^', 'C̄': 'Cbar', 'μ̄': 'mubar' };
function ascii(s) {
  s = NAME(s).replace(/C̄/g, 'Cbar').replace(/μ̄/g, 'mubar').replace(/([A-Za-zΔ])̂/g, '$1^')
    .replace(/_\{([^}]*)\}/g, '_$1').replace(/\^\{([^}]*)\}/g, '^$1');
  s = [...s].map(ch => TR[ch] !== undefined ? TR[ch] : ch).join('').replace(/×/g, 'x');
  const bad = [...s].filter(ch => ch.charCodeAt(0) > 126);
  if (bad.length) throw new Error('non-ASCII left: ' + JSON.stringify([...new Set(bad)]) + ' in ' + s.slice(0, 80));
  return s;
}
module.exports = { NAME, ascii };
