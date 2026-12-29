import { useRef, useState } from "react";

interface Props {
  busy: boolean;
  onFile: (file: File) => void;
  onSample: () => void;
}

export function UploadStep({ busy, onFile, onSample }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  return (
    <section>
      <h1 tabIndex={-1}>Turn a sales spreadsheet into a dashboard</h1>
      <p className="muted">CSV or Excel, up to 4 MB. Files are read in memory and never stored.</p>
      <div
        className={dragging ? "drop dragging" : "drop"}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          const file = event.dataTransfer.files[0];
          if (file && !busy) onFile(file);
        }}
      >
        <p>{busy ? "Reading your file…" : "Drop your file here"}</p>
        <div className="actions">
          <button className="primary" disabled={busy} onClick={() => input.current?.click()}>Choose file</button>
          <button disabled={busy} onClick={onSample}>Try with sample data</button>
        </div>
        <input
          ref={input}
          type="file"
          hidden
          accept=".csv,.xlsx"
          aria-label="Spreadsheet file"
          onChange={(event) => {
            const file = event.target.files?.[0];
            // Clearing it lets the same file be chosen again after a fix.
            event.target.value = "";
            if (file) onFile(file);
          }}
        />
      </div>
      <h2>What the file needs</h2>
      <p className="muted">One row per order, with a date, an order ID, a category and an amount. The columns can have any name and order.</p>
    </section>
  );
}
