import React, { useState } from 'react';
import TableResultView from '../shared/TableResultView';

const DownloadDatasetResult = ({ content, toolName }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  
  // Parse the content to extract summary, data, and check for toolDisplayQuery
  let summary = '';
  let fullData = null;
  let toolDisplayQuery = null;
  let datasetName = null;
  let rowCount = null;
  
  try {

    console.log("🍧 DownloadDatasetResult content: ", content);
    console.log("🍧 DownloadDatasetResult typeof content: ", typeof content);
    const parsed = typeof content === 'string' ? JSON.parse(content) : content;
    console.log("🍧 DownloadDatasetResult parsed: ", parsed);
    if (parsed && typeof parsed === 'object') {
      summary = parsed.summary || '';
      fullData = parsed.data || parsed;
      toolDisplayQuery = parsed.toolDisplayQuery;
      datasetName = parsed.dataset_name || 'Dataset';
      rowCount = parsed.n_rows;
      console.log("🍧 DownloadDatasetResult toolDisplayQuery: ", toolDisplayQuery);
      console.log("🍧 DownloadDatasetResult datasetName: ", datasetName);
      console.log("🍧 DownloadDatasetResult rowCount: ", rowCount);

      // If we have toolDisplayQuery, use TableResultView
      if (toolDisplayQuery) {
        return (
          <TableResultView 
            toolDisplayQuery={toolDisplayQuery}
            title={`${datasetName} Dataset${rowCount ? ` (${rowCount} rows)` : ''}`}
            icon="📥"
          />
        );
      }
    } else {
      summary = content;
      fullData = content;
    }
  } catch (error) {

    console.log("🍧 DownloadDatasetResult error: ", error);
    console.log("🍧 DownloadDatasetResult toolDisplayQuery: ", toolDisplayQuery);
    summary = content;
    fullData = content;
  }

  const handleDownload = () => {
    const dataStr = JSON.stringify(fullData, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'dataset.json';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="message-element tool-result">
      {/* Header with title and buttons */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '12px'
      }}>
        <div style={{ fontWeight: 'bold', color: '#666' }}>
          Dataset Downloaded
        </div>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <button
            onClick={handleDownload}
            style={{
              padding: '6px 12px',
              backgroundColor: '#007bff',
              color: 'white',
              border: 'none',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '12px',
              fontWeight: '500',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              transition: 'background-color 0.2s ease'
            }}
            onMouseEnter={(e) => {
              e.target.style.backgroundColor = '#0056b3';
            }}
            onMouseLeave={(e) => {
              e.target.style.backgroundColor = '#007bff';
            }}
          >
            <span>⬇️</span>
            Download
          </button>
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            style={{
              background: 'none',
              border: '1px solid #ccc',
              borderRadius: '4px',
              padding: '4px 8px',
              cursor: 'pointer',
              fontSize: '12px',
              color: '#666'
            }}
          >
            {isExpanded ? 'Collapse' : 'Expand'}
          </button>
        </div>
      </div>

      {/* Summary section (collapsible) */}
      {summary && (
        <div style={{
          marginBottom: '16px',
          padding: '12px',
          backgroundColor: '#f8f9fa',
          borderRadius: '6px',
          border: '1px solid #e9ecef'
        }}>
          <div style={{
            fontWeight: '500',
            marginBottom: '8px',
            color: '#495057',
            fontSize: '14px'
          }}>
            Summary
          </div>
          <pre style={{
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-word',
            fontSize: '13px',
            lineHeight: '1.4',
            margin: 0,
            color: '#495057'
          }}>
            {isExpanded 
              ? summary 
              : summary.split('\n').slice(0, 15).join('\n') + (summary.split('\n').length > 15 ? '\n...' : '')
            }
          </pre>
        </div>
      )}

    </div>
  );
};

export default DownloadDatasetResult;