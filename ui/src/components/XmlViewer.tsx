import React, { useState } from 'react';

interface XmlViewerProps {
  xml: string | null | undefined;
}

export const XmlViewer: React.FC<XmlViewerProps> = ({ xml }) => {
  const [copied, setCopied] = useState(false);

  if (!xml) {
    return <span style={{ color: '#6b7280' }}>No XML available</span>;
  }

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(xml);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // clipboard not available
    }
  };

  return (
    <div style={{ position: 'relative' }}>
      <button
        onClick={handleCopy}
        style={{
          position: 'absolute',
          top: 8,
          right: 8,
          padding: '2px 10px',
          fontSize: '0.8em',
          cursor: 'pointer',
          background: copied ? '#22c55e' : '#374151',
          color: '#fff',
          border: 'none',
          borderRadius: 4,
        }}
      >
        {copied ? 'Copied!' : 'Copy'}
      </button>
      <pre
        style={{
          background: '#1e293b',
          color: '#e2e8f0',
          padding: '16px 48px 16px 16px',
          borderRadius: 6,
          overflowX: 'auto',
          fontSize: '0.85em',
          lineHeight: 1.5,
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-all',
        }}
      >{xml}</pre>
    </div>
  );
};

export default XmlViewer;
