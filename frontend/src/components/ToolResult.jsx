import React from 'react';
import DataAnalysisResult from './tools/DataAnalysisResult';
import DownloadDatasetResult from './tools/DownloadDatasetResult';
import SearchDatasetResult from './tools/SearchDatasetResult';
import GenericToolResult from './tools/GenericToolResult';

const ToolResult = ({ content, toolName }) => {
  // Route to appropriate tool-specific component based on tool name
  switch (toolName?.toLowerCase()) {
    case 'analyze_data':
      return <DataAnalysisResult content={content} toolName={toolName} />;
    
    case 'download_dataset':
      return <DownloadDatasetResult content={content} toolName={toolName} />;
    
      case 'search_datasets':
      return <SearchDatasetResult content={content} toolName={toolName} />;
    
    default:
      return <GenericToolResult content={content} toolName={toolName} />;
  }
};

export default ToolResult;