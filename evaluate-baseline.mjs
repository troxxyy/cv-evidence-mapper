import {compare} from './match.mjs';
import {cases} from './evaluation-cases.mjs';

const ids = new Set();
const counts = Object.fromEntries(['calibration', 'evaluation'].map(split => [split, {
  pairs: 0, requirements: 0, supported: 0, unsupported: 0, correctEvidence: 0,
  wrongEvidence: 0, missedSupported: 0, unsupportedMatches: 0, unsupportedAbstentions: 0,
}]));
const errors = [];

for (const {id, split, cv, requirements} of cases) {
  const c = counts[split];
  if (!c || ids.has(id) || new Set(cv).size !== cv.length || cv.some(line => !line.trim() || /\r|\n/.test(line))) {
    throw new Error(`Invalid CV, sample identifier, or split: ${id}`);
  }
  if (new Set(requirements.map(([label]) => label.toLowerCase())).size !== requirements.length) {
    throw new Error(`Duplicate requirement label in ${id}`);
  }
  ids.add(id);
  c.pairs++;
  const predictions = compare(cv.join('\n'), requirements.map(([label]) => label).join('\n'));
  if (predictions.length !== requirements.length) throw new Error(`Prediction count differs for ${id}`);

  requirements.forEach(([label, line], i) => {
    if (line !== null && (!Number.isInteger(line) || line < 1 || line > cv.length)) {
      throw new Error(`Invalid evidence label for ${id}: ${label}`);
    }
    const prediction = predictions[i];
    const found = prediction.status === 'Exact mention — verify context';
    if (prediction.requirement !== label) throw new Error(`Mismatched requirement for ${id}: ${label}`);
    c.requirements++;
    let issue;
    if (line === null) {
      c.unsupported++;
      if (found) {
        c.unsupportedMatches++;
        issue = 'unsupported match';
      } else {
        c.unsupportedAbstentions++;
      }
    } else {
      c.supported++;
      if (!found) {
        c.missedSupported++;
        issue = 'missed evidence';
      } else if (prediction.evidence !== cv[line - 1]) {
        c.wrongEvidence++;
        issue = 'wrong evidence line';
      } else {
        c.correctEvidence++;
      }
    }
    if (issue) errors.push({split, id, requirement: label, issue, status: prediction.status});
  });
}

for (const c of Object.values(counts)) {
  if (c.requirements !== c.supported + c.unsupported ||
      c.supported !== c.correctEvidence + c.wrongEvidence + c.missedSupported ||
      c.unsupported !== c.unsupportedMatches + c.unsupportedAbstentions) {
    throw new Error('Evaluation totals do not reconcile');
  }
}
console.log(JSON.stringify({counts, errors}, null, 2));
