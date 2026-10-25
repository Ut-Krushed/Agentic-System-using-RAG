export default function CitationList({ citations }) {
  if (!citations?.length) return null;
  return <div className="mt-4 border-t border-slate-200 pt-3"><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Sources used</p><ul className="mt-2 space-y-2">{citations.map((citation, index) => <li key={`${citation.source_type}-${citation.url ?? citation.document_id}-${index}`} className="text-sm text-slate-600">{citation.source_type === "external" ? <a className="font-medium text-brand underline" href={citation.url} target="_blank" rel="noreferrer">↗ {citation.title ?? citation.url}</a> : <span><b>Internal</b> · {citation.document_name} {citation.page_number ? `(page ${citation.page_number})` : ""}</span>}</li>)}</ul></div>;
}
