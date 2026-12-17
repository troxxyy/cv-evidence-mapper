// Conservative baseline: compare explicit skill labels, not applicant suitability.
const DURATION = /\b(?:\d+(?:[.,]\d+)?|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|several|multiple|multi)[\s+\-–—]*(?:years?|yrs?|months?|mos?|weeks?|wks?)\b/i;
const YEAR = '(?:19|20)\\d{2}';
const CALENDAR_RANGE = new RegExp(`\\b(?:since\\s+${YEAR}|${YEAR}\\s*(?:[-–—]|\\b(?:to|through|until)\\b)\\s*${YEAR}|between\\s+${YEAR}\\s+and\\s+${YEAR})\\b`, 'i');
const REVIEW_DURATION = 'Manual review — verify duration separately';
const HEDGED_MENTION = /\b(?:no|not|never|without|learning|beginner|planning|hope|want|aspiring|interested)\b/i;
const PASSIVE_EXPOSURE = /\b(?:attended|watched|viewed|read|followed)\b[^.!?]{0,65}\b(?:webinars?|tutorials?|orientations?)\b/i;

export function requiresDurationReview(requirement) {
  const normalized = requirement.normalize('NFKC');
  return DURATION.test(normalized) || CALENDAR_RANGE.test(normalized);
}

export function words(text) {
  return text.normalize('NFKC').toLowerCase().match(/[a-z0-9][a-z0-9+#.]*/g)?.map(word => word.replace(/\.$/, '')) ?? [];
}

export function compareForDemo(cv, requirements) {
  return compareLines(cv, requirements, line => HEDGED_MENTION.test(line) || PASSIVE_EXPOSURE.test(line))
    .map(row => requiresDurationReview(row.requirement)
    ? {...row, status: REVIEW_DURATION, evidence: ''}
    : row);
}

// Keep the reported experimental baseline fixed.
export function compare(cv, requirements) {
  return compareLines(cv, requirements, line => HEDGED_MENTION.test(line));
}

function compareLines(cv, requirements, isUnclearLine) {
  const lines = cv.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
  return requirements.split(/\r?\n/).map(line => line.trim()).filter(Boolean).map(requirement => {
    const needle = words(requirement);
    if (!needle.length) return {requirement, status: 'Unclear', evidence: ''};
    const hits = lines.filter(line => {
      const tokens = words(line);
      return tokens.some((_, i) => needle.every((token, j) => tokens[i + j] === token));
    });
    const strong = hits.find(line => !isUnclearLine(line));
    if (strong) return {requirement, status: 'Exact mention — verify context', evidence: strong};
    if (hits.length) return {requirement, status: 'Unclear', evidence: hits[0]};
    return {requirement, status: 'No exact mention', evidence: ''};
  });
}
