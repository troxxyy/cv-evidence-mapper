import {compareForDemo} from './match.mjs';
import {alignComparisons, evidenceKind} from './view-model.mjs';

const byId = id => document.getElementById(id);
const form = byId('compare');
const cv = byId('cv');
const requirements = byId('requirements');
const summary = byId('summary');
const results = byId('results');
const tableBody = byId('rows');
const columns = byId('columns');
const example = byId('example');
const exampleNote = byId('example-note');
const differences = byId('differences');
const filterLine = byId('filter-line');
const filterSummary = byId('filter-summary');

let state = null;
let busy = false;

function message(text, tone = 'normal') {
  summary.textContent = text;
  summary.dataset.tone = tone;
}

function reset(text) {
  state = null;
  tableBody.replaceChildren();
  columns.replaceChildren();
  results.hidden = true;
  filterLine.hidden = true;
  differences.checked = false;
  filterSummary.textContent = '';
  message(text);
}

function resultCell(result) {
  const td = document.createElement('td');
  const tag = document.createElement('span');
  tag.className = 'result-tag';
  tag.dataset.kind = evidenceKind(result.status);
  tag.textContent = result.status;
  td.append(tag);
  if (result.evidence) {
    const quote = document.createElement('p');
    quote.textContent = result.evidence;
    td.append(quote);
  }
  return td;
}

function render() {
  const {rows, headers, compare} = state;
  const finding = byId('finding');
  finding.replaceChildren();
  finding.hidden = !compare;
  if (compare) {
    const extra = rows.filter(({cells: [left, right]}) =>
      evidenceKind(left.status) !== 'evidence' && evidenceKind(right.status) === 'evidence');
    const lead = document.createElement('strong');
    lead.textContent = extra.length
      ? 'MiniLM suggested evidence for ' + extra.length + ' additional requirement' + (extra.length === 1 ? '.' : 's.')
      : 'MiniLM found no additional requirements with possible evidence.';
    finding.append(lead);
    if (extra.length) {
      const detail = document.createElement('p');
      detail.textContent = 'For “' + extra[0].requirement + '”, review this CV line: “' + extra[0].cells[1].evidence + '”';
      finding.append(detail);
    }
  }
  columns.replaceChildren(...['Requirement', ...headers].map(label => {
    const th = document.createElement('th');
    th.scope = 'col';
    th.textContent = label;
    return th;
  }));
  const shown = compare && differences.checked ? rows.filter(row => row.different) : rows;
  tableBody.replaceChildren(...shown.map(row => {
    const tr = document.createElement('tr');
    tr.classList.toggle('comparison-change', !!row.different);
    const th = document.createElement('th');
    th.scope = 'row';
    th.textContent = row.requirement;
    tr.append(th, ...row.cells.map(resultCell));
    return tr;
  }));
  if (!shown.length) {
    const td = tableBody.insertRow().insertCell();
    td.colSpan = headers.length + 1;
    td.textContent = 'No differences in the excerpts or review categories.';
  }
  const count = rows.filter(row => row.different).length;
  filterSummary.textContent = compare ? count + ' of ' + rows.length + ' requirements differ in excerpt or review category.' : '';
  filterLine.hidden = !compare;
  results.hidden = false;
}

function showSingle(rows, label) {
  state = {rows: rows.map(row => ({requirement: row.requirement, cells: [row]})), headers: [label], compare: false};
  render();
}

async function semantic(input) {
  const response = await fetch('/api/semantic', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(input),
    cache: 'no-store',
  });
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('Start the optional local server to use semantic comparison.');
  }
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data.rows;
}

example.addEventListener('click', () => {
  cv.value = 'Built a Python tool for weekly inventory reports.\nCreated a dashboard with Tableau.\nCurrently learning SQL.';
  requirements.value = 'Python\nTableau\nSQL\nData visualization\nThree years of Python experience';
  exampleNote.hidden = false;
  reset('');
});
byId('clear').addEventListener('click', () => {
  form.reset();
  exampleNote.hidden = true;
  reset('Inputs and results cleared.');
  cv.focus();
});
form.addEventListener('input', () => {
  exampleNote.hidden = true;
  if (state) reset('Inputs changed. Run another comparison to see updated results.');
});
differences.addEventListener('change', render);

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (busy) return;
  const input = {cv: cv.value, requirements: requirements.value};
  const lineCount = string => string.split('\n').filter(line => line.trim()).length;
  if (!input.cv.trim() || !input.requirements.trim() || lineCount(input.cv) > 120 || lineCount(input.requirements) > 40) {
    reset('Use 1–120 CV lines and 1–40 requirement lines.');
    return;
  }
  const mode = byId('method').value;
  const buttons = [...form.querySelectorAll('button, select'), example];
  const lock = value => {
    busy = value;
    buttons.forEach(button => { button.disabled = value; });
    cv.readOnly = requirements.readOnly = value;
  };
  reset(mode === 'keyword' ? 'Comparing keywords…' : 'Running the local semantic comparison…');
  lock(true);
  const keyword = mode === 'semantic' ? null : compareForDemo(input.cv, input.requirements);
  try {
    if (mode === 'keyword') {
      showSingle(keyword, 'Keyword result');
      message('Keyword comparison: ' + keyword.length + ' requirements checked.');
    } else {
      const rows = await semantic(input);
      if (mode === 'both') {
        state = {rows: alignComparisons(keyword, rows), headers: ['Keyword search', 'MiniLM semantic search'], compare: true};
        render();
        message('');
      } else {
        showSingle(rows, 'MiniLM semantic search');
        message('Semantic comparison: ' + rows.length + ' requirements checked.');
      }
    }
  } catch (error) {
    if (mode === 'both') {
      showSingle(keyword, 'Keyword result');
      message('Showing keyword results only. ' + error.message, 'warning');
    } else {
      message(error.message || 'The local comparison did not finish.', 'warning');
    }
  } finally {
    lock(false);
  }
});
