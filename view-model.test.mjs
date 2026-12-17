import test from 'node:test';
import assert from 'node:assert/strict';
import { alignComparisons } from './view-model.mjs';

const make = (requirement, status, evidence = '') => ({requirement,status,evidence});

test('same source and review category agree despite different wording', () => {
  const [row] = alignComparisons(
    [make('Python','Exact mention — verify context','Built a Python tool.')],
    [make('Python','Possible evidence — verify context','Built a Python tool.')],
  );
  assert.equal(row.different, false);
  assert.equal(row.cells.length, 2);
});

test('changed source or review category is highlighted', () => {
  const rows = alignComparisons(
    [make('Data visualization','No exact mention'), make('Duration','Unclear'), make('Docker','No exact mention')],
    [make('Data visualization','Possible evidence — verify context','Built a Tableau dashboard.'), make('Duration','No clear evidence'), make('Docker','No clear evidence')],
  );
  assert.deepEqual(rows.map(row => row.different), [true, true, false]);
});

test('duplicate requirements are paired in input order', () => {
  const left = [make('SQL','No exact mention'), make('SQL','Unclear','Currently learning SQL.')];
  const right = [make('SQL','No clear evidence'), make('SQL','No clear evidence')];
  assert.deepEqual(alignComparisons(left,right).map(row => row.different), [false,true]);
});

test('a missing or reordered response is never paired silently', () => {
  assert.throws(() => alignComparisons([make('SQL','Unclear')], []), /different requirement list/);
  assert.throws(() => alignComparisons([make('SQL','Unclear')],[make('Python','No clear evidence')]), /different requirement list/);
});
