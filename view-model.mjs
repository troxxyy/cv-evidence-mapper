export function evidenceKind(status) {
  if (status.startsWith('Manual review') || status === 'Unclear') return 'review';
  if (status.startsWith('Exact mention') || status.startsWith('Possible evidence')) return 'evidence';
  return 'empty';
}

export function alignComparisons(keyword, semantic) {
  if (keyword.length !== semantic.length ||
      keyword.some((row, i) => row.requirement !== semantic[i]?.requirement)) {
    throw new Error('The local model returned a different requirement list. Run the two methods separately.');
  }
  return keyword.map((left, i) => {
    const right = semantic[i];
    return {
      requirement: left.requirement,
      cells: [left, right],
      different: left.evidence !== right.evidence ||
        evidenceKind(left.status) !== evidenceKind(right.status),
    };
  });
}
