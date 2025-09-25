import React from 'react';
import CollapsibleToolWrapper from '../shared/CollapsibleToolWrapper';
import DownloadDatasetCall from '../tools/DownloadDatasetCall';
import SearchDatasetCall from '../tools/SearchDatasetCall';
import QueryDatabaseCall from '../tools/QueryDatabaseCall';
import GenericToolCall from '../tools/GenericToolCall';

const ToolCall = ({ content, toolName }) => {
  
  const getTitle = () => {
    switch (toolName?.toLowerCase()) {
      case 'download_dataset':
        return 'Downloading Dataset';
      case 'search_datasets':
        return 'Searching Datasets';
      case 'query_session_database':
        return 'Querying Database';
      default:
        return toolName ? `${toolName}` : 'Tool Call';
    }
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