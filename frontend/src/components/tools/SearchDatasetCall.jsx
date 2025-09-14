import React from 'react';

const SearchDatasetCall = ({ content, toolName }) => {
  // Parse the content to extract the topic
  let topic = '';
  try {
    const match = content.match(/Arguments:\s*{\s*"topic":\s*"([^"]+)"/);
    if (match) {
      topic = match[1];
    } else {
      // Fallback: try to parse as JSON
      const lines = content.split('\n');
      const argsLine = lines.find(line => line.includes('Arguments:'));
      if (argsLine) {
        const jsonStr = argsLine.replace('Arguments:', '').trim();
        const args = JSON.parse(jsonStr);
        topic = args.topic || '';
      }
    }
  } catch (error) {
    // If parsing fails, show the raw content
    topic = content;
  }

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      padding: '12px 16px',
      margin: '8px 0',
      backgroundColor: '#f8f9fa',
      border: '1px solid #e9ecef',
      borderRadius: '8px',
      gap: '12px'
    }}>
      {/* Magnifying glass icon */}
      <div style={{
        fontSize: '18px',
        color: '#6c757d',
        flexShrink: 0
      }}>
        🔍
      </div>
      
      <div style={{
        flex: 1,
        fontSize: '14px',
        color: '#495057'
      }}>
        <div style={{ fontWeight: '500', marginBottom: '4px' }}>
          Searching datasets
        </div>
        <div style={{ color: '#6c757d' }}>
          Topic: {topic}
        </div>
      </div>
    </div>
  );
};

export default SearchDatasetCall;