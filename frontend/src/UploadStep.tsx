import { useRef, useState } from "react";
import { useTexts } from "./i18n";

interface Props {
  busy: boolean;
  onFile: (file: File) => void;
  onSample: () => void;
}

export function UploadStep({ busy, onFile, onSample }: Props) {
  const t = useTexts();
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  return (
    <section>
      <h1 tabIndex={-1}>{t.title}</h1>
      <p className="muted">{t.uploadNote}</p>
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
        <p>{busy ? t.reading : t.drop}</p>
        <div className="actions">
          <button className="primary" disabled={busy} onClick={() => input.current?.click()}>{t.choose}</button>
          <button disabled={busy} onClick={onSample}>{t.trySample}</button>
        </div>
        <input
          ref={input}
          type="file"
          hidden
          accept=".csv,.xlsx"
          aria-label={t.fileInput}
          onChange={(event) => {
            const file = event.target.files?.[0];
            // Clearing it lets the same file be chosen again after a fix.
            event.target.value = "";
            if (file) onFile(file);
          }}
        />
      </div>
      <h2>{t.needsTitle}</h2>
      <p className="muted">{t.needs}</p>
    </section>
  );
}
