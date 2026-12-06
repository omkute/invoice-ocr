import { useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, FileText, ZoomIn, ZoomOut } from 'lucide-react';
import * as pdfjsLib from 'pdfjs-dist';
import pdfWorkerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url';

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl;

interface PdfPreviewPaneProps {
  file: File | null;
}

export function PdfPreviewPane({ file }: PdfPreviewPaneProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [pdfDoc, setPdfDoc] = useState<pdfjsLib.PDFDocumentProxy | null>(null);
  const [numPages, setNumPages] = useState(0);
  const [pageNumber, setPageNumber] = useState(1);
  const [scale, setScale] = useState(1.15);
  const [renderError, setRenderError] = useState('');
  const [blobUrl, setBlobUrl] = useState('');

  useEffect(() => {
    if (!file) {
      setPdfDoc(null);
      setNumPages(0);
      setPageNumber(1);
      setBlobUrl('');
      return;
    }

    let cancelled = false;
    const objectUrl = URL.createObjectURL(file);
    setBlobUrl(objectUrl);
    setRenderError('');

    file
      .arrayBuffer()
      .then((buffer) => pdfjsLib.getDocument({ data: buffer }).promise)
      .then((doc) => {
        if (cancelled) {
          doc.destroy();
          return;
        }
        setPdfDoc(doc);
        setNumPages(doc.numPages);
        setPageNumber(1);
      })
      .catch(() => {
        if (!cancelled) {
          setRenderError('Canvas preview unavailable; showing browser PDF viewer.');
        }
      });

    return () => {
      cancelled = true;
      URL.revokeObjectURL(objectUrl);
    };
  }, [file]);

  useEffect(() => {
    if (!pdfDoc || !canvasRef.current) return;

    let cancelled = false;
    let renderTask: pdfjsLib.RenderTask | null = null;

    pdfDoc
      .getPage(pageNumber)
      .then((page) => {
        if (cancelled || !canvasRef.current) return;
        const viewport = page.getViewport({ scale });
        const canvas = canvasRef.current;
        const context = canvas.getContext('2d');
        if (!context) return;

        canvas.height = viewport.height;
        canvas.width = viewport.width;

        renderTask = page.render({ canvasContext: context, viewport });
        return renderTask.promise;
      })
      .catch(() => {
        // Ignore cancellation errors when page/zoom changes rapidly
      });

    return () => {
      cancelled = true;
      renderTask?.cancel();
    };
  }, [pdfDoc, pageNumber, scale]);

  return (
    <section className="card pane">
      <div className="pane-header">
        <div className="pane-title">
          <FileText size={16} />
          PDF Preview
        </div>

        {numPages > 0 && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="btn btn-sm"
              disabled={pageNumber <= 1}
              onClick={() => setPageNumber((p) => Math.max(1, p - 1))}
              aria-label="Previous page"
            >
              <ChevronLeft size={14} />
            </button>
            <span style={{ fontSize: '0.82rem', fontWeight: 600 }}>
              Page {pageNumber} / {numPages}
            </span>
            <button
              type="button"
              className="btn btn-sm"
              disabled={pageNumber >= numPages}
              onClick={() => setPageNumber((p) => Math.min(numPages, p + 1))}
              aria-label="Next page"
            >
              <ChevronRight size={14} />
            </button>

            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setScale((s) => Math.max(0.6, Number((s - 0.15).toFixed(2))))}
              aria-label="Zoom out"
            >
              <ZoomOut size={14} />
            </button>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
              {Math.round(scale * 100)}%
            </span>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setScale((s) => Math.min(2.4, Number((s + 0.15).toFixed(2))))}
              aria-label="Zoom in"
            >
              <ZoomIn size={14} />
            </button>
          </div>
        )}
      </div>

      {!file ? (
        <div className="empty-state">
          <FileText size={38} strokeWidth={1.4} />
          <p style={{ margin: '0.75rem 0 0.2rem', fontWeight: 600 }}>No PDF Selected</p>
          <p style={{ margin: 0, fontSize: '0.84rem' }}>
            Upload a PDF above to inspect pages side-by-side with extracted Excel data.
          </p>
        </div>
      ) : renderError && blobUrl ? (
        <iframe
          title="PDF Preview"
          src={blobUrl}
          style={{ width: '100%', flex: 1, border: 'none' }}
        />
      ) : (
        <div className="pdf-canvas-wrap">
          <canvas ref={canvasRef} />
        </div>
      )}
    </section>
  );
}
