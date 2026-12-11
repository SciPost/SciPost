import mermaid from 'mermaid'

mermaid.initialize({ startOnLoad: false });
document.body.addEventListener("htmx:afterSettle", () => {
    mermaid.run({ querySelector: 'pre.workflowDiagram' }).catch(console.error);
});
