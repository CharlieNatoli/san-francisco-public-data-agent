import React from 'react';

const DownloadDatasetResult = ({ content, toolName }) => {
  return (
    <div className="message-element tool-result">
      <div style={{ fontWeight: 'bold', marginBottom: '8px', color: '#666' }}>
        Tool: {toolName || 'Download Dataset'}
      </div>
      <div>
        {/* TODO: Implement specific download dataset result visualization */}
        <pre>{JSON.stringify(content, null, 2)}</pre>
      </div>
    </div>
  );
};

export default DownloadDatasetResult;