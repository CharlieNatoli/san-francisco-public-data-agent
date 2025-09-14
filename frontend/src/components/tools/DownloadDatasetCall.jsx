import React from 'react';

const DownloadDatasetCall = ({ content, toolName }) => {
  return (
    <div className="message-element tool-result">
      <div style={{ fontWeight: 'bold', marginBottom: '8px', color: '#666' }}>
        Calling Tool: {toolName || 'Download Dataset'}
      </div>
      <div>
        {/* TODO: Implement specific download dataset call visualization */}
        <pre>{content}</pre>
      </div>
    </div>
  );
};

export default DownloadDatasetCall;