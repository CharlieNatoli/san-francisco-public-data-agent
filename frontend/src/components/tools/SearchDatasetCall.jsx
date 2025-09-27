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
    <div className="tool-call-content">
      <div className="tool-call-icon">
        🔍
      </div>
      
      <div className="tool-call-text">
        <div className="tool-call-title">
          Searching datasets
        </div>
        <div className="tool-call-details">
          Topic: {topic}
        </div>
      </div>
    </div>
  );
};

export default SearchDatasetCall;