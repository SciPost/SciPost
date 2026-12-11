// Highlight matching text in the browser so regular expressions use the browser's
// syntax, as in the previous search UI. Build marks from text nodes.
function highlightSearchResults(results) {
    const data = results.querySelector('script[type="application/json"]');
    if (!data) return;

    const patterns = [];
    for (const [value, caseSensitive, isRegex] of JSON.parse(data.textContent)) {
        const pattern = isRegex ? value : value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        try {
            patterns.push(new RegExp(pattern, caseSensitive ? 'g' : 'gi'));
        } catch (error) {
            if (!(error instanceof SyntaxError)) throw error;
            // Some PostgreSQL regular expressions can filter results but have
            // no browser equivalent for highlighting.
        }
    }

    for (const element of results.querySelectorAll('[data-search-text]')) {
        const value = element.textContent;
        const matches = patterns.flatMap(pattern => Array.from(value.matchAll(pattern))
            .filter(match => match[0].length)
            .map(match => [match.index, match.index + match[0].length]));
        if (!matches.length) continue;

        matches.sort(([a], [b]) => a - b);
        const ranges = [];
        for (const [start, end] of matches) {
            const previous = ranges.at(-1);
            if (previous && start < previous[1]) {
                previous[1] = Math.max(previous[1], end);
            } else {
                ranges.push([start, end]);
            }
        }

        const content = document.createDocumentFragment();
        let cursor = 0;
        for (const [start, end] of ranges) {
            content.append(value.slice(cursor, start));
            const mark = document.createElement('mark');
            mark.textContent = value.slice(start, end);
            content.append(mark);
            cursor = end;
        }
        content.append(value.slice(cursor));
        element.replaceChildren(content);
    }
}

document.querySelectorAll('[data-search-results]').forEach(highlightSearchResults);
document.body.addEventListener('htmx:load', ({ detail: { elt } }) => {
    if (elt.matches('[data-search-results]')) highlightSearchResults(elt);
    elt.querySelectorAll('[data-search-results]').forEach(highlightSearchResults);
});
