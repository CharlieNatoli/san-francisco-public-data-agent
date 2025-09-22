import React from 'react';
import DataAnalysisCall from './tools/DataAnalysisCall';
import DownloadDatasetCall from './tools/DownloadDatasetCall';
import SearchDatasetCall from './tools/SearchDatasetCall';
import QueryDatabaseCall from './tools/QueryDatabaseCall';
import GenericToolCall from './tools/GenericToolCall';

const ToolCall = ({ content, toolName }) => {

  // Route to appropriate tool-specific component based on tool name
  switch (toolName?.toLowerCase()) { 
    case 'analyze_data':
      return <DataAnalysisCall content={content} toolName={toolName} />;
    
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

export default ToolCall;