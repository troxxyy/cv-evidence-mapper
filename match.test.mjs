import {test} from 'node:test';
import assert from 'node:assert/strict';
import {compare, compareForDemo, requiresDurationReview} from './match.mjs';

test('reports exact phrases and supplies the original CV line', () => {
  const rows = compare('Built data visualization dashboards in PYTHON.', 'Data visualization\npython');
  assert.equal(rows.length, 2);
  assert.ok(rows.every(row => row.status === 'Exact mention — verify context'));
  assert.equal(rows[0].evidence, 'Built data visualization dashboards in PYTHON.');
});

test('does not match fragments or guess synonyms', () => {
  assert.deepEqual(compare('JavaScript, Tableau and PostgreSQL', 'Java\nData visualization\nSQL').map(row => row.status), Array(3).fill('No exact mention'));
});

test('flags negative and in-progress mentions as unclear', () => {
  assert.deepEqual(compare('No Java experience.\nCurrently learning SQL.', 'Java\nSQL').map(row => row.status), ['Unclear', 'Unclear']);
});

test('keeps distinct punctuation-bearing skill names and ignores blank lines', () => {
  assert.deepEqual(compare('Built C++ and C# apps.', '\nC++\nC#\nC\n').map(row => row.status), ['Exact mention — verify context', 'Exact mention — verify context', 'No exact mention']);
});

test('guards common numeric, written, and hyphenated duration phrases', () => {
  for (const value of ['Python for 3+ years', 'Three years of SQL', 'a 6-month placement',
    '2.5 yrs with R', 'a year of C++', '３–５ years with Go']) {
    assert.equal(requiresDurationReview(value), true, value);
  }
  for (const value of ['Python 3', 'Java 21', 'ISO 27001', 'monthly reporting']) {
    assert.equal(requiresDurationReview(value), false, value);
  }
});

test('only the demo withholds excerpts for duration claims', () => {
  const cv = 'Completed a one-week Python workshop.\nPresented examples of three years of Python experience.';
  const req = 'Three years of Python experience\nPython';
  assert.equal(compare(cv, req)[0].evidence, 'Presented examples of three years of Python experience.');
  const [duration, ordinary] = compareForDemo(cv, req);
  assert.equal(duration.status, 'Manual review — verify duration separately');
  assert.equal(duration.evidence, '');
  assert.equal(ordinary.evidence, 'Completed a one-week Python workshop.');
});

test('guards year ranges but leaves product versions alone', () => {
  for (const value of ['Python since 2022', 'React from 2021 through 2024',
    'Go between 2021 and 2024', 'SQL experience ２０２２–２０２５']) {
    assert.equal(requiresDurationReview(value), true, value);
  }
  for (const value of ['SQL Server 2022', 'Excel 2019', 'Java 21 or 2024 LTS', 'Python since 20220']) {
    assert.equal(requiresDurationReview(value), false, value);
  }
});

test('a tutorial or webinar mention is unclear in the demo without rewriting the original line', () => {
  const line = 'Used pytest to catch regressions and watched a Cypress tutorial.';
  const [weak, mixed, authored] = compareForDemo(
    line + '\nAuthored a Docker tutorial and published it for the team.',
    'Cypress\npytest\nDocker',
  );
  assert.equal(weak.status, 'Unclear');
  assert.equal(weak.evidence, line);
  assert.equal(mixed.status, 'Unclear');
  assert.equal(authored.status, 'Exact mention — verify context');
  assert.equal(compare(line, 'Cypress')[0].status, 'Exact mention — verify context');
});

test('the demo prefers a separate, stronger source line over passive exposure', () => {
  const row = compareForDemo('Attended a webinar on Azure.\nDeployed Azure Functions for a pilot.', 'Azure')[0];
  assert.equal(row.status, 'Exact mention — verify context');
  assert.equal(row.evidence, 'Deployed Azure Functions for a pilot.');
});
