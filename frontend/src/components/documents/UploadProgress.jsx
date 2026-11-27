export default function UploadProgress({ name, progress }) { return <div className="progress-inline"><span>{name}</span><div><i style={{ width: `${progress}%` }} /></div><b>{progress}%</b></div> }
