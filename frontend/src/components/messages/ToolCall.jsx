import React from 'react';
import CollapsibleToolWrapper from '../shared/CollapsibleToolWrapper';
import DownloadDatasetCall from '../tools/DownloadDatasetCall';
import SearchDatasetCall from '../tools/SearchDatasetCall';
import QueryDatabaseCall from '../tools/QueryDatabaseCall';
import GenericToolCall from '../tools/GenericToolCall';

const ToolCall = ({ content, toolName }) => {
  
  const getTitle = () => {
    const baseTitle = (() => {
      switch (toolName?.toLowerCase()) {
        case 'download_dataset':
          return 'Download Dataset';
        case 'search_datasets':
          return 'Search Datasets';
        case 'query_session_database':
          return 'Query Database';
        default:
          return toolName ? `${toolName}` : 'Tool Call';
      }
    })();

    // Extract preview from content
    const getPreview = () => {
      try {
        switch (toolName?.toLowerCase()) {
          case 'search_datasets':
            const topicMatch = content.match(/Arguments:\s*{\s*"topic":\s*"([^"]+)"/);
            if (topicMatch) return ` - Topic: ${topicMatch[1]}`;
            break;
          case 'download_dataset':
            const datasetMatch = content.match(/Arguments:\s*{\s*"([^"]+)":\s*"([^"]+)"/);
            if (datasetMatch) return ` - ${datasetMatch[2]}`;
            break;
          case 'query_session_database':
            const queryMatch = content.match(/Arguments:\s*{\s*"query":\s*"((?:[^"\\]|\\.)*)"/);
            if (queryMatch) {
              const query = queryMatch[1].replace(/\\n/g, ' ').replace(/\\"/g, '"');
              const preview = query.length > 400 ? query.substring(0, 400) + '...' : query;
              return ` - ${preview}`;
            }
            break;
        }
        return '';
      } catch (error) {
        return '';
      }
    };

    return baseTitle + getPreview();
  };

  const renderToolComponent = () => {
    // Route to appropriate tool-specific component based on tool name
    switch (toolName?.toLowerCase()) { 
      case 'download_dataset':
        return <DownloadDatasetCall content={content} toolName={toolName} />;
      
      case 'search_datasets':
        return <SearchDatasetCall content={content} toolName={toolName} />;
      
      case 'query_session_database':
        return <QueryDatabaseCall content={content} toolName={toolName} />;
      
      default:
        return <GenericToolCall content={content} toolName={toolName} />;
    }
  };

  return (
    <CollapsibleToolWrapper 
      title={getTitle()}
      type="call"
    >
      {renderToolComponent()}
    </CollapsibleToolWrapper>
  );
};

export default ToolCall;