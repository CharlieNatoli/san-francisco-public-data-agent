import React from 'react';
import CollapsibleToolWrapper from '../shared/CollapsibleToolWrapper';
import DownloadDatasetResult from '../tools/DownloadDatasetResult';
import SearchDatasetResult from '../tools/SearchDatasetResult';
import QueryDatabaseResult from '../tools/QueryDatabaseResult';
import GenericToolResult from '../tools/GenericToolResult';

const ToolResult = ({ content, toolName }) => {
  
  const getTitle = () => {
    switch (toolName?.toLowerCase()) {
      case 'download_dataset':
        // Try to extract dataset info for title
        try {
          const parsed = typeof content === 'string' ? JSON.parse(content) : content;
          const datasetName = parsed?.dataset_name || 'Dataset';
          const rowCount = parsed?.n_rows;
          return `${datasetName}${rowCount ? ` (${rowCount} rows)` : ''}`;
        } catch {
          return 'Dataset Download Result';
        }
      
      case 'search_datasets':
        // Try to extract dataset count for title
        try {
          const parsed = typeof content === 'string' ? JSON.parse(content) : content;
          const count = parsed?.datasets?.length || 0;
          return `Found ${count} dataset${count !== 1 ? 's' : ''}`;
        } catch {
          return 'Dataset Search Results';
        }
      
      case 'query_session_database':
        // Try to extract result count for title
        try {
          if (typeof content === 'string') {
            if (content.trim().startsWith('{')) {
              const parsed = JSON.parse(content);
              const rowCount = parsed.row_count;
              return `Query Results${rowCount !== null && rowCount !== undefined ? ` (${rowCount} rows)` : ''}`;
            } else if (content.trim().startsWith('[')) {
              const parsed = JSON.parse(content);
              const rowCount = Array.isArray(parsed) ? parsed.length : null;
              return `Query Results${rowCount !== null ? ` (${rowCount} rows)` : ''}`;
            }
          }
          return 'Query Results';
        } catch {
          return 'Query Results';
        }
      
      default:
        return toolName ? `${toolName} Result` : 'Tool Result';
    }
  };

  const renderToolComponent = () => {
    // Route to appropriate tool-specific component based on tool name
    switch (toolName?.toLowerCase()) {
      case 'download_dataset':
        return <DownloadDatasetResult content={content} toolName={toolName} />;
      
      case 'search_datasets':
        return <SearchDatasetResult content={content} toolName={toolName} />;
      
      case 'query_session_database':
        return <QueryDatabaseResult content={content} toolName={toolName} />;
      
      default:
        return <GenericToolResult content={content} toolName={toolName} />;
    }
  };

  return (
    <CollapsibleToolWrapper 
      title={getTitle()}
      type="result"
    >
      {renderToolComponent()}
    </CollapsibleToolWrapper>
  );
};

export default ToolResult;