import DocumentCard from './DocumentCard'
export default function DocumentList({ documents, onDelete }) { return <div className="document-grid">{documents.map((doc) => <DocumentCard key={doc.id} document={doc} onDelete={onDelete} />)}</div> }
